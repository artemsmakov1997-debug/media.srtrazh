"""Real WASM image inference, upstream numerical references, abstention and privacy.

Upstream-labelled examples test integration, not independent accuracy. Photo NASA
is retained as a known false positive: the UI must never call a high score proof.
"""
import argparse
import base64
import functools
import hashlib
import http.server
import json
from pathlib import Path
import shutil
import threading
from urllib.request import urlopen


def reference_samples():
    root=Path('/tmp/photo-ai-reference-samples');root.mkdir(exist_ok=True)
    config=json.loads(Path(__file__).with_name('fixtures').joinpath('photo-ai-samples.json').read_text())
    result=[]
    for item in config['cases']:
        path=root/item['name']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
            with urlopen(item['url'],timeout=60) as response:data=response.read(5_000_001)
            assert len(data)<=5_000_000 and hashlib.sha256(data).hexdigest()==item['sha256']
            path.write_bytes(data)
        result.append((item,path.read_bytes()))
    return result


def photo_ai_ui(browser,base):
    from browser_photo_context_check import png
    output=Path('/tmp/photo-ai-checks');output.mkdir(exist_ok=True)
    samples=reference_samples()
    for width in (390,1280):
        context=browser.new_context(viewport={'width':width,'height':1000},has_touch=width<721,is_mobile=width<721,reduced_motion='reduce')
        errors=[];requests=[]
        try:
            page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
            page.add_init_script('''if(window===window.top){const Original=window.Worker;window.Worker=class extends Original{terminate(){const handler=this.onerror;super.terminate();setTimeout(()=>{if(handler)handler(new ErrorEvent('error',{message:'queued error after cancellation'}));},0);}};}''')
            page.on('request',lambda request:requests.append((request.method,request.url)))
            page.goto(base+'/analysis/#photo')
            assert not any('/photo_ai/' in url for _,url in requests)
            if width==1280:
                # Exercise the identical production worker on original bytes.
                for item,data in samples:
                    result=page.evaluate('''encoded=>new Promise((resolve,reject)=>{
                      const worker=new Worker('/photo-ai-worker.js');const timer=setTimeout(()=>{worker.terminate();reject(Error('inference timeout'))},180000);
                      worker.onmessage=e=>{if(e.data.type==='progress')return;clearTimeout(timer);worker.terminate();resolve(e.data)};
                      worker.onerror=e=>{clearTimeout(timer);worker.terminate();reject(Error(e.message))};
                      worker.postMessage({id:42,file:new Blob([Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))])});
                    })''',base64.b64encode(data).decode())
                    assert result['type']=='result',result
                    value=result['result'];assert value['backend']=='wasm'
                    assert abs(value['score']-item['reference_score'])<.015,(item,value)
                    assert value['verdict']==('signals' if item['label']=='upstream-generated' else 'no_signals'),value
            before_upload=len(requests)
            astronaut=Path(__file__).with_name('fixtures').joinpath('astronaut.png').read_bytes()
            page.locator('#photoFile').set_input_files({'name':'private-nasa.png','mimeType':'image/png','buffer':astronaut})
            page.locator('#photoResult').wait_for(timeout=90000)
            assert not any('/photo_ai/' in url for _,url in requests[before_upload:]),'AI model must wait for an explicit click'
            page.locator('#photoAIStart').click()
            page.wait_for_function("document.querySelector('#photoAIOutput h4')",timeout=180000)
            assert page.locator('#photoAI').get_attribute('aria-busy')=='false'
            assert page.locator('#photoAIState').inner_text()=='Проверка генерации завершена.'
            assert 'Модель' in page.locator('#photoAIOutput h4').inner_text() or 'Происхождение' in page.locator('#photoAIOutput h4').inner_text()
            if page.locator('#photoAI').get_attribute('data-verdict')=='signals':
                assert 'не доказательство' in page.locator('#photoAIOutput').inner_text()
            page.locator('#photoAIOutput summary').click();assert 'не вероятность подлинности' in page.locator('#photoAIOutput').inner_text()
            assert 'намерение' not in page.locator('#photoAIOutput h4').inner_text()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            page.screenshot(path=str(output/f'photo-ai-{width}.png'),full_page=True)
            # Too-small input abstains and cannot inherit an old score.
            page.locator('#photoFile').set_input_files({'name':'small.png','mimeType':'image/png','buffer':png(64,64)})
            page.locator('#photoResult').wait_for(timeout=90000);assert page.locator('#photoAIOutput').inner_text()==''
            page.locator('#photoAIStart').click();page.locator('#photoAI[data-verdict=not_analysed]').wait_for(timeout=30000)
            assert 'Разрешение слишком мало' in page.locator('#photoAIOutput').inner_text()
            # Cancellation and a failed model download never become a negative verdict.
            if width==1280:
                original=Path(__file__).resolve().parents[1].joinpath('photo-ai-worker.js').read_text()
                page.route('**/photo-ai-worker.js*',lambda route:route.fulfill(body='setTimeout(()=>{'+original+'},1500);',content_type='text/javascript'))
                page.locator('#photoAIStart').click();page.locator('#photoAICancel').click()
                assert page.locator('#photoAI').get_attribute('aria-busy')=='false'
                assert 'отменена' in page.locator('#photoAIState').inner_text()
                page.unroute('**/photo-ai-worker.js*')
                page.locator('#photoFile').set_input_files({'name':'private-retry.png','mimeType':'image/png','buffer':astronaut})
                page.locator('#photoResult').wait_for(timeout=90000)
                page.route('**/vendor/photo_ai/model.onnx*',lambda route:route.fulfill(status=503,body='unavailable'))
                page.locator('#photoAIStart').click();page.wait_for_function("!document.querySelector('#photoAIStart').disabled",timeout=90000)
                assert 'недоступна' in page.locator('#photoAIState').inner_text()
                assert page.locator('#photoAIOutput').inner_text()==''
                assert page.locator('#photoAI').get_attribute('data-verdict') is None
            assert not errors,errors
            assert all(method=='GET' for method,_ in requests),requests
            assert not any('private-' in url for _,url in requests)
            assert not any(url.startswith(('https://','http://')) and not url.startswith(base) for _,url in requests if 'googleapis.com' not in url and 'gstatic.com' not in url)
        finally:context.close()
    print('Photo AI: actual WASM reference scores, known NASA false-positive disclosure, lazy self-hosted assets, abstention, cancellation, failure, private files and mobile layout passed',flush=True)


if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--site',type=Path,required=True);args=parser.parse_args()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(args.site)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
            photo_ai_ui(browser,f'http://127.0.0.1:{server.server_port}');browser.close()
    finally:server.shutdown();server.server_close()
