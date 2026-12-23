"""Offline section acceptance tests. No login, external requests or form submissions."""
from html.parser import HTMLParser
from pathlib import Path
import json

from playwright.sync_api import sync_playwright

out = Path(__file__).resolve().parent.parent / '.local'
origin = 'https://www.h2-evo.com'
catalogue = (out / 'catalogue.wp.html').read_text(encoding='utf-8')
brand = catalogue.split('<a class="h2v-brand"', 1)[1].split('</a>', 1)[0]
footer = catalogue.split('<div class="h2v-bottom">', 1)[1]
base_styles = catalogue.split('</style>', 1)[0].rstrip()


class Markup(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.ids = []
        self.links = []
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        assert tag != 'script', 'Draft contains a script'
        assert not any(key.startswith('on') for key, _ in attrs), 'Draft contains an inline event'
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a':
            self.links.append(attrs.get('href'))


for name in ('presentation', 'services'):
    draft = json.loads((out / f'{name}.wp.json').read_text(encoding='utf-8'))
    content = (out / f'{name}.wp.html').read_text(encoding='utf-8')
    assert draft['status'] == 'draft' and draft['template'] == 'elementor_canvas', name
    assert draft['content'] == content, name
    assert content.startswith(base_styles.replace('#h2v-catalogue', '#h2v-' + name)), name
    assert content.split('<a class="h2v-brand"', 1)[1].split('</a>', 1)[0] == brand, name
    assert content.split('<div class="h2v-bottom">', 1)[1] == footer, name
    assert '[forminator_form' not in content and '<form ' not in content, name
    assert content.count('<!-- wp:html -->') == content.count('<!-- /wp:html -->') == 1, name
    markup = Markup(content)
    assert all(markup.ids) and len(markup.ids) == len(set(markup.ids)), name
    if name == 'services':
        assert all(origin + path in markup.links for path in ('/beauty/', '/sport-3/')), name

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', headless=True)
    for name in ('presentation', 'services'):
        for width in (320, 390, 768, 1024, 1440):
            page = browser.new_page(viewport={'width': width, 'height': 900}, offline=True,
                                    reduced_motion='reduce')
            page.goto((out / f'{name}.html').as_uri())
            page.evaluate('document.fonts.ready')
            for selector in ('h1', '.h2v-bar', '.h2v-bottom', '.h2v-bar .h2v-brand', '.h2v-bar .h2v-jump'):
                assert page.locator(selector).count() == 1, (name, width, selector)
            features = page.locator('.h2v-feature')
            assert features.count() == (1 if name == 'presentation' else 2), name
            for feature in features.all():
                assert feature.locator('.h2v-words').count() == 1, name
                assert feature.locator('.h2v-words a[href]').count() >= 1, name
                assert feature.locator('.h2v-visual').count() == 1, name
                assert feature.locator('.h2v-visual :is(img,video)').count() >= 1, name
            if name == 'presentation':
                assert page.locator('.h2v-facts').count() == 1, name
                assert page.locator('.h2v-facts .h2v-stat').count() == 2, name
                assert page.locator('.h2v-feature .h2v-facts').count() == 0, name
                assert page.locator('.h2v-visual img').count() >= 1, name
            else:
                assert page.locator('.h2v-slides img').count() == 3, name
                assert page.locator('video').count() == page.locator('video[controls][loop]').count() == 1, name
                for index, path in enumerate(('/beauty/', '/sport-3/')):
                    assert features.nth(index).locator(f'.h2v-words a[href="{origin}{path}"]').count() >= 1, path
            result = page.evaluate("""() => {
                const all = s => Array.from(document.querySelectorAll(s));
                const box = e => {
                    const b = e.getBoundingClientRect();
                    return {left:b.left, right:b.right, top:b.top, bottom:b.bottom, width:b.width, height:b.height};
                };
                return {
                    width:document.documentElement.scrollWidth,
                    ids:all('[id]').map(e => e.id),
                    header:all('.h2v-bar .h2v-brand,.h2v-bar .h2v-jump').map(e =>
                        ({tag:e.tagName, href:e.getAttribute('href'), height:box(e).height})),
                    unloaded:all('.h2v-visual img').filter(e => !e.complete || e.naturalWidth === 0).length,
                    overflow:all('h1,h2,h3,.h2v-words,.h2v-words p,.h2v-words a,.h2v-facts,.h2v-stat,.h2v-row,.h2v-brand,.h2v-jump')
                        .filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.className || e.tagName),
                    features:all('.h2v-feature').map(e =>
                        ({words:box(e.querySelector('.h2v-words')), visual:box(e.querySelector('.h2v-visual'))}))
                };
            }""")
            assert result['width'] == width and not result['overflow'], (name, width, result['overflow'])
            assert all(result['ids']) and len(result['ids']) == len(set(result['ids'])), name
            assert len(result['header']) == 2 and all(
                h['tag'] == 'A' and h['href'] and h['href'] != '#' and h['height'] >= 44
                for h in result['header']), (name, width, result['header'])
            assert result['unloaded'] == 0, (name, width, 'Image failed to load offline')
            for index, feature in enumerate(result['features']):
                words, visual = feature['words'], feature['visual']
                assert all(b['width'] > 0 and b['height'] > 0 for b in (words, visual)), (name, width)
                if width <= 740:
                    assert words['bottom'] <= visual['top'] + 1, (name, width, index, 'Text must precede media')
                else:
                    left, right = (visual, words) if name == 'services' and index == 0 else (words, visual)
                    assert left['right'] <= right['left'] + 1, (name, width, index, 'Expected two columns')
            print(name, width, 'passed', flush=True)
            if width in (390, 768, 1440):
                page.screenshot(path=out / f'{name}-{width}.png', full_page=True, animations='disabled')
            if name == 'services' and width == 390:
                video = page.locator('video')
                assert video.evaluate('(v) => v.controls && v.loop && !v.autoplay && v.videoWidth === 720')
                pause = page.get_by_role('checkbox', name='Pause du diaporama')
                assert not pause.is_visible()
                page.emulate_media(reduced_motion='no-preference')
                pause.check()
                slides = page.locator('.h2v-slides img')
                states = '(images) => images.map(i => getComputedStyle(i).animationPlayState)'
                assert slides.evaluate_all(states) == ['paused'] * 3
                pause.press('Space')
                assert slides.evaluate_all(states) == ['running'] * 3
            page.close()
    browser.close()
