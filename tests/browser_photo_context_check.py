"""Actual local visual model inference, single-upload UI, privacy and responsive PRO."""
import binascii
import functools
import http.server
import json
from pathlib import Path
import shutil
import struct
import threading
import zlib


def png(width, height, rectangle=None, invert=False):
    import math
    x0, y0 = rectangle or (0, 0)
    raw = bytearray()
    for row in range(height):
        raw.append(0)
        for col in range(width):
            x, y = col + x0, row + y0
            values = [110 + 65 * math.sin(x * .13) + 45 * math.cos(y * .19),
                      120 + 75 * math.cos(x * .09 + y * .12), 115 + 80 * math.sin(y * .14 - x * .1)]
            if 48 < x < 105 and 30 < y < 79:
                values = [210, 65 + y, 35 + x]
            rgb = [max(0, min(255, round(v))) for v in values]
            raw.extend(255 - v if invert else v for v in rgb)
    def chunk(tag, value):
        return struct.pack('>I', len(value)) + tag + value + struct.pack('>I', binascii.crc32(tag + value) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def photo_ui(browser, base):
    output = Path('/tmp/photo-context-checks'); output.mkdir(exist_ok=True)
    astronaut = Path(__file__).with_name('fixtures').joinpath('astronaut.png').read_bytes()
    upload = lambda value, name='private-local-photo.png': {'name': name, 'mimeType': 'image/png', 'buffer': value}
    for width in (320, 390, 768, 1280, 1920):
        context = browser.new_context(viewport={'width': width, 'height': 950}, has_touch=width<721,
                                      is_mobile=width<721, reduced_motion='reduce')
        try:
            page = context.new_page(); errors=[]; requests=[]
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('request', lambda req: requests.append((req.method, req.url)))
            page.goto(base+'/analysis/#photo'); page.evaluate('document.fonts.ready')
            assert page.locator('#tab-photo').inner_text()=='Анализ фото'
            assert page.locator('#photoPanel > .pro-guide').is_visible()
            frame=page.locator('.photo-upload-frame')
            assert frame.inner_text().strip()=='Загрузите фото'
            assert frame.evaluate('el=>{const r=el.getBoundingClientRect(),b=el.querySelector("button").getBoundingClientRect();return Math.abs((r.left+r.right-b.left-b.right)/2)<2&&Math.abs((r.top+r.bottom-b.top-b.bottom)/2)<2}')
            assert page.locator('#photoPanel textarea, #photoReference, #photoSubmit').count() == 0
            assert not any('/face_mesh/' in url for _,url in requests), 'Model must be lazy'
            with page.expect_file_chooser() as picker:
                page.locator('#photoUpload').click()
            picker.value.set_files(upload(astronaut))
            page.locator('#photoResult').wait_for(state='visible', timeout=90000)
            assert 'Распознано лиц: 1' in page.locator('#photoFindings').inner_text(),page.locator('#photoFindings').inner_text()
            assert page.locator('[data-signal=mouth]').count()==1
            assert page.locator('.photo-face-box').count()==1
            assert page.locator('#photoReplay').is_hidden()
            mouth=page.locator('[data-region=mouth] .photo-face-box')
            assert mouth.evaluate('''box=>{
                const r=box.getBoundingClientRect(),img=document.querySelector('#photoImage').getBoundingClientRect();
                const x=(r.x+r.width/2-img.x)/img.width,y=(r.y+r.height/2-img.y)/img.height;
                return x>.41 && x<.48 && y>.26 && y<.32 && r.width<img.width*.15 && r.height<img.height*.08;
            }'''), mouth.bounding_box()
            page.locator('#photoOriginal').click()
            assert mouth.is_hidden()
            page.locator('[data-signal=mouth]').click()
            assert mouth.is_visible()
            page.locator('[data-region=mouth] button').click()
            assert page.locator('[data-signal=mouth]').evaluate('card=>document.activeElement===card')
            assert 'речи или улыбке' in page.locator('[data-signal=mouth]').inner_text()
            assert page.locator('iframe[title="Локальная модель лица"]').count()==0
            assert page.locator('#photoPanel').get_attribute('aria-busy')=='false'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert page.locator('#photoImage').evaluate('el=>el.getBoundingClientRect().height<=421')
            if width in (390,1280):page.screenshot(path=str(output/f'visual-photo-{width}.png'),full_page=True)
            # Real model inference on a rotated original, not stubbed face landmarks.
            if width==1280:
                rotated=page.evaluate('''async()=>{const img=document.querySelector('#photoImage');await img.decode();const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d');x.fillStyle='#bbb';x.fillRect(0,0,512,512);x.translate(256,256);x.rotate(Math.PI/6);x.drawImage(img,-256,-256,512,512);return [...new Uint8Array(await(await new Promise(r=>c.toBlob(r,'image/png'))).arrayBuffer())];}''')
                page.locator('#photoFile').set_input_files(upload(bytes(rotated),'rotated.png'))
                page.locator('#photoResult').wait_for(state='visible',timeout=90000)
                assert page.locator('[data-signal=roll]').count()==1,page.locator('#photoFindings').inner_text()
                page.locator('[data-signal=roll]').click()
                assert page.locator('[data-region=roll].selected polyline').first.is_visible()
                assert page.locator('[data-signal=roll]').get_attribute('aria-pressed')=='true'
                assert page.locator('[data-region=roll] .photo-number').inner_text()==page.locator('[data-signal=roll] .photo-number').inner_text()
                # Invalid and oversized uploads must not run the model or retain a prior result.
                for data, expected in ((b'<svg onload="alert(1)"/>','JPEG, PNG и WebP'),(bytes(12*1024*1024+1),'12 МБ')):
                    page.locator('#photoFile').set_input_files(upload(data))
                    page.locator('#photoError').wait_for()
                    assert expected in page.locator('#photoError').inner_text()
                    assert page.locator('#photoResult').is_hidden()
                # Cancelling during a real model load leaves no iframe or pending result.
                original_frame=Path(__file__).resolve().parents[1].joinpath('photo-face-frame.js').read_text()
                page.route('**/photo-face-frame.js*',lambda route:route.fulfill(content_type='text/javascript',body='setTimeout(()=>{'+original_frame+'},1500);'))
                page.locator('#photoFile').set_input_files(upload(astronaut))
                page.locator('#photoPreview').wait_for()
                page.locator('[data-mode=automatic]').click()
                page.locator('iframe[title="Локальная модель лица"]').wait_for(state='hidden')
                page.locator('[data-mode=photo]').click()
                assert page.locator('#photoResult').is_hidden()
                assert page.locator('#photoPanel').get_attribute('aria-busy')=='false'
            assert not errors,errors
            assert all(method=='GET' for method,_ in requests),requests
            assert all('private-local-photo' not in url for _,url in requests)
            model_urls=[url for _,url in requests if '/face_mesh/' in url]
            assert model_urls and all(url.startswith(base+'/vendor/face_mesh/') for url in model_urls),model_urls
            assert not any(url.startswith(('http://','https://')) and not url.startswith(base) for _,url in requests if 'googleapis.com' not in url and 'gstatic.com' not in url),requests
        finally:context.close()
    # Failure is explicitly partial; loading a second file wins over an unfinished first.
    context=browser.new_context(viewport={'width':390,'height':900},has_touch=True,is_mobile=True)
    try:
        page=context.new_page()
        # A terminated worker can still have an error event queued. It must not
        # reject processing of the newly selected file.
        page.add_init_script('''if(window===window.top){const Original=window.Worker;window.Worker=class extends Original{terminate(){const handler=this.onerror;super.terminate();setTimeout(()=>{if(handler)handler(new ErrorEvent('error',{message:'queued error after cancellation'}));},0);}};}''')
        page.route('**/vendor/face_mesh/face_mesh.js',lambda route:route.abort())
        page.goto(base+'/analysis/#photo')
        page.locator('#photoFile').set_input_files(upload(astronaut))
        page.locator('#photoResult').wait_for(timeout=90000)
        page.locator('#photoReplay').tap()
        page.locator('.scanning .photo-sweep').wait_for()
        page.locator('.scanning').wait_for(state='detached',timeout=8000)
        assert not page.locator('.photo-face-box').count()
        assert 'Проверено только освещение' in page.locator('.photo-partial').inner_text()
        assert 'Распознано лиц: 0' not in page.locator('#photoResult').inner_text()
        page.locator('#photoFile').set_input_files(upload(astronaut,'old.png'))
        page.locator('#photoFile').set_input_files(upload(png(160,120),'latest.png'))
        page.locator('#photoResult').wait_for(timeout=90000)
        assert page.locator('#photoImage').evaluate('el=>el.naturalWidth')==160
        assert page.locator('.photo-face-box').count()==0
    finally:context.close()
    print('Photo: actual local face model, mouth, rotated pose, five viewports, privacy, input validation, cancellation and partial analysis passed',flush=True)

if __name__ == '__main__':
    import argparse
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', required=True, type=Path)
    args = parser.parse_args()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(args.site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=shutil.which('chromium') or None, args=['--no-sandbox'])
            photo_ui(browser, f'http://127.0.0.1:{server.server_port}')
            browser.close()
    finally:
        server.shutdown(); server.server_close()
