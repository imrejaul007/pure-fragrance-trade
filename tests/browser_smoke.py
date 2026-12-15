import os
from playwright.sync_api import sync_playwright
with sync_playwright() as t:
 b=t.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 page=b.new_page()
 page.on('pageerror',lambda e:print('ERROR',e))
 def go(path):page.goto("http://127.0.0.1:8133"+path)
 for w in (1440,320,390,768):
    page.set_viewport_size(dict(width=w,height=920))
    for p in ['/','/suppliers','/oils/lavender','/fragrance-oil-calculator','/shop','/ar','/request-quote','/recipes/rose-oud-perfume']:
        go(p)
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
 print('Browser checks finished')
