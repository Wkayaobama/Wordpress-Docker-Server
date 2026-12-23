"""Local component acceptance tests. No login, external requests or form submissions."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json

base=Path(__file__).resolve().parent
out=base.parent / '.local'
models=json.loads((base/'catalogue/models.json').read_text(encoding='utf-8'))
draft=json.loads((out/'catalogue.wp.json').read_text(encoding='utf-8'))
assert draft['status']=='draft' and draft['template']=='elementor_canvas'
assert draft['content']==(out/'catalogue.wp.html').read_text(encoding='utf-8')
assert draft['content'].count('id="h2v-catalogue"')==1
assert draft['content'].count('<!-- wp:html -->')==draft['content'].count('<!-- /wp:html -->')==1
assert draft['content'].count('[forminator_form id="2395"]')==1
assert all(k not in draft['content'] for k in ['data:image','<form ','<script','<iframe','H2EVO_MCP','127.0.0.1','/wp-admin'])
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    for width in (320,390,768,1024,1440):
        page=browser.new_page(viewport={'width':width,'height':900},offline=True)
        page.goto((out/'H2Evo-Catalogue.html').as_uri())
        page.evaluate('document.fonts.ready')
        for theme in ('proposed','current'):
            page.locator('label:has(#'+theme+')').click()
            result=page.evaluate("""() => {
                const all=s=>Array.from(document.querySelectorAll(s));
                const box=s=>document.querySelector(s).getBoundingClientRect();
                return {width:document.documentElement.scrollWidth, cols:new Set(all('.h2v-product').map(n=>n.offsetLeft)).size,
                    images:all('.h2v-product img').filter(x=>x.complete&&x.naturalWidth>0&&getComputedStyle(x).objectFit=='contain').length,
                    links:all('.h2v-product a').map(n=>n.getAttribute('href')),
                    form:box('.h2v-form').width, field:box('.forminator-input').width,
                    overflow:all('.h2v-code,h1,h2,h3,.h2v-row,.h2v-link,.h2v-form,.h2v-brand,.h2v-jump').filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.className||e.id),
                    header:all('.h2v-bar a').map(e=>e.offsetHeight),
                    background:getComputedStyle(document.querySelector('.h2v-models')).backgroundColor
                }
            }""")
            print(width,theme,{k:v for k,v in result.items() if k!='links'},flush=True)
            assert result['width']==width and not result['overflow']
            assert len(result['header'])==2 and all(44<=h<=48 for h in result['header'])
            assert result['cols']==(4 if width>=1024 else 2 if width>=560 else 1)
            assert result['images']==4 and result['links']==['https://www.h2-evo.com'+m['link'] for m in models]
            assert page.locator('.h2v-product').count()==4
            assert width!=390 or result['form']==350
            assert result['background']==('rgb(242, 248, 250)' if theme=='proposed' else 'rgb(248, 246, 242)')
            assert page.locator('.h2v-form').count()==1 and page.locator('form').count()==0
            if width in (390,768,1440):
                page.locator('main').screenshot(path=out/f'catalogue-{theme}-{width}.png',animations='disabled')
        page.locator('.h2v-jump').click()
        assert page.url.endswith('#contact')
        page.close()
    browser.close()
