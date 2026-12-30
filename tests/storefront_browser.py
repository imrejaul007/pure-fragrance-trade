"""Exercise the private storefront without reaching the enquiry provider."""
import os
from pathlib import Path
import subprocess
import tempfile
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    root = Path(folder)
    build = root / 'build.mjs'
    build.write_bytes(Path('trade-storefront/build.mjs').read_bytes())
    subprocess.run(['node', str(build)], check=True, env={'PATH': os.environ['PATH']})
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
    errors = []
    for width in (320, 390, 768, 1440):
        page = browser.new_page(viewport={'width': width, 'height': 900})
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.route('https://**/*', lambda route: route.abort())
        for ar in (False, True):
            def visit(name):
                page.goto((root / 'dist' / name).as_uri())
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,name)
            visit('ar.html' if ar else 'index.html')
            page.select_option('#scent-house', label='RASM AL RIH')
            page.fill('#scent-query', 'amber Majlis')
            assert page.locator('#scents a:visible').count() == 1
            page.fill('#scent-query', 'no-such-fragrance')
            assert page.locator('#scents a:visible').count() == 0
            page.click('#scent-reset')
            assert page.locator('#scents a:visible').count() == 22
            page.locator('#scents a').first.click()
            assert page.locator('input[name=product]').input_value() == 'rasm-al-rih-majlis'
            visit('service-0-ar.html' if ar else 'service-0.html')
            fields = page.locator('.compare input')
            for i,v in enumerate(['90','10','10','0','10','100','10']):
                fields.nth(i).fill(v)
            result = page.locator('[data-difference]')
            assert ('متساوية' if ar else 'Equal') in result.inner_text()
            fields.nth(3).fill('10')
            assert ('أقل' if ar else 'less') in result.inner_text()
            fields.nth(4).fill('11')
            assert not result.inner_text()
            page.click('.compare button[type=reset]')
            assert not any(page.locator('.compare output').all_text_contents())
        page.close()
    browser.close()
    assert not errors, errors
