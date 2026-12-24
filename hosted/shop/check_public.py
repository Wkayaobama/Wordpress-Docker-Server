"""Check H2-Evo's public shop journey with anonymous GETs. No CMS session or form submission."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

BASE = 'https://www.h2-evo.com'
SHOP = '/boutique/'
PORTABLE = '/generateur-portable-kk402-prt/'
CONTACT = '/#contact'
LEGACY_CONTACT = '/contact/'
PAGES = {
    SHOP: 2567, PORTABLE: 2565, LEGACY_CONTACT: 2238, '/': 6,
    '/wellness-2/': 777, '/applications/': 2528, '/naturopathie/': 2352,
    '/wellness/': 928, '/sport-3/': 872, '/gaming/': 2332,
}
MODELS = ['KK401', 'KK402', 'KK403', 'KK404']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(root, selector):
    items = root.select(selector)
    require(len(items) == 1, f'expected one {selector}, found {len(items)}')
    return items[0]


def check_navigation(page, path):
    nav = one(page, '#h2v-navigation')
    top = nav.select('.h2v-entry > a[href]')
    require(len(top) >= 2, 'missing primary links')
    for link, label, target in [(top[-2], 'Boutique', SHOP),
                                (top[-1], 'Contact', CONTACT)]:
        matches = [a for a in nav.select('a[href]')
                   if a.get_text(strip=True) == label or urljoin(BASE + path, a['href']) == BASE + target]
        require(len(matches) == 1 and matches[0] is link and link.get_text(strip=True) == label
                and urljoin(BASE + path, link['href']) == BASE + target,
                f'expected one {label} in the final Boutique / Contact pair')


def check_photos(page, gallery):
    cards = page.select('.shop-card' if gallery else '.shop-image')
    expected = MODELS if gallery else ['KK402']
    require(sorted(c.get('data-model', '') for c in cards) == expected, 'unexpected models')
    require(len(page.select('button.shop-photo')) == len(expected), 'wrong number of photo buttons')
    for card in cards:
        code = card['data-model'].lower()
        ident = 'photo-' + code
        button = one(card, f'button.shop-photo[popovertarget="{ident}"]')
        one(button, '.shop-lens')
        dialog = one(card, f'#{ident}[popover][role="dialog"]')
        one(dialog, f'button[popovertarget="{ident}"][popovertargetaction="hide"]')
        one(dialog, f'input[type="checkbox"]#zoom-{code}')
        full = one(dialog, f'.shop-pan label[for="zoom-{code}"] img[src]')
        require(full['src'] and full['src'] == one(button, 'img[src]')['src'], f'{code} zoom photo mismatch')


def check_markup(page, path):
    require(page.body and f'page-id-{PAGES[path]}' in page.body.get('class', []), 'wrong page ID')
    require(not page.select('#wpadminbar'), 'signed-in HTML')
    for link in page.select('a[href]'):
        require(urljoin(BASE + path,link['href']).rstrip('/') != (BASE + LEGACY_CONTACT).rstrip('/'),
                'legacy Contact destination')
    if path == LEGACY_CONTACT:
        one(page, 'form#forminator-module-2395')
        return
    check_navigation(page, path)
    if path == SHOP:
        require('électrodes sans titane' in one(page,'.shop-topics').get_text(), 'electrode description missing')
        one(page, '.shop-topics a[href*="10.3389/fnut.2024.1328705"]')
        lead = one(page, '.shop-context .shop-line strong')
        require('don de la science' in lead.get_text(), 'introductory line missing')
        require(len(page.select('.shop-topics li')) == 4 and lead.find_next('ul',class_='h2v-grid'),
                'expected four topics above the models')
    product_links = []
    for link in page.select('a[href]'):
        url = urljoin(BASE + path, link['href'])
        parts = urlsplit(url)
        query = parse_qs(parts.query, keep_blank_values=True)
        require(not {'preview', 'preview_id', 'preview_nonce', 'page_id'}.intersection(query),
                'draft or noncanonical page link')
        require('/modele-hydrogen' not in parts.path, 'legacy product link')
        if parts.path.rstrip('/') == PORTABLE.rstrip('/'):
            require(url == BASE + PORTABLE, 'noncanonical product URL')
            product_links.append(link)
    require(len(product_links) == int(path == SHOP), 'only Boutique should link once to the product')
    if path in (SHOP, PORTABLE):
        require(not page.select('#h2v-shop a[href*="/contact/"]'), 'outdated Contact URL')
        main = one(page, '#h2v-shop main')
        one(main, 'h1')
        check_photos(main, path == SHOP)
        if path == SHOP:
            detail = one(main, '.shop-card a[href]')
            require(detail is product_links[0] and detail is one(main, '[data-model="KK402"] a.shop-info'),
                    'expected the product link on the KK402 card')
            require(urljoin(BASE + path, one(main, '.shop-help a[href]')['href']) == BASE + CONTACT,
                    'wrong shop contact link')
        else:
            require('Sans titane' in one(main,'.shop-table').get_text(), 'electrode specification missing')
            for selector, dest in [('a.shop-back[href]', SHOP), ('a.shop-buy[href]', CONTACT)]:
                require(urljoin(BASE + path, one(main, selector)['href']) == BASE + dest,
                        f'wrong destination for {selector}')
    elif path == '/':
        cards = page.select('.h2v-product')
        require(sorted(c.get('data-model', '') for c in cards) == MODELS, 'homepage gallery changed')
        for card in cards:
            require(not card.select('a'), 'homepage photo leads off the page')
            one(card, 'button.h2v-enlarge[aria-haspopup="dialog"] .h2v-photo img[src]')
        one(page, 'script[src*="h2evo-navigation/previews.js"]')
        one(page, 'link[href*="h2evo-navigation/previews.css"]')
        one(page, '#contact form#forminator-module-2395')


def check_page(path):
    try:
        with requests.Session() as guest:
            guest.trust_env = False  # Do not use local netrc credentials.
            response = guest.get(BASE + path, allow_redirects=False, timeout=25)
            require(response.status_code == 200, f'HTTP {response.status_code}')
            check_markup(BeautifulSoup(response.content, 'html.parser'), path)
    except (ValueError, requests.RequestException) as exc:
        print('FAIL', path, exc, flush=True)
        return False
    print('OK', PAGES[path], path, flush=True)
    return True


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(check_page, PAGES))
    if not all(results):
        raise SystemExit(f'{results.count(False)} public checks failed')
    print('Nine Boutique menus, shop to KK402 to Contact, return link and photo markup verified.')
