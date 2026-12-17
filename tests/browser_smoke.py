import os
from playwright.sync_api import sync_playwright
with sync_playwright() as t:
 b=None
 errors=[]

 def go(path):page.goto("http://127.0.0.1:8133"+path)
 for w in (1440,320,390,768):
    if b:b.close()
    b=t.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu','--disable-dev-shm-usage','--no-zygote','--disable-extensions','--disable-background-timer-throttling'])
    page=b.new_page()
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_viewport_size(dict(width=w,height=920))
    for p in ['/','/research','/faq','/guides/bulk-fragrance-oils','/ar/research','/ar/faq','/suppliers-in/india','/ar/suppliers-in/india','/suppliers','/suppliers/bitter-creek','/suppliers/candle-deli','/oils/lavender','/fragrance-oil-calculator','/shop','/ar','/ar/oils?oil=/oils/amber&size=16','/ar/suppliers?country=India','/ar/uae','/ar/oils/lavender','/ar/suppliers/aldrome','/ar/request-quote?shop=aldrome','/ar/scents/floral','/request-quote','/recipes/rose-oud-perfume']:
        print(w,p,flush=True)
        go(p)
        if os.getenv('PFT_CAPTURES') and w in (390,1440) and p in ('/','/oils/lavender','/suppliers','/shop'):
            page.screenshot(path='captures/'+(p.strip('/').replace('/','-')or 'home')+'-'+str(w)+'.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth')<=w,(w,p)
        if p=='/':
            assert page.locator('h1').count()==1
            page.click('#theme')
            if w<1000:
                page.click('#menu');page.keyboard.press('Escape');assert page.get_attribute('#menu','aria-expanded')=='false'
        if p.startswith('/ar'):
            assert page.get_attribute('html','dir')=='rtl'
            assert page.locator('main h1').count()==1
            assert page.locator('header a:text-is("EN")').count()==1
        if p=='/ar/oils/lavender':
            assert 'الخزامى' in page.inner_text('h1')
            assert page.locator('tbody tr').count()==22
            assert page.locator('.scroll').first.get_attribute('tabindex')=='0'
            assert page.locator('.tools a').first.get_attribute('href')=='/oils/lavender'
        if p=='/faq':
            page.fill('main input[name=q]','16 fl oz')
            page.get_by_role('button',name='Find answers').click()
            assert page.locator('main section').count()==1
            page.locator('main .tabs a').first.click()
            assert page.url.endswith('#units')
        if p=='/research':
            assert page.locator('main tbody').count()==2
            assert all(body.locator('tr').count()==14 for body in page.locator('main tbody').all())
        if p=='/suppliers/bitter-creek':
            assert 'Direct enquiries paused' in page.inner_text('main')
            assert not page.locator('a[href*="request-quote?shop=bitter-creek"]').count()
        if p=='/suppliers/candle-deli':
            assert 'What the source shows' in page.inner_text('main')
        if p=='/fragrance-oil-calculator':
            assert '540 g' in page.inner_text('output')
            page.select_option('[name=mode]','finished');assert '460 g' in page.inner_text('output')
            page.select_option('[name=convert]','Mass and ml');page.fill('[name=density]','0.8');assert '50 ml'in page.inner_text('output')
            page.select_option('[name=convert]','Mass')
            page.fill('[name=mass]','100')
            page.select_option('[name=preset]',label='Eau de parfum (alcohol)')
            assert page.input_value('[name=mode]')=='finished'
            assert 'Base 85 g' in page.inner_text('output')
            assert 'finished weight 15%' in page.inner_text('output')
            page.select_option('[name=mode]','base')
            assert '13.043478%' in page.inner_text('output')
            page.fill('[name=rate]','100')
            assert 'Enter a valid' in page.inner_text('output')
            for i in range(15):
                page.select_option('[name=preset]',str(i))
                assert page.input_value('[name=mode]')==('finished' if i in (8,9,10,11,12,13) else 'base')
        if p=='/recipes/rose-oud-perfume':
            page.fill('[name=mass]','200');assert '90.000' in page.locator('output').first.inner_text()
            page.fill('[name=mass]','1.005')
            grams=page.locator('#recipe output').all_inner_texts()
            assert sum(round(float(g)*1000) for g in grams)==1005
            for bad in ('0.001','0.0001',''):
                page.fill('[name=mass]',bad)
                assert set(page.locator('#recipe output').all_inner_texts())=={'—'}
                assert page.inner_text('#scale-status')
 go('/request-quote?shop=aldrome')
 for name,val in dict(email='buyer@example.org',subject='A test',application='Candle',quantity='2',destination='India').items():page.fill('[name='+name+']',val)
 page.check('[name=consent]');page.click('button:text("Review request")')
 assert 'Aldrome' in page.inner_text('main')
 page.check('[name=consent]');page.click('button:text("Submit request")')
 assert 'Reference' in page.inner_text('main')
 # Check narrow reflow, keyboard access and server-rendered data without JavaScript.
 page.set_viewport_size(dict(width=640,height=600))
 go('/suppliers?country=India')
 page.keyboard.press('Tab')
 assert page.evaluate("document.activeElement.getAttribute('href')")== '#main'
 page.keyboard.press('Enter')
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 # Test the accessibility tree and reduced CSS viewport at 200% and 400% equivalents.
 ax=page.context.new_cdp_session(page)
 ax.send('Accessibility.enable')
 for scale in (2,4):
    page.set_viewport_size(dict(width=1280//scale,height=1000//scale))
    for path in ('/request-quote','/ar/request-quote','/research','/ar/research','/oils/amber?size=16&unit=oz'):
        go(path)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(path,scale)
        nodes=ax.send('Accessibility.getFullAXTree')['nodes']
        roles=[(n['role']['value'],n.get('name',{}).get('value','')) for n in nodes if not n.get('ignored')]
        assert sum(role=='main' for role,_ in roles)==1,path
        assert any(role=='heading' and label for role,label in roles),path
        if 'request-quote' in path:
            for role in ('textbox','spinbutton','combobox','checkbox','button'):
                names=[label for kind,label in roles if kind==role]
                assert names and all(names),(path,role,names)
            page.keyboard.press('Tab')
            assert page.evaluate("document.activeElement.matches(':focus-visible') && getComputedStyle(document.activeElement).outlineStyle!=='none'")
        else:
            regions=[label for role,label in roles if role=='region']
            assert regions and all(regions),(path,regions)
 ax.detach()
 print('Named controls, focus and narrow reflow checks passed')
 context=b.new_context(java_script_enabled=False,viewport={'width':390,'height':844})
 plain=context.new_page()
 plain.goto("http://127.0.0.1:8133/suppliers?country=India&family=Floral")
 assert 'Aldrome' in plain.inner_text('main')
 plain.goto("http://127.0.0.1:8133/oils/amber?size=16&unit=oz")
 assert '$31.47' in plain.inner_text('main') and '400 oz' not in plain.locator('main table').first.inner_text()
 plain.goto("http://127.0.0.1:8133/ar/oils?oil=/oils/amber&size=16&unit=oz")
 assert '31.47' in plain.inner_text('main')
 assert plain.locator('main .scroll').first.get_attribute('tabindex')=='0'
 assert plain.locator('main .scroll').first.get_attribute('aria-label')
 plain.goto('http://127.0.0.1:8133/request-quote?shop=aldrome')
 for name,val in dict(email='pilot@example.org',subject='Lavender',application='Candles',quantity='5',destination='India',body='Test brief').items():
    plain.fill('[name='+name+']',val)
 plain.check('[name=consent]')
 plain.get_by_role('button',name='Review request').click()
 plain.get_by_role('button',name='Edit request').click()
 assert plain.input_value('[name=shop]')=='aldrome'
 assert plain.input_value('[name=body]')=='Test brief'
 assert plain.input_value("[name=subject]")=="Lavender"
 assert not plain.is_checked('[name=consent]')
 plain.goto('http://127.0.0.1:8133/ar/request-quote?shop=aldrome')
 assert plain.input_value('[name=shop]')=='aldrome'
 for name,val in dict(email='pilot@example.org',subject='الخزامى',application='شموع',quantity='5',destination='الهند').items():
    plain.fill('[name='+name+']',val)
 plain.check('[name=consent]')
 plain.get_by_role('button',name='مراجعة الطلب').click()
 assert 'Aldrome' in plain.inner_text('main')
 plain.get_by_role('button',name='تعديل الطلب').click()
 assert plain.input_value('[name=subject]')=='الخزامى'
 plain.check('[name=consent]')
 plain.get_by_role('button',name='مراجعة الطلب').click()
 plain.check('[name=consent]')
 plain.get_by_role('button',name='إرسال الطلب').click()
 assert 'رقم الطلب' in plain.inner_text('main')
 context.close()
 print('Keyboard and script-free comparisons finished')
 audit=b.new_context()
 probe=audit.new_page()
 probe.route('https://**/*',lambda route:route.abort())
 for width in (320,390,768,1440):
    probe.set_viewport_size(dict(width=width,height=900))
    probe.goto('http://127.0.0.1:8133/')
    image=probe.locator('.studio img')
    assert image.evaluate('i=>i.naturalWidth>0 && Math.abs(i.naturalWidth/i.naturalHeight-1.5)<0.01 && i.alt.length>0')
    chosen=image.evaluate('i=>new URL(i.currentSrc).pathname')
    assert chosen==('/studio-480.webp' if width<=768 else '/studio-768.webp'),(width,chosen)
    print('Responsive WebP',width,chosen)
    assert image.evaluate('i=>i.width>0')
    frame=probe.locator('.studio').bounding_box()
    assert frame['height']>=170 and frame['width']<=width
    probe.route('**/studio*.webp',lambda route:route.abort())
    probe.reload()
    assert image.is_hidden()
    assert probe.locator('figcaption').is_visible()
    blocked=probe.locator('.studio').bounding_box()
    assert abs(blocked['height']-frame['height'])<2
    assert probe.evaluate('document.documentElement.scrollWidth<=innerWidth')
    probe.unroute('**/studio*.webp')
    probe.goto('http://127.0.0.1:8133/suppliers')
    probe.locator('.card strong').first.evaluate("e=>e.textContent='LongSupplierName'.repeat(9)")
    assert probe.evaluate('document.documentElement.scrollWidth<=innerWidth')
 from decimal import Decimal
 from pathlib import Path
 import json
 studies=json.loads(Path('data/editorial.json').read_text())
 checked=0
 for route,item in studies.items():
    if not route.startswith('/recipes/'):continue
    probe.goto('http://127.0.0.1:8133'+route)
    shares=[int(p.rsplit(' ',1)[1][:-1]) for p in item['parts']]
    assert sum(shares)==100
    for total in (100000,1005,23789,1):
        probe.fill('#recipe [name=mass]',str(Decimal(total)/1000))
        values=probe.locator('#recipe output').all_text_contents()
        if total==1:
            assert values==['—']*len(shares)
            continue
        scaled=[Decimal(v)*1000 for v in values]
        assert len(scaled)==len(shares) and sum(scaled)==total,route
        assert all(abs(x-Decimal(total*s)/100)<1 for x,s in zip(scaled,shares)),route
    checked+=1
 assert checked==10
 print('Concentrate arithmetic checked across ten study pages')
 audit.close()
 print('Studio reflow and fallback checks passed')
 slow=b.new_context(viewport={'width':390,'height':844})
 limited=slow.new_page()
 cdp=slow.new_cdp_session(limited)
 cdp.send('Network.enable')
 cdp.send('Network.emulateNetworkConditions',dict(offline=False,latency=180,downloadThroughput=125000,uploadThroughput=62500))
 limited.goto('http://127.0.0.1:8133/')
 assert limited.locator('main img').first.evaluate('image=>image.complete && image.naturalWidth>0')
 limited.click('#theme')
 assert limited.get_attribute('html','data-theme')=='dark'
 limited.goto('http://127.0.0.1:8133/oils/amber?size=16&unit=oz')
 assert limited.get_attribute('html','data-theme')=='dark'
 assert '31.47' in limited.inner_text('main')
 assert limited.evaluate('document.documentElement.scrollWidth<=innerWidth')
 slow.close()
 print('Throttled mobile image and dark theme passed')
 assert not errors,errors
 b.close()
 print('Browser checks finished')
