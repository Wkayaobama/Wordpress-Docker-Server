"""Read only. Compare signed-out responses to the approved H2-Evo release. Never submit forms."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = 'https://www.h2-evo.com'
ARTIFACTS = Path(__file__).resolve().parents[2] / '.local' / 'production'
PAGES = {
    'accueil': (6, '/'), 'applications': (2528, '/applications/'),
    'sante': (777, '/wellness-2/'), 'naturopathie': (2352, '/naturopathie/'),
    'wellness': (928, '/wellness/'), 'sport': (872, '/sport-3/'), 'gaming': (2332, '/gaming/')
}
CHILDREN = ['Wellness', 'Sport', 'Gaming']
LOGO = BASE + '/wp-content/uploads/2024/07/Picture3.png'


def get_html(path, expected_id):
    response = requests.get(BASE + path, allow_redirects=False, timeout=25)
    assert response.status_code == 200, (path, response.status_code)
    page = BeautifulSoup(response.content, 'html.parser')
    assert f'page-id-{expected_id}' in page.body.get('class', []), (path, 'wrong page')
    assert not page.select('#wpadminbar'), (path, 'signed-in response')
    assert not page.select('a[href*="preview=true"]'), (path, 'preview link')
    return page


def public_links(node, selector):
    return [(' '.join(a.stripped_strings), urljoin(BASE + '/', a['href'])) for a in node.select(selector)]


def check_page(key):
    record, path = PAGES[key]
    page = get_html(path, record)
    expected = BeautifulSoup((ARTIFACTS / (key + '.wp.html')).read_text(encoding='utf8'), 'html.parser')
    root = '#h2v-' + key
    assert len(page.select(root)) == len(page.select('nav.h2v-cms')) == len(page.select('h1')) == 1, key
    live, approved = page.select_one(root), expected.select_one(root)
    assert live.find_previous('style').get_text().strip() == approved.find_previous('style').get_text().strip(), (key, 'style')
    assert [e.get('class') for e in live.find_all(recursive=False)] == [
        e.get('class') for e in approved.find_all(recursive=False)], (key, 'section order')
    brand = live.select('.h2v-site-head a.h2v-brand')
    assert len(brand) == 1 and brand[0]['href'] == BASE + '/' and brand[0].get('aria-label') == 'H2-Evo, accueil'
    assert len(live.select('img.h2v-logo')) == len(brand[0].select('img')) == 1 and not brand[0].select('svg')
    assert brand[0].select_one('img.h2v-logo')['src'] == LOGO and brand[0].img['alt'] == ''
    assert [e.get('src') for e in live.select('img:not(.h2v-logo),video,source')] == [
        e.get('src') for e in approved.select('img,video,source')], (key, 'media')
    for selector in ('h1,h2,h3', 'p', '.h2v-questions summary'):
        def texts(section):
            return [' '.join(e.get_text(' ',strip=True).split()) for e in section.select(selector)
                    if not e.find_parent(class_='h2v-form')]
        assert texts(live) == texts(approved), (key, selector)
    header = public_links(approved, '.h2v-nav > a')
    header[-1] = ('Contact', BASE + '/#contact')
    header.insert(-1, ('Boutique', BASE + '/boutique/'))
    assert public_links(live, '.h2v-entry > a') == header, (key, 'header')
    assert not live.select('a[href*="/contact/"]'), (key, 'legacy contact')
    contact_links = [url for _, url in public_links(live, 'a.h2v-action') if url == BASE + '/#contact']
    assert len(contact_links) == (2 if key == 'accueil' else 1), (key,'contact buttons')
    expected_children = [(name, BASE + PAGES[name.lower()][1]) for name in CHILDREN]
    assert public_links(live, '.h2v-submenu a') == expected_children, (key, 'submenu')
    assert len(live.select('.h2v-nav [aria-current="page"]')) == 1, (key, 'current link')
    if key == 'applications':
        assert public_links(live, '.h2v-app-link') == expected_children
    if key == 'accueil':
        assert len(live.select('#contact form#forminator-module-2395')) == 1
        assert len(live.select('#qui-suis-je img')) == 1
    assert len(live.select('.h2v-product')) == (0 if key == 'applications' else 4)
    cards = live.select('.h2v-product')
    for card in cards:
        assert not card.select('a') and len(card.select('button.h2v-enlarge[aria-haspopup="dialog"]')) == 1
        assert card.select_one('.h2v-link').get_text(strip=True) == 'Agrandir la photo'
    assert not live.select('a[href*="modele-hydrogen_energy"]')
    if cards:
        assert page.select('script[src*="h2evo-navigation/previews.js"]')
        assert page.select('link[href*="h2evo-navigation/previews.css"]')
    assert len(live.select('a[href]')) == len(approved.select('a[href]')) + len(CHILDREN) + 1 - len(cards), (key,'unexpected link count')
    print('OK', record, path, flush=True)


if __name__ == '__main__':
    logo = requests.get(LOGO, allow_redirects=False, timeout=15)
    assert logo.status_code == 200 and logo.content[:8] == b'\x89PNG\r\n\x1a\n'
    assert logo.content[16:24] == b'\x00\x00\x00\x86\x00\x00\x00\xa7', 'Expected a 134 x 167 logo'
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(check_page, PAGES))
    assert len(get_html('/contact/',2238).select('form#forminator-module-2395')) == 1
    get_html('/beauty/',2104)
    print('Contact and beauty pages are still available.')
