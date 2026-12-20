"""Five PRO tabs, real-data rendering contracts and retired public routes."""
from pathlib import Path
import json

def pro_ui(browser,base,site):
    for width in (320,390,720,1280,1920):
        context=browser.new_context(viewport={'width':width,'height':900},has_touch=width<721,is_mobile=width<721,reduced_motion='reduce')
        page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        assert page.request.get(base+'/business/').status==404
        assert page.request.get(base+'/business.html').status==404
        page.goto(base+'/analysis/')
        assert page.locator('#storiesPanel .section-head').count()==0
        tabs=page.locator('.analysis-tabs [data-mode]')
        assert tabs.all_text_contents()==['Сравнение публикаций','История правок','Автоматический анализ','Самостоятельная проверка','Анализ фото']
        page.evaluate('document.fonts.ready')
        boxes=tabs.evaluate_all('els=>els.map(el=>({y:el.getBoundingClientRect().y}))')
        assert (abs(boxes[0]['y']-boxes[3]['y'])<2)==(width>720)
        for mode in ('stories','history','automatic','manual','photo'):
            page.locator('[data-mode='+mode+']').click()
            assert page.locator('#'+mode+'Panel').is_visible()
            guide=page.locator('#'+mode+'Panel > .pro-guide')
            assert guide.is_visible() and guide.locator('p').inner_text()
            verb={'stories':'Сравнивайте','history':'Смотрите','automatic':'Изучайте','manual':'Исследуйте','photo':'Проверяйте'}[mode]
            assert guide.locator('p').inner_text().startswith(verb+' ')
            assert guide.locator('p').count()==1
            assert guide.locator('h1,h2,h3,h4,.pro-guide-label,.pro-guide-note').count()==0
            metrics=guide.locator('p').evaluate('el=>({lines:el.offsetHeight/parseFloat(getComputedStyle(el).lineHeight),width:el.clientWidth,font:getComputedStyle(el).font,text:el.textContent})')
            assert metrics['lines']<=3.05,(width,mode,metrics)
            assert guide.evaluate('el=>el===el.parentElement.firstElementChild')
            assert guide.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            assert guide.evaluate('''el=>{
                const luminance=color=>{
                    const rgb=color.match(/[\\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4});
                    return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];
                };
                const contrast=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
                const style=getComputedStyle(el),copy=getComputedStyle(el.querySelector('p'));
                let parent=el.parentElement;
                while(parent.parentElement&&getComputedStyle(parent).backgroundColor==='rgba(0, 0, 0, 0)')parent=parent.parentElement;
                const surface=luminance(style.backgroundColor),background=luminance(getComputedStyle(parent).backgroundColor);
                return copy.textAlign==='center'&&contrast(surface,background)>=1.4&&contrast(luminance(copy.color),surface)>=4.5;
            }''')
            if width in (390,1280):
                output=Path('/tmp/pro-layout-checks');output.mkdir(exist_ok=True)
                guide.screenshot(path=str(output/f'guide-{mode}-{width}.png'))
            assert sum(page.locator('#'+name+'Panel').is_visible() for name in ('stories','history','automatic','manual','photo'))==1
            assert page.locator('[data-mode='+mode+']').get_attribute('aria-selected')=='true'
        page.locator('[data-mode=stories]').click();page.locator('#storiesContent .pro-empty, #storiesContent .pro-story').first.wait_for()
        page.locator('[data-mode=stories]').press('ArrowRight');assert page.locator('#historyPanel').is_visible()
        page.locator('[data-mode=history]').press('End');assert page.locator('#photoPanel').is_visible()
        page.locator('[data-mode=photo]').press('ArrowRight');assert page.locator('#storiesPanel').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        # Deterministic real-schema fixture, never part of public production data.
        items=[]
        for number in range(4):
            title=f'Редакция {number}: закроют две полосы'
            body=f'Полный текст {number}.\nЗакроют две полосы. '+('Длинный абзац. '*150)+'Конец сохранённой публикации. <script>не HTML</script>'
            items.append({'source':f'Редакция {number}','url':f'https://tass.ru/test/{number}',
                          'published_at':'2026-11-19T10:00:00Z','title':title,'source_id':str(number),'focus':'Последствия для людей','focus_explanation':'Подчёркнуты последствия для людей.',
                          'phrases':[{'text':f'Редакция {number}: ','changed':False},{'text':'закроют','changed':True},{'text':' две полосы','changed':False}],
                          'text':body,'text_phrases':[{'text':f'Полный текст {number}.\n','changed':False},{'text':'Закроют','changed':True},{'text':body.split('Закроют',1)[1],'changed':False}]})
        # Simulate an older snapshot that has no body yet for one publication.
        items[-1].pop('text');items[-1].pop('text_phrases')
        fixture={'schema_version':'pro-evidence-2.0','stories':[
            {'topic':'Права и свободы','title':'Общий заголовок сюжета','comparison':[{'id':'human_impact','label':'Последствия для людей','items':[{'source':'Редакция 0','accent':'Последствия для людей','evidence':{'field':'title','quote':'закроют две полосы'}}]}],'items':items},
            {'topic':'Международные переговоры','title':'Другой сюжет','items':items[:2]}],
            'history':[{'source':'Редакция','url':'https://tass.ru/test','versions':[{'before':[{'text':'все полосы','changed':True}],'after':[{'text':'две полосы','changed':True}],'before_at':'2026-11-19T10:00:00Z','after_at':'2026-11-19T11:00:00Z','kind':'title','title':'Закроют две полосы','significance':{'kind':'content','reasons':[{'label':'Масштаб утверждения','explanation':'Все заменили на часть.'}]} }]}]}
        fixture['history'][0]['follow_up']={'status':'details_added','saved_versions_only':True,'truth_checked':False,'first_at':'2026-11-19T10:00:00Z','observed_at':'2026-11-19T11:00:00Z'}
        fixture['history'][0]['versions'].append({'kind':'title','title':'Корректура не должна быть показана','before':[{'text':'прием','changed':True}],'after':[{'text':'приём','changed':True}],'significance':{'kind':'editorial'}})
        older=dict(fixture['history'][0]['versions'][0],before=[{'text':'ни одной полосы','changed':True}],after=[{'text':'все полосы','changed':True}],before_at='2026-11-19T08:00:00Z',after_at='2026-11-19T09:00:00Z')
        fixture['history'][0]['versions'].insert(0,older)
        fixture['stories'][0]['comparison'].append({'label':'Решение','items':[
            {'source':'Редакция 2','accent':'Ограничение движения','evidence':{'field':'text','quote':'Закроют две полосы.'}}]})
        older['before'].insert(0,{'text':'Не перекроют ','changed':False})
        page.route('**/data/pro.json',lambda route:route.fulfill(json=fixture))
        page.goto(base+'/analysis/#stories');page.reload()
        page.locator('.pro-story').first.wait_for()
        page.locator('#storySearch').fill('Редакция 3')
        assert page.locator('.pro-headline .pro-meta span').first.inner_text()=='Редакция 3'
        page.locator('#storySearch').fill('другой сюжет');assert page.locator('.pro-story').count()==1
        page.locator('#storySearch').fill('<img src=x onerror=alert(1)>');assert page.locator('.pro-story').count()==0
        page.locator('#storySearch').fill('');assert page.locator('.pro-story').count()==2
        trigger=lambda locator:locator.tap() if width<=720 else locator.click()
        first=page.locator('.pro-story').first
        assert first.locator('.pro-headline').count()==3
        assert first.locator('.pro-show-all').count()==1
        first.locator('.pro-comparison-details summary').click()
        assert 'Последствия для людей' in first.locator('.pro-comparison-details').inner_text()
        trigger(first.locator('.pro-axis').last)
        assert first.locator('.pro-example q').inner_text()=='Закроют две полосы.'
        assert first.locator('.pro-evidence-scope').inner_text()=='Начало текста'
        assert first.locator('.pro-focus').count()==3
        trigger(first.locator('h3 mark').first)
        assert first.locator('.pro-inline-note').first.is_visible()
        assert 'не доказывает манипуляцию' in first.locator('.pro-inline-note').first.inner_text()
        assert page.locator('.pro-story').nth(1).locator('.pro-headline').count()==2
        assert page.locator('.pro-story').nth(1).locator('.pro-show-all').count()==0
        assert first.locator('.pro-story-count').inner_text()=='4 публикации'
        heading=first.locator('.pro-story-heading')
        assert heading.evaluate('el=>{const size=parseFloat(getComputedStyle(el.querySelector("h3")).fontSize);return size>=16&&size<=21}')
        assert first.evaluate('el=>parseFloat(getComputedStyle(el).marginBottom)>=20')
        cards=first.locator('.pro-headline').evaluate_all('els=>els.map(el=>el.getBoundingClientRect())')
        if width>980:
            assert max(c['top'] for c in cards)-min(c['top'] for c in cards)<1, cards
            assert all(a['right']<=b['left']+1 for a,b in zip(cards,cards[1:])), cards
        else:
            assert all(a['bottom']<=b['top']+1 for a,b in zip(cards,cards[1:])), cards
        assert first.locator('.pro-publication-more').first.evaluate('el=>el.getBoundingClientRect().height')>=(34 if width>=1100 else 43)
        output=Path('/tmp/pro-layout-checks');output.mkdir(exist_ok=True)
        if width in (390,1280):page.screenshot(path=str(output/f'comparisons-{width}.png'),full_page=True)
        trigger(first.locator('.pro-publication-more').first)
        detail=page.locator('#proPublicationModal')
        detail.wait_for(state='visible')
        assert detail.locator('.pro-publication-text').inner_text()==items[0]['text']
        assert detail.locator('script').count()==0
        assert detail.locator('.pro-publication-text mark').inner_text()=='Закроют'
        trigger(detail.locator('.pro-publication-text mark'))
        assert 'не доказывает манипуляцию' in detail.locator('.pro-explanation').inner_text()
        assert detail.locator('a').get_attribute('href')==items[0]['url']
        assert detail.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
        assert page.evaluate('document.body.style.overflow')=='hidden'
        if width in (390,1280):page.screenshot(path=str(output/f'publication-{width}.png'))
        page.keyboard.press('Escape');detail.wait_for(state='hidden')
        trigger(first.locator('.pro-show-all'))
        all_dialog=page.locator('#proStoryModal');all_dialog.wait_for(state='visible')
        assert all_dialog.locator('.pro-headline').count()==4
        assert all_dialog.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
        if width in (390,1280):page.screenshot(path=str(output/f'all-publications-{width}.png'))
        trigger(all_dialog.locator('.pro-publication-more').nth(3))
        detail.wait_for(state='visible')
        assert 'пока не сохранён' in detail.locator('.pro-empty').inner_text()
        # Native focus trapping includes both Tab directions and nested Escape.
        detail.locator('.pro-dialog-close').focus();page.keyboard.press('Shift+Tab')
        assert detail.locator('a').evaluate('el=>el===document.activeElement'),page.evaluate('document.activeElement.outerHTML')
        page.keyboard.press('Tab');assert detail.locator('.pro-dialog-close').evaluate('el=>el===document.activeElement')
        trigger(detail.locator('.pro-dialog-close'));detail.wait_for(state='hidden')
        assert all_dialog.is_visible()
        assert page.evaluate('document.body.style.overflow')=='hidden'
        page.keyboard.press('Escape');all_dialog.wait_for(state='hidden')
        assert page.evaluate('document.body.style.overflow')==''
        assert first.locator('.pro-show-all').evaluate('el=>el===document.activeElement')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert page.locator('#historyPanel .section-head').count()==0
        page.locator('[data-mode=history]').click();assert page.locator('.pro-version del').inner_text()=='все полосы';assert page.locator('.pro-version ins').inner_text()=='две полосы';assert 'МСК' in page.locator('.pro-revision').inner_text()
        assert page.locator('.pro-revision .pro-diff').count()==1
        page.locator('.pro-follow-up-details summary').click()
        assert 'распознано новое уточнение' in page.locator('.pro-follow-up').inner_text()
        assert 'Достоверность сообщения не проверялась' in page.locator('.pro-follow-up').inner_text()
        assert 'Масштаб утверждения' in page.locator('.pro-revision-reasons').inner_text()
        assert 'Корректура не должна' not in page.locator('#historyContent').inner_text()
        versions=page.locator('.pro-version-switcher select');assert versions.locator('option').count()==2
        versions.select_option('0');assert page.locator('.pro-version ins').inner_text()=='все полосы'
        versions.select_option('1');assert page.locator('.pro-version ins').inner_text()=='две полосы'
        page.locator('#historySearch').fill('Не перекроют ни одной полосы')
        assert versions.input_value()=='0'
        compact=page.get_by_label('Только изменения')
        compact.check()
        assert page.locator('.pro-version p').first.inner_text()=='ни одной полосы'
        compact.uncheck()
        assert 'Не перекроют' in page.locator('.pro-version p').first.inner_text()
        assert versions.input_value()=='0'
        page.locator('#historySearch').fill('несуществующая публикация');assert page.locator('.pro-revision').count()==0
        page.locator('#historySearch').fill('');assert page.locator('.pro-revision').count()==1
        page.locator('.pro-history-policy summary').click()
        assert '30.11.2026' in page.locator('.pro-history-policy').inner_text()
        actions=page.locator('.pro-revision .pro-source-actions')
        assert actions.evaluate("el=>{const s=getComputedStyle(el),a=el.querySelector('a').getBoundingClientRect(),r=el.getBoundingClientRect();return ['flex-end','flow-end'].includes(s.justifyContent)&&parseFloat(s.paddingTop)>=20&&Math.abs(a.right-r.right)<2}")
        if width in (390,1280):page.screenshot(path=str(output/f'history-{width}.png'),full_page=True)
        page.select_option('#historyKind','text');assert page.locator('#historyContent .pro-empty').is_visible()
        for url in ('/','/help/','/about/'):
            page.goto(base+url);assert page.locator('a[href*="business"]').count()==0;assert 'Бизнес' not in page.locator('body').inner_text()
            if not page.locator('a.pro-nav-link').is_visible():page.locator('#burgerBtn').click()
            page.locator('a.pro-nav-link').click()
            page.wait_for_url('**/analysis/')
            assert page.locator('.pro-gateway-dialog').count()==0
            assert page.locator('.analysis-tabs').is_visible()
        assert not errors,errors
        context.close()
    assert not (site/'business.html').exists() and not (site/'business/index.html').exists()
    print('Five PRO tabs, responsive layout, data, diffs, filters, navigation and removed routes passed')


if __name__=='__main__':
    import argparse,functools,http.server,threading,shutil
    from playwright.sync_api import sync_playwright
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--site',type=Path,required=True);args=parser.parse_args()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(args.site)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
            pro_ui(browser,f'http://127.0.0.1:{server.server_port}',args.site);browser.close()
    finally:server.shutdown();server.server_close()
