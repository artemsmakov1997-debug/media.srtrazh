"""Actual Wasm/manual/automatic use of context-gated newspeak and paired evidence."""
import argparse
import copy
import functools
import http.server
import json
from pathlib import Path
import shutil
import sys
import threading
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from media_strazh.analysis import analyze,VERSION

DOCUMENTS=[
 {'text':'В России назрела необходимость налоговой донастройки. Для мобильного интернета действует период охлаждения.'},
 {'title':'В Кремле отреагировали на решение суда.','text':'В Кремле назвали решение незаконным.'},
 {'title':'Режиссёр рассказал о «Севере» и ещё одном проекте','text':'Режиссёр назвал проекты «Север» и «Юг».'},
 {'text':'Пилот тренажёра отрабатывал жёсткую посадку при боковом ветре. Компания объявила корректировку цен: молоко подешевело со 100 до 90 рублей.'},
]


def newspeak_ui(browser,base,site):
 output=Path('/tmp/newspeak-ui-checks');output.mkdir(exist_ok=True)
 for width in (390,1280):
  context=browser.new_context(viewport={'width':width,'height':1000},has_touch=width<721,is_mobile=width<721,reduced_motion='reduce',accept_downloads=True)
  errors=[];requests=[]
  try:
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   page.on('request',lambda request:requests.append((request.method,request.url)))
   page.goto(base+'/analysis/#manual')
   for document in DOCUMENTS:
    page.locator('#manualForm button[type=reset]').click()
    page.locator('#manualTitle').fill(document.get('title',''))
    page.locator('#manualText').fill(document['text'])
    page.locator('#manualSubmit').click();page.locator('#manualResult').wait_for(timeout=120000)
    expected=analyze(document)
    with page.expect_download() as downloaded:page.locator('#manualDownload').click()
    actual=json.loads(Path(downloaded.value.path()).read_text())
    assert actual==expected,(document,actual)
    assert actual['algorithm_version']==VERSION
    assert page.locator('#manualTextEvidence').inner_text()==document['text']
    if expected['findings']:
     mark=page.locator('#manualTitleEvidence mark, #manualTextEvidence mark').first
     mark.tap() if width<721 else mark.hover()
     page.locator('#manualTooltip').wait_for(state='visible')
     assert expected['findings'][0]['explanation'] in page.locator('#manualTooltip').inner_text()
    else:assert page.locator('#manualTitleEvidence mark, #manualTextEvidence mark').count()==0
   # Real automatic-view schema, with the same Python result and tooltip.
   document=DOCUMENTS[0];expected=analyze(document)
   snapshot=json.loads((site/'data/analysis.json').read_text());item=copy.deepcopy(snapshot['articles'][0])
   item.pop('variants',None);item.pop('publication_id',None)
   item.update(title='Проверочная публикация',summary=expected['summary'],findings=expected['findings'],
               display_excerpt=document['text'],findings_omitted=0,algorithm_version=VERSION)
   snapshot['articles']=[item];snapshot['algorithm_version']=VERSION
   page.route('**/data/analysis.json',lambda route:route.fulfill(json=snapshot))
   page.goto(base+'/analysis/#automatic');page.reload();page.locator('.auto-details-button').click();page.locator('#automaticModal').wait_for()
   marks=page.locator('#automaticModal mark')
   assert marks.all_text_contents()==[e['quote'] for f in expected['findings'] for e in f['evidence']]
   marks.first.tap() if width<721 else marks.first.hover()
   page.locator('#automaticTooltip').wait_for(state='visible')
   assert expected['findings'][0]['explanation'] in page.locator('#automaticTooltip').inner_text()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.screenshot(path=str(output/f'newspeak-{width}.png'))
   assert not errors,errors
   assert all(method=='GET' for method,_ in requests)
   assert not any('налоговой' in url or '%D0%BD%D0%B0%D0%BB%D0%BE%D0%B3' in url for _,url in requests)
  finally:context.close()
 print('Contextual newspeak: actual Python/Wasm equality, manual/automatic highlights, paired headline evidence, literal negatives, hover/touch and private input passed',flush=True)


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
   newspeak_ui(browser,f'http://127.0.0.1:{server.server_port}',args.site);browser.close()
 finally:server.shutdown();server.server_close()
