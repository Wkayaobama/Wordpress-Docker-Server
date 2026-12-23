"""Exercise the production PHP card transform and native image dialog without contacting the site."""
import argparse
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent / 'h2evo-navigation'
PAGES = ('accueil','sante','naturopathie','wellness','sport','gaming','applications')
PHP = r"""
define('ABSPATH',__DIR__);
function add_action(...$args) {}
function add_filter(...$args) {}
require 'previews.php';
$input=stream_get_contents(STDIN);
$cards=\H2Evo\Navigation\machine_previews($input);
if (\H2Evo\Navigation\machine_previews($cards)!==$cards) { exit(1); }
echo $cards;
"""


def transform(php, file):
    return subprocess.run([php, '-n', '-r', PHP], cwd=SRC, input=file.read_bytes(),
                          check=True, stdout=subprocess.PIPE).stdout.decode('utf-8')


def exercise(page):
    cards = page.locator('.h2v-product button.h2v-enlarge')
    assert cards.count() == 4 and not page.locator('.h2v-product a').count()
    initial_url = page.url
    dialog = page.locator('dialog.h2v-preview')
    for i, card in enumerate(cards.all()):
        image = card.locator('img')
        code = card.locator('.h2v-code').inner_text()
        card.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
        y = page.evaluate('scrollY')
        if i == 0:
            card.press('Enter')
        elif i == 1:
            image.click()
        else:
            card.locator('.h2v-link').click()
        dialog.wait_for(state='visible',timeout=3000)
        assert dialog.locator('.h2v-dismiss').evaluate("""e=>{
            const s=getComputedStyle(e);
            return s.color==='rgb(255, 255, 255)' && s.backgroundColor==='rgb(0, 104, 130)';
        }""")
        assert dialog.locator('#h2v-machine-title').inner_text() == code
        assert dialog.locator('img').evaluate('e=>e.src') == image.evaluate('e=>e.src')
        page.wait_for_function('document.querySelector("dialog img").naturalWidth>0', timeout=3500)
        assert dialog.evaluate("""e=>{const b=e.getBoundingClientRect();
            return b.left>=0 && b.right<=innerWidth && b.top>=0 && b.bottom<=innerHeight}""")
        zoom=dialog.locator('.h2v-magnify')
        w=zoom.bounding_box()['width']
        zoom.click()
        assert zoom.evaluate("e => getComputedStyle(e).backgroundColor === 'rgb(255, 255, 255)'")
        assert zoom.bounding_box()['width'] > 1.85*w and zoom.get_attribute('aria-pressed')=='true'
        if i%2:
            zoom.click()
            dialog.locator('.h2v-dismiss').click()
        elif i==2:
            page.mouse.click(2,2)
        else:
            page.keyboard.press('Escape')
        dialog.wait_for(state='hidden',timeout=2000)
        page.wait_for_function('document.activeElement.matches(".h2v-enlarge")', timeout=2500)
        assert card.evaluate('e=>e===document.activeElement'),code
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))')
        assert page.url==initial_url and abs(page.evaluate('scrollY')-y) <= 1,(code,y,page.evaluate('scrollY'))


def main(php):
    out=ROOT/'.local'/'site'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        for key in PAGES:
            content=transform(php,out/f'{key}.html')
            if key=='applications':
                assert 'h2v-enlarge' not in content
                continue
            assert 'modele-hydrogen_energy' not in content
            assert transform(php,ROOT/'.local'/'production'/f'{key}.wp.html').count('class="h2v-enlarge"')==4
            local=out/f'zoom-{key}.html'
            local.write_text(content,encoding='utf-8')
            page=browser.new_page(offline=True,reduced_motion='reduce')
            page.goto(local.as_uri())
            page.add_style_tag(path=SRC/'previews.css')
            page.add_style_tag(content='button[type=button]:is(:hover,:focus){color:white;background:#c36}')
            page.add_script_tag(path=SRC/'previews.js')
            page.evaluate('document.fonts.ready')
            for width,height in [(390,844),(1440,900)]:
                page.set_viewport_size({'width':width,'height':height})
                exercise(page)
                print(key, width, 'four dialogs passed',flush=True)
            page.close()
        browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--php',default='php')
    main(parser.parse_args().php)
