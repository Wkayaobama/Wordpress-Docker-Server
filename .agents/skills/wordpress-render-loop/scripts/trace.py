"""Trace a published page of a trusted local Compose project. No editorial writes."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
NON_BUILDER = object()
ROUTE = '/wp-json/mcp/mcp-adapter-default-server'
READS = {'elementor-list-resources', 'elementor-read-resource', 'elementor-get-page-structure',
         'elementor-get-widget-schemas'}


class Stop(Exception):
    """Safe, short diagnostic, avoiding untrusted page text or credentials."""


def require(ok, message):
    if not ok:
        raise Stop(message)


def command(cmd, env, stage, stdin=None, timeout=100):
    # Keep unredacted Docker and PHP output in this process only.
    result = subprocess.run(cmd, env=env, capture_output=True, input=stdin or b'', timeout=timeout)
    require(result.returncode == 0, stage + ' failed. Check the local Docker engine, images and project.')
    return result.stdout.decode().strip()


class Project:
    def __init__(self, project, compose_file, env=None):
        require(re.fullmatch('[a-z0-9][a-z0-9_-]{0,60}', project), 'Invalid project name.')
        self.env = os.environ.copy() if env is None else env
        host = self.env.get('DOCKER_HOST') or command(
            ['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'],self.env,'Docker context')
        require(host.startswith(('npipe://','unix://')), 'Use a local Docker context.')
        self.cmd = ['docker','compose','--project-name',project,'--file',str(compose_file.resolve(strict=True)),
                    '--profile','tools']

    def compose(self, *args, stage='Compose', stdin=None, timeout=100):
        return command(self.cmd + list(args), self.env, stage, stdin, timeout)

    def bind(self, port=None):
        address = self.compose('port','wp','80',stage='Resolve wp:80')
        require(re.fullmatch(r'127\.0\.0\.1:[1-9][0-9]{0,4}',address), 'Expected one IPv4 loopback binding.')
        require(port is None or address == f'127.0.0.1:{port}', 'Project port mismatch.')
        self.origin = 'http://' + address

    def wp(self, *args, stdin=None, stage='WP-CLI'):
        return self.compose('run','--rm','--no-deps','-T','wpcli','wp','--url='+self.origin,*args,
                            stdin=stdin, stage=stage, timeout=180)

    def observe(self, pid):
        require(type(pid) is int and pid>0, 'Specify a positive page ID.')
        result = json.loads(self.wp('eval-file','-',str(pid), stdin=(HERE/'observe.php').read_bytes(),
                                    stage='Read page state through WP-CLI'))
        require(result['home']==self.origin and result['id']==pid, 'Wrong WordPress home or page ID.')
        return result


class Adapter:
    def __init__(self, origin, config):
        require(re.fullmatch(r'http://127\.0\.0\.1:\d+',origin) and config['url']==origin+ROUTE,
                'Wrong MCP endpoint. No credentials sent.')
        require(re.fullmatch(r'Basic [a-zA-Z0-9+/]+={0,2}',config['authorization']), 'Invalid local header.')
        self.url = config['url']
        self.headers = {'Accept':'application/json, text/event-stream','Authorization':config['authorization']}
        self.n = 0
        self.http = requests.Session()
        self.http.trust_env = False
        init = self.rpc('initialize', {'protocolVersion':'2025-11-25','capabilities':{},
                                       'clientInfo':{'name':'wordpress-render-loop','version':'1'}})
        self.protocol = init['protocolVersion']
        require(self.protocol in ('2025-03-26','2025-06-18','2025-11-25'), 'Unsupported MCP version.')
        self.headers['MCP-Protocol-Version'] = self.protocol
        self.rpc('notifications/initialized', {})
        self.tools = {}
        params = {}
        for _ in range(10):
            reply = self.rpc('tools/list',params)
            self.tools.update({t['name']:t['inputSchema'] for t in reply['tools']})
            if not reply.get('nextCursor'):
                break
            params = {'cursor':reply['nextCursor']}
        else:
            raise Stop('Tool pagination limit exceeded.')

    def rpc(self, method, params):
        self.n += 1
        data = dict(jsonrpc='2.0',method=method,params=params)
        if method != 'notifications/initialized':
            data['id'] = self.n
        self.http.cookies.clear()
        with self.http.post(self.url,headers=self.headers,json=data,stream=True,
                            timeout=(5,30),allow_redirects=False) as r:
            require(r.status_code in (200,202), f'{method} returned HTTP {r.status_code}.')
            if method=='initialize' and 'Mcp-Session-Id' in r.headers:
                self.headers['Mcp-Session-Id'] = r.headers['Mcp-Session-Id']
            if 'id' not in data:
                return
            media = r.headers.get('Content-Type','').split(';')[0]
            if media == 'application/json':
                obj = r.json()
            elif media == 'text/event-stream':
                lines = []
                size = 0
                for line in r.iter_lines(chunk_size=1):
                    size += len(line)+1
                    require(size < 4194304,'Unexpected SSE size.')
                    if line.startswith(b'data:'):
                        lines.append(line[5:].lstrip())
                    if not line and lines:
                        obj = json.loads(b'\n'.join(lines))
                        lines = []
                        if obj.get('id') == self.n:
                            break
                else:
                    raise Stop('Missing matching MCP event.')
            else:
                raise Stop('Expected MCP JSON or SSE.')
            require(obj.get('jsonrpc')=='2.0' and obj.get('id')==self.n and 'result' in obj,
                    method+' returned an unmatched response or RPC error.')
            return obj['result']

    def read(self, name, **kw):
        require(name in READS and name in self.tools, 'Required Elementor read tool unavailable.')
        schema = self.tools[name]
        require(set(schema.get('required',[]))<=kw.keys()<=schema.get('properties',{}).keys(),
                'Read schema differs from example.')
        res = self.rpc('tools/call',dict(name=name,arguments=kw))
        if res.get('isError'):
            message = res.get('content',[{}])[0].get('text','')
            if name=='elementor-get-page-structure' and message.strip()=='This post is not built with Elementor.':
                return NON_BUILDER
            raise Stop(name+' returned a tool error. Check page, schema and permissions.')
        obj = res['structuredContent'] if 'structuredContent' in res else json.loads(res['content'][0]['text'])
        if name=='elementor-get-page-structure':
            require(isinstance(obj,dict) and isinstance(obj.get('elements'),list)
                    and obj.get('post_id',kw['post_id'])==kw['post_id'], 'Invalid structure or mismatched page.')
            require(all(isinstance(e,dict) and isinstance(e.get('id'),str) and e['id'] for e in obj['elements']),
                    'Missing or malformed root element ID.')
            if 'element_id' in kw:
                require([e['id'] for e in obj['elements']]==[kw['element_id']], 'Wrong Elementor subtree.')
        return obj

    def guidelines(self):
        items = self.read('elementor-list-resources')['resources']
        uris = {r['uri'] for r in items}
        guides = {}
        for uri in ['elementor://style/best-practices','elementor://wordpress/best-practices']:
            if uri in uris:
                payload = self.read('elementor-read-resource',uri=uri)
                require(payload['uri']==uri and payload['content'], 'Empty or mismatched resource.')
                guides[uri] = len(payload['content'])
        return {'available':len(uris),'readCharacters':guides}


def workshop_evidence(raw, page, width, saved_titles):
    root = page.locator('#ws-overview')
    require(len(raw.select('#ws-overview'))==root.count()==1 and root.locator('svg.ws-art').count()==2,
            'Workshop markup differs after WordPress rendering.')
    selector = '#ws-overview .ws-card h3'
    raw_titles = [' '.join(h.get_text().split()) for h in raw.select(selector)]
    dom_titles = [' '.join(s.split()) for s in page.locator(selector+':visible').all_inner_texts()]
    require(len(saved_titles)==4 and saved_titles==raw_titles==dom_titles,
            'Card titles differ between the stored block, response and visible DOM.')
    link = root.locator('a').first
    link.press('Enter')
    page.keyboard.press('Tab')
    summary = root.locator('summary').first
    require(summary.evaluate('e=>e===document.activeElement'), 'Focus did not reach first disclosure.')
    page.keyboard.press('Space')
    require(root.locator('details[open] p:visible').count()==1,'Disclosure did not open.')
    cards = root.locator('.ws-card').evaluate_all(
        'els=>els.map(e=>Math.round(e.getBoundingClientRect().left))')
    require(len(cards)==4 and len(set(cards))==(1 if width==390 else 4),'Workshop columns differ.')
    return {'columns':len(set(cards)), 'firstDisclosureOpened':True, 'titlesMatched':True}


def browser_evidence(record, expected=None, workshop=False, chrome_only=False):
    """Fresh anonymous Chromium contexts. Restrict network requests to same-origin GETs."""
    origin, url = record['home'], record['url']
    parsed = urlsplit(url)
    require(record['public'] and record['status']=='publish', 'Draft or protected page. Skip public browser checks.')
    require(url.startswith(origin+'/') and not parsed.fragment and not parsed.query and '\\' not in url,
            'Use a canonical same-origin pretty permalink.')
    rows = []
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
            channel = 'chrome'
        except Exception:
            if chrome_only:
                raise Stop('Google Chrome could not launch. No Chrome handover prepared.')
            browser = pw.chromium.launch(args=['--no-proxy-server'])
            channel = 'chromium'
        for width in (390,1280):
            context = browser.new_context(viewport={'width':width,'height':900},service_workers='block',
                                          reduced_motion='reduce',accept_downloads=False)
            blocked = []
            def restrict(route):
                req = route.request
                if req.method=='GET' and req.url.startswith(origin+'/') and (
                        req.resource_type!='document' or req.url==url):
                    # Requests made through the browser can follow redirects past route interception.
                    reply = route.fetch(max_redirects=0,timeout=15000)
                    if not 300 <= reply.status < 400:
                        route.fulfill(response=reply)
                        return
                blocked.append(req.resource_type)
                route.abort()
            context.route('**/*', restrict)
            page = context.new_page()
            response = page.goto(url,wait_until='load',timeout=30000)
            require(response and response.status==200 and page.url==url,'Unexpected public response.')
            raw = BeautifulSoup(response.body(),'html.parser')
            marker = 'page-id-'+str(record['id'])
            require(raw.body and marker in raw.body.get('class',[]) and not raw.select_one('#wpadminbar'),
                    'Initial HTML has unexpected page identity or session.')
            page.evaluate('document.fonts.ready')
            result = page.evaluate("""() => {
                const headings=[...document.querySelectorAll('h1')].filter(h=>h.getClientRects().length);
                return {width:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth,
                    h1:headings.length, first:headings[0]?.innerText.trim(),
                    h1Height:headings[0]?.getBoundingClientRect().height, classes:[...document.body.classList]};
            }""")
            first = result.pop('first',None)
            require(marker in result.pop('classes') and result['width']==width and page.url==url,
                    'Browser page or viewport changed.')
            root = f'[data-elementor-id="{record["id"]}"]'
            result.update(channel=channel,version=browser.version,
                          rawH1=len(raw.select('h1')),rawBuilder=bool(raw.select_one(root)),
                          domBuilder=bool(page.locator(root).count()),blocked=len(blocked))
            if expected:
                require(result['rawH1']==result['h1']==1 and raw.h1.get_text(strip=True)==first==expected,
                        'The synthetic marker did not survive into both HTML and the DOM.')
            require(result['rawBuilder']==result['domBuilder']==record['builderMode'],
                    'Builder mode, raw Elementor root and DOM root disagree. Review rendering.')
            require(result['overflow']<=1, 'Horizontal overflow in browser.')
            if workshop:
                result['workshop'] = workshop_evidence(raw,page,width,workshop)
            context.unroute_all(behavior='wait')
            result['blocked'] = len(blocked)
            rows.append(result)
            context.close()
        browser.close()
    return rows


def trace(project, adapter, pid, expected=None, workshop=False, baseline=None, chrome_only=False):
    before = project.observe(pid) if baseline is None else baseline
    structure = adapter.read('elementor-get-page-structure',post_id=pid)
    require(before['builderMode']==(structure is not NON_BUILDER),'WP-CLI and Elementor disagree on the document.')
    if structure is not NON_BUILDER:
        require(before['roots']==len(structure['elements']), 'MCP root count differs from stored tree.')
    print('MCP and WP-CLI agree on editor mode. Checking guest responses.',file=sys.stderr,flush=True)
    titles = None
    if workshop:
        block = project.wp('post','get',str(pid),'--field=post_content',stage='Read saved Workshop cards')
        titles = [' '.join(h.get_text().split()) for h in BeautifulSoup(block,'html.parser').select('#ws-overview .ws-card h3')]
        require(len(titles)==4,'Expected four saved Workshop card titles.')
    pages = browser_evidence(before, expected, titles, chrome_only)
    require(project.observe(pid)==before,'Page changed during comparison. Discard this run.')
    return {'wp':{k:v for k,v in before.items() if k not in ('url','home')},
            'mcp':{'protocol':adapter.protocol,'tools':len(adapter.tools),
                   'structure':'read' if structure is not NON_BUILDER else 'non-Elementor page'},
            'browser':pages,'observedFieldsStable':True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',required=True)
    parser.add_argument('--port',type=int,required=True)
    parser.add_argument('--page-id',type=int,required=True)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--compose',type=Path,default=Path('compose.yaml'))
    parser.add_argument('--chrome-handoff',action='store_true',
                        help='Require Google Chrome and return the verified local URL for manual review.')
    args = parser.parse_args()
    project = Project(args.project,args.compose)
    project.bind(args.port)
    record = project.observe(args.page_id)
    require(record['public'],'Provide a published, unprotected page.')
    print('WP-CLI confirmed local page',record['id'],'builder mode',record['builderMode'],file=sys.stderr,flush=True)
    client = Adapter(project.origin,json.loads(args.config.read_text(encoding='utf-8-sig')))
    try:
        resources = client.guidelines()
        print('MCP initialized, tools listed and available guidance checked.',file=sys.stderr,flush=True)
        result = trace(project,client,args.page_id,baseline=record,chrome_only=args.chrome_handoff)
        if args.chrome_handoff:
            require(re.fullmatch(r'/[a-zA-Z0-9._~%/-]*',urlsplit(record['url']).path),
                    'Review the permalink manually. No handover prepared.')
            result['reviewUrl'] = record['url']
        print(json.dumps({'resources':resources,**result},indent=2))
    finally:
        client.http.close()


def run(task):
    try:
        task()
    except Stop as exc:
        sys.exit(str(exc))
    except (Exception, KeyboardInterrupt) as exc:
        sys.exit('Stopped at '+type(exc).__name__+'. Inspect local configuration and the last completed step.')


if __name__=='__main__':
    run(main)
