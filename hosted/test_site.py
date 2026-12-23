"""Check ten review pages offline without visiting their destinations."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / '.local' / 'site'
PREVIOUS = {'catalogue': {'.h2v-product':4,'.h2v-form':1}, 'presentation':{'.h2v-stat':2}, 'services':{'.h2v-feature':2}}
PAGES = ('accueil', 'esthetique', 'sante', 'sport', 'wellness', 'naturopathie', 'gaming', *PREVIOUS)
ORIGIN = 'https://www.h2-evo.com'
PATHS = ('/', '/beauty/', '/wellness-2/', '/sport-3/', '/wellness/', '/naturopathie/', '/gaming/', '/contact/')
HOME = {'.h2v-hero': 1, '.h2v-hero img': 3, '.h2v-feature': 3,
        '.h2v-product': 4, '.h2v-form': 1, '.h2v-stat': 2}
SERVICE = {'.h2v-topic': 3, '.h2v-cover img': 1}


def check_draft(key):
    draft = json.loads((OUT / f'{key}.wp.json').read_text(encoding='utf-8'))
    assert draft['status'] == 'draft' and draft['template'] == 'elementor_canvas', key
    if key == 'accueil':
        content = draft['content']
        assert content.count('[forminator_form') == content.count('[forminator_form id="2395"]') == 1, key


def check_navigation(page, key, width):
    menu = page.locator('.h2v-site-head summary')
    links = page.locator('nav.h2v-nav a')
    collapsible = menu.is_visible()
    assert width > 390 or collapsible, (key, width, 'mobile menu toggle missing')
    if collapsible:
        assert not links.first.is_visible(), (key, width, 'menu starts open')
        menu.click()
    actual = links.evaluate_all("""links => links.map(a => {
        const r = a.getBoundingClientRect();
        return {href:a.getAttribute('href'), label:a.innerText.trim(),
                fits:r.left >= -1 && r.right <= innerWidth + 1 && r.width > 0 && r.height > 0
                     && getComputedStyle(a).visibility === 'visible'};
    })""")
    assert len(actual) == len(PATHS), (key, width, 'nav link count', len(actual))
    for link in actual:
        assert link['fits'] and link['label'], (key, width, 'clipped or hidden link', link)
    hrefs = {link['href'] for link in actual}
    if key == 'accueil' and '#contact' in hrefs:
        assert page.locator('#contact').count() == 1, 'missing homepage contact target'
        hrefs.remove('#contact')
        hrefs.add(ORIGIN + '/contact/')
    expected = {ORIGIN + path for path in PATHS}
    assert hrefs == expected, (key, width, 'unexpected navigation', hrefs ^ expected)
    assert page.evaluate('document.documentElement.scrollWidth') <= width, (key, width, 'open menu overflow')
    if collapsible:
        menu.click()
        assert not links.first.is_visible(), (key, width, 'menu did not close')


def check_page(page, key, width):
    page.goto((OUT / f'{key}.html').as_uri(), wait_until='domcontentloaded')
    page.evaluate('document.fonts.ready')
    page.wait_for_function('[...document.images].every(i => i.complete && i.naturalWidth > 0)')
    counts = HOME if key == 'accueil' else PREVIOUS.get(key,SERVICE)
    for selector, expected in {'h1': 1, '.h2v-site-head': 1, 'nav.h2v-nav': 1, **counts}.items():
        actual = page.locator(selector).count()
        assert actual == expected, (key, width, selector, 'expected', expected, 'got', actual)
    ids = page.locator('[id]').evaluate_all('nodes => nodes.map(e => e.id)')
    assert all(ids) and len(ids) == len(set(ids)), (key, width, 'empty or duplicate IDs', ids)
    overflow = page.locator('html, .h2v-site-head, h1, h2, h3, .h2v-topic, .h2v-stat').evaluate_all(
        """nodes => nodes.filter(e => e.scrollWidth > e.clientWidth + 1)
                         .map(e => [e.className || e.tagName, e.scrollWidth, e.clientWidth])""")
    assert not overflow, (key, width, 'horizontal overflow', overflow)
    if key == 'accueil':
        height = page.locator('.h2v-hero').evaluate('e => e.getBoundingClientRect().height')
        assert 0 < height <= 500, (key, width, 'hero height', height)
    check_navigation(page, key, width)
    if width in (390, 1440):
        page.screenshot(path=OUT / f'{key}-{width}.png', full_page=True, animations='disabled')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True)
        for key in PAGES:
            check_draft(key)
            for width in (320, 390, 768, 1024, 1440):
                page = browser.new_page(viewport={'width': width, 'height': 900},
                                        offline=True, reduced_motion='reduce')
                check_page(page, key, width)
                page.close()
                print(key, width, 'passed', flush=True)
        browser.close()
