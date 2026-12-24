"""Audit the public WordPress page and post permalinks for obsolete Contact links."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

BASE = 'https://www.h2-evo.com'
HOSTS = ('www.h2-evo.com', 'h2-evo.com')


def get(url):
    if not url.startswith(BASE + '/'):
        raise ValueError('Expected a canonical H2-Evo URL')
    with requests.Session() as guest:
        guest.trust_env = False
        response = guest.get(url, allow_redirects=False, timeout=25)
    if response.status_code != 200:
        raise ValueError(f'HTTP {response.status_code} for {urlsplit(url).path}')
    return response


def inventory(kind):
    url = f'{BASE}/wp-json/wp/v2/{kind}?per_page=100&_fields=id,link'
    first = get(url)
    items = first.json()
    for n in range(2, int(first.headers['X-WP-TotalPages']) + 1):
        items.extend(get(url + f'&page={n}').json())
    if len(items) != int(first.headers['X-WP-Total']) or len({row['id'] for row in items}) != len(items):
        raise ValueError(f'Incomplete {kind} inventory. Repeat the audit.')
    return items


def check(item):
    url = item['link']
    page = BeautifulSoup(get(url).content, 'html.parser')
    if not page.body or page.select_one('#wpadminbar'):
        raise ValueError('Expected anonymous HTML')
    if item['id'] == 6 and len(page.select('#contact form#forminator-module-2395')) != 1:
        raise ValueError('The redesigned Contact section or form is missing')
    count = 0
    for link in page.select('a[href]'):
        target = urljoin(url, link['href'])
        parts = urlsplit(target)
        if parts.hostname not in HOSTS or parts.scheme not in ('http', 'https'):
            continue
        legacy_page = '2238' in parse_qs(parts.query).get('page_id', [])
        # A skip link such as #content on the old page stays within that document.
        legacy_path = bool(urlsplit(link['href']).path) and parts.path.rstrip('/').lower() == '/contact'
        if (legacy_page or legacy_path
                or parts.fragment.lower() == 'contact'
                or link.get_text(' ', strip=True).lower() in ('contact', 'nous contacter', 'acheter maintenant')):
            if target != BASE + '/#contact':
                raise ValueError(f"Unexpected Contact destination on post {item['id']}")
            count += 1
    return count


if __name__ == '__main__':
    pages, posts = inventory('pages'), inventory('posts')
    if not {6, 2565, 2567}.issubset({row['id'] for row in pages}):
        raise ValueError('Homepage or shop pages missing from public inventory')
    with ThreadPoolExecutor(max_workers=3) as pool:
        total = sum(pool.map(check, pages + posts))
    print(f'{len(pages)} pages, {len(posts)} posts, {total} Contact links to {BASE}/#contact')
