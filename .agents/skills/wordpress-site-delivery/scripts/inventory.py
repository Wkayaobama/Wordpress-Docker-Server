"""Summarise one supplied page. No crawling, session reuse, form values or raw HTML in output."""
import argparse
import ipaddress
import json
import re
import socket
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, HTTPRedirectHandler, ProxyHandler, build_opener

from bs4 import BeautifulSoup

MAX_BYTES = 5 * 1024 * 1024


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def origin(url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None or parsed.port not in (None,443):
        raise ValueError('Use a public HTTPS origin with no credentials.')
    return 'https://' + parsed.hostname.lower()


def download(url):
    parts = urlsplit(url)
    if parts.query or parts.fragment:
        raise ValueError('Supply a clean public URL without a query or fragment.')
    origin(url)
    addresses = socket.getaddrinfo(parts.hostname,443,type=socket.SOCK_STREAM)
    if not addresses or not all(ipaddress.ip_address(x[4][0]).is_global for x in addresses):
        raise ValueError('Use a public host. For local HTML, supply a file path.')
    request = Request(url, headers={'User-Agent':'WordPress-layout-inventory/1.0','Accept':'text/html'})
    with build_opener(ProxyHandler({}),DirectOnly()).open(request,timeout=15) as res:
        if res.status != 200 or res.headers.get_content_type() != 'text/html':
            raise ValueError('Expected a successful HTML response.')
        return res.read(MAX_BYTES + 1)


def inspect(data, base):
    if len(data)>MAX_BYTES:
        raise ValueError('HTML exceeds the 5 MiB per-page limit.')
    doc = BeautifulSoup(data,'html.parser')
    if doc.select_one('#wpadminbar,body.logged-in,form#loginform'):
        raise ValueError('Use a signed-out page or a sanitised local fixture.')
    site = origin(base)
    root = doc.body or doc
    classes = root.get('class',[])
    page_id = next((int(c[8:]) for c in classes if re.fullmatch(r'page-id-\d+',c)),None)
    counts = {name:len(root.select(name)) for name in ('header','nav','main','section','article','h1','form','img','video','footer')}
    ids = Counter(n.get('id') for n in root.select('[id]') if n.get('id'))
    links, media, skipped = Counter(), [], Counter()
    for a in root.select('a[href]'):
        raw = a['href'].strip()
        if raw.startswith('#'):
            links['fragment'] += 1
            if raw[1:] and raw[1:] not in ids:
                skipped['unmatchedFragment'] += 1
            continue
        target = urlsplit(urljoin(base,raw))
        if target.scheme not in ('http','https'):
            links['contactOrOther'] += 1
            continue
        if target.hostname!=urlsplit(site).hostname:
            links['external'] += 1
        elif re.search(r'(^|&)(preview|preview_id|preview_nonce)=',target.query):
            links['preview'] += 1
        else:
            links['sameHost'] += 1
    for element in root.select('img,video,source'):
        src = element.get('src') or element.get('data-src') or ''
        target = urlsplit(urljoin(base,src))
        path = target.path if (src and target.scheme=='https' and target.hostname==urlsplit(site).hostname
                               and not target.query and re.fullmatch(r'/[\w./%+-]+\.(?:png|jpe?g|webp|avif|svg|mp4|webm)',target.path,re.I)) else None
        media.append({'tag':element.name,'path':path,
                      'width':element.get('width') if str(element.get('width','')).isdigit() else None,
                      'height':element.get('height') if str(element.get('height','')).isdigit() else None,
                      'alt':('missing' if not element.has_attr('alt') else 'empty' if not element['alt'].strip() else 'present') if element.name=='img' else None})
    styles = '\n'.join(s.get_text() for s in doc.find_all('style'))
    tokens = sorted(set(re.findall(r'(--[A-Za-z][\w-]*)\s*:',styles)))
    colors = Counter(re.findall(r'#[\da-fA-F]{3,8}\b(?=\s*[;},)])',styles.lower()))
    return {'origin':site,'pageId':page_id,'landmarks':counts,
            'headingLevels':[int(x.name[-1]) for x in root.find_all(re.compile(r'^h[1-6]$'))],
            'duplicateIdCount':sum(v>1 for v in ids.values()), 'links':links,
            'warnings':skipped,'media':media,'inlineCssVariables':tokens[:100],
            'inlineColors':dict(colors.most_common(24)),
            'stylesheets':len(doc.select('link[rel~="stylesheet"]')),
            'elementorContainers':len(root.select('[data-elementor-type]'))}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',help='Local HTML file or an explicit public HTTPS page')
    ap.add_argument('--base-url',help='Original HTTPS page URL for a saved file')
    ap.add_argument('--allow-public',action='store_true',help='Permit one anonymous HTTPS GET')
    ap.add_argument('--out',type=Path,required=True)
    args = ap.parse_args()
    if '://' in args.source:
        if not args.allow_public or args.base_url:
            ap.error('Remote mode needs --allow-public and no --base-url.')
        base = args.source
        data = download(base)
    else:
        if args.source.startswith(('\\\\','//')):
            ap.error('Choose a local HTML file.')
        src = Path(args.source)
        if src.suffix.lower() not in ('.htm','.html') or src.resolve()==args.out.resolve():
            ap.error('Select an HTML file and a separate report path.')
        base = args.base_url or 'https://example.test/'
        with src.open('rb') as reader:
            data = reader.read(MAX_BYTES + 1)
    report = inspect(data,base)
    if args.out.suffix.lower()!='.json':
        ap.error('Report filename must end in .json.')
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Inventory saved. Media records:',len(report['media']))


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError) as exc:
        sys.exit('Inventory failed. Check the file, signed-out URL, size and access. '+type(exc).__name__)
