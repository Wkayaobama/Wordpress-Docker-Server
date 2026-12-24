"""Offline QA. No CMS session, remote writes or contact form submissions."""
import json
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2] / '.local/shop'
CONTACT = 'https://www.h2-evo.com/#contact'


def check_export(name, others):
    data = json.loads((ROOT / f'{name}.wp.json').read_text(encoding='utf-8'))
    assert data['status'] == 'draft' and data['template'] == 'elementor_canvas'
    fragment = data['content']
    assert fragment == (ROOT / f'{name}.wp.html').read_text(encoding='utf-8')
    doc = BeautifulSoup(fragment, 'html.parser')
    assert len(doc.select('h1')) == len(doc.select('main')) == 1
    assert not doc.select('form, script, iframe, [href*="modele-hydrogen"]')
    assert all(tag['src'].startswith('https://www.h2-evo.com/wp-content/uploads/') for tag in doc.select('img'))
    preview = 'preview=true' in others
    assert [a['href'] for a in doc.select('a[href*="preview=true"]')] == ([others] if preview else [])
    assert [a['href'] for a in doc.select('main a.shop-info, main a.shop-back')] == [others]
    nav = doc.select('#h2v-navigation .h2v-entry > a')
    assert len(nav)==6 and nav[-2]['href']=='https://www.h2-evo.com/boutique/' and nav[-1]['href']==CONTACT
    assert nav[-2]['aria-current']==('page' if name=='boutique' else 'location')
    assert len(doc.select('.shop-topics li'))==(4 if name=='boutique' else 0)
    assert [a['href'] for a in doc.select('main a.h2v-jump')] == [CONTACT]
    assert not doc.select('a[href*="/contact/"]')
    if name == 'boutique':
        assert len(doc.select('.shop-topics a[href*="10.3389/fnut.2024.1328705"]')) == 1
        assert 'électrodes sans titane' in doc.select_one('.shop-topics').get_text()
    else:
        assert 'Sans titane' in doc.select_one('.shop-table').get_text()


def test_zoom(page, button):
    start = page.url
    button.press('Enter')
    viewer = page.locator('.shop-view:popover-open')
    assert viewer.count() == 1
    assert viewer.locator('img').get_attribute('src') == button.locator('img').get_attribute('src')
    assert viewer.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    zoom = viewer.locator('input')
    zoom.press('Space')
    assert viewer.locator('.shop-pan').evaluate('e=>e.scrollWidth >= e.clientWidth*1.98')
    zoom.press('Space')
    page.keyboard.press('Escape')
    assert viewer.count() == 0 and page.url == start
    assert button.evaluate('e=>e===document.activeElement')
    button.click()
    viewer.get_by_role('button', name='Fermer la photo').click()
    assert viewer.count() == 0 and page.url == start


def review(browser, name):
    page = browser.new_page()
    page.set_default_timeout(4000)
    page.route('https://**/*', lambda r: r.abort())
    page.goto((ROOT / f'{name}.html').as_uri())
    page.evaluate('document.fonts.ready')
    assert page.evaluate('Array.from(document.images).every(img=>img.naturalWidth>0)')
    assert page.evaluate('new Set(Array.from(document.querySelectorAll("[id]"),e=>e.id)).size===document.querySelectorAll("[id]").length')
    gallery = name == 'boutique'
    assert page.locator('.shop-photo').count() == (4 if gallery else 1)
    for width in (320, 390, 559, 560, 740, 741, 768, 800, 801, 999, 1000, 1023, 1024, 1280, 1440):
        page.set_viewport_size(dict(width=width, height=900))
        page.evaluate('window.scrollTo(0,0)')
        if width in (390, 1280):
            page.screenshot(path=ROOT / f'{name}-{width}.png', full_page=True)
        if gallery:
            x = page.locator('.shop-card').evaluate_all('els=>els.map(e=>e.getBoundingClientRect().x)')
            assert len(set(x)) == (1 if width<560 else 2 if width<1024 else 4), width
            intro = page.locator('.shop-topics li').evaluate_all('els=>els.map(e=>e.getBoundingClientRect().x)')
            assert len(intro)==4 and set(intro)==set(x), width
            if width < 560:
                page.locator('.shop-skip').press('Enter')
                assert page.url.endswith('#modeles') and page.locator('#modeles').evaluate('e=>e===document.activeElement')
            assert page.locator('[data-model="KK402"] a.shop-info').count() == 1
            assert page.locator('main [data-model] a').count() == 1
        else:
            assert page.locator('.shop-buy').get_attribute('href') == CONTACT
            assert 'unité à confirmer' in page.locator('.shop-table').inner_text()
        if width<1000:
            page.locator('.h2v-toggle summary').click()
        menu = page.locator('.h2v-children summary')
        menu.click()
        assert page.locator('.h2v-submenu a:visible').count() == 3
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
        menu.click()
        if width<1000:
            page.locator('.h2v-toggle summary').click()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
        if width in (320, 390, 1280):
            for button in page.locator('.shop-photo').all():
                test_zoom(page, button)
        if not gallery:
            for question in page.locator('.shop-questions summary').all():
                question.press('Enter')
            assert page.locator('.shop-questions details[open] p:visible').count() == 3
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
            for question in page.locator('.shop-questions summary').all():
                question.press('Enter')
    page.locator('.shop-info' if gallery else '.shop-back').click()
    assert page.url.endswith('/portable.html' if gallery else '/boutique.html')
    page.close()
    print(name, '15 widths, keyboard and zoom checks passed')


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--public']:
        check_export('boutique','https://www.h2-evo.com/generateur-portable-kk402-prt/')
        check_export('portable','https://www.h2-evo.com/boutique/')
    elif sys.argv[1:]:
        shop, portable = sys.argv[1:]
        assert shop != portable and shop.isdigit() and portable.isdigit()
        for key, other in [('boutique',portable), ('portable',shop)]:
            check_export(key,f'https://www.h2-evo.com/?page_id={other}&preview=true')
    with sync_playwright() as p:
        chrome = p.chromium.launch(channel='chrome')
        for name in ('boutique','portable'):
            review(chrome,name)
        chrome.close()
