import os
from playwright.sync_api import sync_playwright
with sync_playwright() as t:
 b=t.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 page=b.new_page()
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def go(path):page.goto("http://127.0.0.1:8133"+path)
 for w in (1440,320,390,768):
    page.set_viewport_size(dict(width=w,height=920))
    for p in ['/','/suppliers','/oils/lavender','/fragrance-oil-calculator','/shop','/ar','/request-quote','/recipes/rose-oud-perfume']:
        go(p)
        if os.getenv('PFT_CAPTURES') and w in (390,1440) and p in ('/','/oils/lavender','/suppliers','/shop'):
            page.screenshot(path='captures/'+(p.strip('/').replace('/','-')or 'home')+'-'+str(w)+'.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth')<=w,(w,p)
        if p=='/':
            assert page.locator('h1').count()==1
            page.click('#theme')
            if w<1000:
                page.click('#menu');page.keyboard.press('Escape');assert page.get_attribute('#menu','aria-expanded')=='false'
        if p=='/fragrance-oil-calculator':
            print(page.inner_text('output'));page.select_option('[name=mode]','finished');assert '460 g' in page.inner_text('output')
            page.select_option('[name=convert]','Mass and ml');page.fill('[name=density]','0.8');assert '50 ml'in page.inner_text('output')
        if p=='/recipes/rose-oud-perfume':
            page.fill('[name=mass]','200');assert '90.000' in page.locator('output').first.inner_text()
 go('/request-quote?shop=aldrome')
 for name,val in dict(email='buyer@example.org',subject='A test',application='Candle',quantity='2',destination='India').items():page.fill('[name='+name+']',val)
 page.check('[name=consent]');page.click('button:text("Review request")')
 assert 'Aldrome' in page.inner_text('main')
 page.check('[name=consent]');page.click('button:text("Submit request")')
 assert 'Reference' in page.inner_text('main')
 assert not errors,errors
 print('Browser checks finished')
