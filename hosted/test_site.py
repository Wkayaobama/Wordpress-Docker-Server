"""Check eleven review pages offline without visiting their destinations."""
import json
import os
import re
from html import unescape
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / '.local' / 'site'
PREVIOUS = {'catalogue': {'.h2v-product':4,'.h2v-form':1}, 'presentation':{'.h2v-stat':2}, 'services':{'.h2v-feature':2}}
PAGES = ('accueil', 'applications', 'esthetique', 'sante', 'sport', 'wellness', 'naturopathie', 'gaming', *PREVIOUS)
ORIGIN = 'https://www.h2-evo.com'
NAV = [('Accueil', ORIGIN + '/'), ('Services', ORIGIN + '/beauty/'), ('Santé', ORIGIN + '/wellness-2/'),
       ('Applications', 'applications.html'), ('Naturopathie', ORIGIN + '/naturopathie/')]
APPLICATIONS = {'wellness': 2519, 'sport': 2517, 'gaming': 2523}
HUB = {'.h2v-app-card': 3, '.h2v-app-card img': 3, 'a.h2v-app-link': 3}
HOME = {'.h2v-hero': 1, '.h2v-hero img': 3, '.h2v-feature': 3,
        '.h2v-product': 4, '.h2v-form': 1, '.h2v-stat': 2}
SERVICE = {'.h2v-topic': 3, '.h2v-cover img': 1}


def preview(page_id):
    return f'{ORIGIN}/?page_id={page_id}&preview=true'


def check_draft(key):
    draft = json.loads((OUT / f'{key}.wp.json').read_text(encoding='utf-8'))
    assert draft['status'] == 'draft' and draft['template'] == 'elementor_canvas', key
    content = draft['content']
    header = content.split('</header>', 1)[0]
    hrefs = [unescape(url) for url in re.findall(r'<a\b[^>]* href="([^"]+)"', header)]
    assert hrefs.count(ORIGIN + '/beauty/') == hrefs.count(preview(2528)) == 1, (key, hrefs)
    if key == 'applications':
        assert draft['slug'] == 'applications', draft['slug']
        targets = [unescape(url) for url in re.findall(r'<a\b[^>]* href="([^"]+)"', content)
                   if '?page_id=' in url]
        assert targets == [preview(2528), *map(preview, APPLICATIONS.values())], (key, targets)
    if key == 'accueil':
        assert content.count('[forminator_form') == content.count('[forminator_form id="2395"]') == 1, key


def check_links(links, expected, key, width):
    actual = links.evaluate_all("""links => links.map(a => {
        const r = a.getBoundingClientRect();
        const text = a.cloneNode(true);
        text.querySelectorAll('[aria-hidden="true"],svg').forEach(e => e.remove());
        return {href:a.getAttribute('href'), label:text.textContent.trim(),
                fits:r.left >= -1 && r.right <= innerWidth + 1 && r.width > 0 && r.height > 0
                     && getComputedStyle(a).visibility === 'visible'};
    })""")
    targets = [(' '.join(a['label'].split()), a['href']) for a in actual]
    assert targets == expected, (key, width, 'unexpected navigation', targets)
    for link in actual:
        assert link['fits'], (key, width, 'clipped or hidden link', link)


def check_navigation(page, key, width):
    menu = page.locator('.h2v-site-head summary')
    links = page.locator('nav.h2v-nav > a')
    collapsible = menu.is_visible()
    assert width > 390 or collapsible, (key, width, 'mobile menu toggle missing')
    if collapsible:
        assert not links.first.is_visible(), (key, width, 'menu starts open')
        menu.press('Enter')
    contact = '#contact' if key == 'accueil' else ORIGIN + '/contact/'
    if contact == '#contact':
        assert page.locator('#contact').count() == 1, 'missing homepage contact target'
    check_links(links, NAV + [('Contact', contact)], key, width)
    assert page.evaluate('document.documentElement.scrollWidth') <= width, (key, width, 'open menu overflow')

    current = 'page' if key == 'applications' else 'location' if key in APPLICATIONS else None
    assert links.nth(3).get_attribute('aria-current') == current, (key, width, 'Applications current state')
    if current:
        assert page.locator('nav.h2v-nav a[aria-current]').count() == 1, (key, width, 'multiple current links')
    if collapsible:
        menu.press('Enter')
        assert not links.first.is_visible(), (key, width, 'menu did not close')


def check_page(page, key, width):
    page.goto((OUT / f'{key}.html').as_uri(), wait_until='domcontentloaded')
    page.evaluate('document.fonts.ready')
    page.wait_for_function('[...document.images].every(i => i.complete && i.naturalWidth > 0)')
    counts = {'accueil': HOME, 'applications': HUB, **PREVIOUS}.get(key, SERVICE)
    for selector, expected in {'h1': 1, '.h2v-site-head': 1, 'nav.h2v-nav': 1, **counts}.items():
        actual = page.locator(selector).count()
        assert actual == expected, (key, width, selector, 'expected', expected, 'got', actual)
    ids = page.locator('[id]').evaluate_all('nodes => nodes.map(e => e.id)')
    assert all(ids) and len(ids) == len(set(ids)), (key, width, 'empty or duplicate IDs', ids)
    overflow = page.locator('html, .h2v-site-head, h1, h2, h3, .h2v-topic, .h2v-stat, .h2v-story, .h2v-app-card').evaluate_all(
        """nodes => nodes.filter(e => e.scrollWidth > e.clientWidth + 1)
                         .map(e => [e.className || e.tagName, e.scrollWidth, e.clientWidth])""")
    assert not overflow, (key, width, 'horizontal overflow', overflow)
    if key == 'applications':
        for card in page.locator('.h2v-app-card').all():
            assert card.locator('a.h2v-app-link').count() == card.locator('img').count() == 1, (key, width)
        expected = [(name.capitalize(), name + '.html') for name in APPLICATIONS]
        check_links(page.locator('.h2v-app-card a.h2v-app-link'), expected, key, width)
    bio = page.locator('section#qui-suis-je')
    assert bio.count() == int(key == 'accueil'), (key, width, 'unexpected biography count')
    if key == 'accueil':
        height = page.locator('.h2v-hero').evaluate('e => e.getBoundingClientRect().height')
        assert 0 < height <= 500, (key, width, 'hero height', height)
        assert ' '.join(bio.locator('h2').inner_text().split()) == 'Qui suis-je ?', (key, width, 'bio heading')
        assert 'Roberto Esposito' in ' '.join(bio.inner_text().split()), (key, width, 'missing name')
        assert bio.locator('.h2v-story p').count() == 5, (key, width, 'expected five bio paragraphs')
    check_navigation(page, key, width)
    if width in (390, 1440) and os.environ.get('H2EVO_SCREENSHOTS') == '1':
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
