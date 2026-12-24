"""Test the production PHP header and CMS menu offline with a local copy of the supplied PNG."""
import argparse
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent / 'h2evo-navigation'
PAGES = {'accueil': 6, 'sante': 777, 'naturopathie': 2352, 'wellness': 928,
         'sport': 872, 'gaming': 2332, 'applications': 2528}
LOGO = 'https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png'
PHP = r"""
define('ABSPATH', __DIR__);
function add_action(...$args) {}
function add_filter(...$args) {}
function is_admin() { return false; }
function esc_url($url) { return htmlspecialchars($url); }
function esc_html($title) { return htmlspecialchars($title); }
function esc_attr($value) { return htmlspecialchars($value); }
require 'menu.php';
require 'previews.php';
[$id,$items,$html]=json_decode(stream_get_contents(STDIN),false,512,JSON_THROW_ON_ERROR);
$saved=end($items);
$items=\H2Evo\Navigation\contact_menu_items($items);
if ($saved->url!=='/contact/' || end($items)->url!==\H2Evo\Navigation\CONTACT_URL) { exit(2); }
$branded=\H2Evo\Navigation\brand_logo($html);
if ($branded===$html || \H2Evo\Navigation\brand_logo($branded)!==$branded) { exit(1); }
echo \H2Evo\Navigation\integrate_menu(\H2Evo\Navigation\machine_previews($branded),$items,$id);
"""


def transform(php, key, file):
    data = json.loads((ROOT/'hosted/site/menu.json').read_text(encoding='utf8'))
    items = [dict(ID=i, menu_item_parent=0, title=row[0], url=row[1])
             for i, row in enumerate(data.values(), 1)]
    parent = next(item['ID'] for item in items if item['url'] == '/applications/')
    for i, (title, url) in zip((1704,1702,2371), data['applications'][2].values(), strict=True):
        items.append(dict(ID=i, menu_item_parent=parent, title=title, url=url))
    contact = next(item for item in items if item['url'] == '/contact/')
    items.remove(contact)
    contact['ID'] = 2260
    items.extend([dict(ID=2573, menu_item_parent=0, title='Boutique', url='/boutique/'), contact])
    record = [PAGES[key], items, file.read_text(encoding='utf8')]
    return subprocess.run([php, '-n', '-r', PHP], cwd=SRC, input=json.dumps(record).encode(),
                          capture_output=True, check=True).stdout.decode('utf8')


def main(php, image):
    source = ROOT/'.local/site'
    png = image.read_bytes()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome')
        for key in PAGES:
            block = transform(php, key, ROOT/'.local/production'/f'{key}.wp.html')
            dest = '#contact' if key == 'accueil' else 'https://www.h2-evo.com/#contact'
            assert block.count('href="'+dest+'"') == (3 if key == 'accueil' else 2)
            assert 'href="https://www.h2-evo.com/contact/"' not in block
            assert block.count('class="h2v-logo"') == 1 and LOGO in block and 'h2v-cms' in block
            local = source/f'header-{key}.html'
            local.write_text(transform(php, key, source/f'{key}.html'), encoding='utf8')
            page = browser.new_page(offline=True, reduced_motion='reduce')
            page.route(LOGO, lambda route: route.fulfill(body=png, content_type='image/png'))
            page.goto(local.as_uri())
            page.add_style_tag(path=SRC/'menu.css')
            page.add_script_tag(path=SRC/'menu.js')
            page.evaluate('document.fonts.ready')
            assert page.locator('.h2v-cta > a').get_attribute('href') == dest
            assert page.locator('nav [aria-current="page"]').count() == 1
            brand = page.locator('.h2v-brand')
            assert brand.get_attribute('href') == 'https://www.h2-evo.com/'
            assert brand.get_attribute('aria-label') == 'H2-Evo, accueil'
            assert not brand.locator('svg').count()
            logo = brand.locator('img.h2v-logo')
            assert logo.evaluate('e=>[e.naturalWidth,e.naturalHeight]') == [134,167]
            for width in (320,390,768,999,1000,1024,1440):
                page.set_viewport_size({'width':width,'height':900})
                small = width < 1000
                target = page.locator('.h2v-toggle summary' if small else '#h2v-navigation')
                icon, link, nav = logo.bounding_box(), brand.bounding_box(), target.bounding_box()
                assert icon['width'] == (36 if small else 44) and abs(icon['height'] * 134/167 - icon['width']) < 1
                assert link['x'] + link['width'] <= nav['x'] and nav['x']+nav['width'] <= width
                assert page.locator('.h2v-site-head').bounding_box()['height'] == (72 if small else 84)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                if small:
                    target.click()
                page.locator('.h2v-children summary').click()
                assert page.locator('.h2v-submenu a:visible').count() == 3
                page.keyboard.press('Escape')
                assert page.locator('.h2v-submenu').is_hidden()
                if small:
                    target.click()
            page.close()
            print(key, 'header and menu passed at 7 widths', flush=True)
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--php', default='php')
    parser.add_argument('--logo', type=Path, default=ROOT/'.local/Picture3.png')
    args = parser.parse_args()
    main(args.php, args.logo)
