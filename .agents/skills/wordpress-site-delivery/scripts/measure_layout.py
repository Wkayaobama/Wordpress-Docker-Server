#!/usr/bin/env python3
"""Measure a static page against a responsive design contract. Local files run offline."""
import argparse
import ipaddress
import json
import math
import re
import socket
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

from playwright.sync_api import Error as BrowserError, sync_playwright


DIMENSIONS = {"minWidth", "maxWidth", "minHeight", "maxHeight", "minGutter", "columnGap", "rowGap"}
NUMERIC = DIMENSIONS | {"count", "columns"}
FIELDS = NUMERIC | {"selector", "centered", "color", "font", "allowOverflow"}
TOLERANCE = 1  # CSS pixels, for rounding only


def expected(value, width):
    if not isinstance(value, dict):
        return value
    return value[max((k for k in value if int(k) <= width), key=int)]


def load_contract(path):
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or set(config) - {"widths", "elements", "noOverlap", "alignLeft"}:
        raise ValueError("Unknown contract field")
    widths = config.setdefault("widths", [320, 390, 768, 1024, 1440])
    if (not isinstance(widths, list) or not widths or len(widths) > 20
            or any(type(w) is not int or not 100 <= w <= 7680 for w in widths)
            or len(widths) != len(set(widths))):
        raise ValueError("Use 1 to 20 distinct viewport widths from 100 to 7680")
    elements = config.get("elements")
    if not isinstance(elements, dict) or not elements:
        raise ValueError("Define named elements")
    for name, rule in elements.items():
        if (not name or not isinstance(rule, dict) or set(rule) - FIELDS
                or not isinstance(rule.get("selector"), str) or not rule["selector"].strip()):
            raise ValueError(f"{name}: check selector and rule names")
        for field, value in rule.items():
            if field in NUMERIC:
                if isinstance(value, dict):
                    if "0" not in value or not all(re.fullmatch(r"0|[1-9][0-9]*", k) for k in value):
                        raise ValueError(f"{name}.{field}: breakpoint maps must start at 0")
                    values = value.values()
                else:
                    values = [value]
                for number in values:
                    if (type(number) not in (float, int) or not math.isfinite(number) or number < 0
                            or (field in ("columns", "count") and type(number) is not int)):
                        raise ValueError(f"{name}.{field}: invalid number")
            elif field in ("allowOverflow", "centered") and not isinstance(value, bool):
                raise ValueError(f"{name}.{field}: expected a Boolean")
            elif field in ("font", "color") and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name}.{field}: expected a string")
    for field in ("alignLeft", "noOverlap"):
        pairs = config.setdefault(field, [])
        if not isinstance(pairs, list) or any(not isinstance(p, list) or len(p) != 2
                or any(not isinstance(k, str) or k not in elements for k in p) for p in pairs):
            raise ValueError(f"{field}: use pairs of element names")
    return config


MEASURE = r"""async rules => {
  await document.fonts.ready;
  const round = x => Math.round(x * 100) / 100;
  const present = e => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility === "visible";
  };
  const measure = e => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    const tracks = s.gridTemplateColumns.replace(/\[[^\]]+\]/g, '').match(/[\d.]+px/g) || [];
    return {
      x:round(r.left), y:round(r.top), width:round(r.width), height:round(r.height),
      right:round(r.right), bottom:round(r.bottom), rightGutter:round(innerWidth - r.right),
      overflowX:Math.max(0, e.scrollWidth - e.clientWidth),
      display:s.display, grid:s.gridTemplateColumns, columns:tracks.filter(t => parseFloat(t)>0).length,
      columnGap:s.columnGap, rowGap:s.rowGap, padding:s.padding, margin:s.margin,
      color:s.color, background:s.backgroundColor, font:s.fontFamily, size:s.fontSize,
      weight:s.fontWeight, lineHeight:s.lineHeight, radius:s.borderRadius, fit:s.objectFit
    };
  };
  const elements = Object.fromEntries(Object.entries(rules).map(([name, rule]) => [
    name, [...document.querySelectorAll(rule.selector)].filter(present).map(measure)
  ]));
  const images = [...document.images];
  return {width:innerWidth, height:innerHeight, contentWidth:document.documentElement.scrollWidth,
    imageCount:images.length, missingImages:images.flatMap((img,i) =>
      (!img.complete || !img.naturalWidth) && getComputedStyle(img).display !== 'none'
      && (img.currentSrc || img.getAttribute('src') || img.getAttribute('srcset')) ? [i+1] : []),
    elements};
}"""


def color(text):
    if re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        return "rgb(" + ", ".join(str(n) for n in bytes.fromhex(text[1:])) + ")"
    return text


def inspect_page(result, config):
    width, groups = result["width"], result["elements"]
    issues = result["issues"] = []
    tokens = {key: Counter() for key in ("color", "background", "font", "size", "lineHeight",
                                         "padding", "margin", "columnGap", "rowGap", "radius")}
    if result["contentWidth"] > width + TOLERANCE:
        issues.append(f"document scroll width {result['contentWidth']} exceeds {width}")
    for index in result["missingImages"]:
        issues.append(f"Image {index} failed to load")
    for name, spec in config["elements"].items():
        boxes = groups[name]
        rule = {k: expected(v, width) for k, v in spec.items()}
        count = rule.get("count")
        if (count is None and not boxes) or (count is not None and len(boxes) != count):
            issues.append(f"{name}: expected {rule.get('count', 'at least 1')}, found {len(boxes)}")
        for i, box in enumerate(boxes):
            label = f"{name}[{i}]"
            for key in tokens:
                tokens[key][box[key]] += 1
            if not rule.get("allowOverflow") and (box["overflowX"] > TOLERANCE
                    or min(box["x"], box["rightGutter"]) < -TOLERANCE):
                issues.append(f"{label}: horizontal overflow or clipping")
            if rule.get("centered") and abs(box["x"] - box["rightGutter"]) > TOLERANCE:
                issues.append(f"{label}: unequal left and right gutters")
            actual = {"minWidth": box["width"], "maxWidth": box["width"], "minHeight": box["height"],
                      "maxHeight": box["height"], "minGutter": min(box["x"], box["rightGutter"]),
                      "columns": box["columns"], "color": box["color"],
                      "font": box["font"].split(",")[0].strip(" '\"").casefold()}
            for field in ("columnGap", "rowGap"):
                value = box[field]
                if value == "normal":
                    value = 0
                elif value.endswith("px"):
                    value = float(value[:-2])
                actual[field] = value
            for field, measured in actual.items():
                if field not in rule:
                    continue
                goal = rule[field]
                if field.startswith("min"):
                    valid = measured + TOLERANCE >= goal
                elif field.startswith("max"):
                    valid = measured - TOLERANCE <= goal
                elif field in ("columnGap", "rowGap"):
                    valid = isinstance(measured, (float, int)) and abs(measured - goal) <= TOLERANCE
                else:
                    if field == "color":
                        goal = color(goal)
                    elif field == "font":
                        goal = goal.casefold()
                    valid = measured == goal
                if not valid:
                    issues.append(f"{label}: {field} expected {goal}, measured {measured}")
    for kind in ("alignLeft", "noOverlap"):
        for left, right in config[kind]:
            a, b = list(enumerate(groups[left])), list(enumerate(groups[right]))
            pairs = combinations(a, 2) if left == right else product(a, b)
            for (i, x), (j, y) in pairs:
                if kind == "alignLeft":
                    bad = abs(x["x"] - y["x"]) > TOLERANCE
                else:
                    bad = (min(x["right"], y["right"]) - max(x["x"], y["x"]) > TOLERANCE
                           and min(x["bottom"], y["bottom"]) - max(x["y"], y["y"]) > TOLERANCE)
                if bad:
                    issues.append(f"{kind}: {left}[{i}] and {right}[{j}]")
    result["tokens"] = tokens


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def public_origin(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.username is not None or not parsed.hostname
            or parsed.port not in (443, None) or parsed.query or parsed.fragment):
        raise ValueError("Use a public HTTPS URL without credentials, query parameters or fragments")
    ips = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
    if not ips or not all(ipaddress.ip_address(i[4][0]).is_global for i in ips):
        raise ValueError("Only public addresses are supported")
    return parsed.hostname


def static_requests(host):
    # A fresh opener sends no browser credentials. Never follow redirects, even for images.
    client = build_opener(ProxyHandler({}), NoRedirect())
    counts = Counter()

    def handler(route):
        req = route.request
        url = urlsplit(req.url)
        kind = req.resource_type
        if (url.scheme != "https" or url.hostname != host or url.port not in (443, None)
                or url.username is not None or req.method != "GET"
                or kind not in {"document", "stylesheet", "image", "font"}
                or (kind == "document" and counts["documents"]) or counts["requests"] >= 120):
            counts["blocked"] += 1
            route.abort()
            return
        counts["requests"] += 1
        counts["documents"] += int(kind == "document")
        try:
            with client.open(req.url, timeout=10) as response:
                data = response.read(8_388_609)
                if len(data) > 8_388_608:
                    raise ValueError("Oversized resource")
                route.fulfill(status=response.status, body=data, content_type=response.headers.get("Content-Type"))
        except (OSError, ValueError):
            counts["failed"] += 1
            route.abort()
    return handler, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--channel", default="chrome")
    parser.add_argument("--allow-public", action="store_true")
    args = parser.parse_args()
    config = load_contract(args.contract)
    host = None
    if args.source.lower().startswith("https://") and args.allow_public:
        target = args.source
        host = public_origin(target)
    else:
        if "://" in args.source or args.source.startswith(("\\\\", "//")):
            parser.error("Pass a local HTML path, or --allow-public with a public HTTPS URL")
        path = Path(args.source).resolve(strict=True)
        if not path.is_file() or path.suffix.lower() not in {".html", ".htm"}:
            parser.error("Expected a local HTML file")
        target = path.as_uri()
    if args.out.resolve() == args.contract.resolve() or (not host and args.out.resolve() == path):
        parser.error("Use a distinct output file")
    report = {"ok": True, "mode": "static-https" if host else "offline", "pages": []}
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel=args.channel, headless=True)
        except BrowserError:
            if args.channel != "chrome":
                raise
            browser = pw.chromium.launch(headless=True)
        for width in config["widths"]:
            context = browser.new_context(viewport={"width": width, "height": 900},
                                          java_script_enabled=False, service_workers="block",
                                          offline=not host, reduced_motion="reduce", accept_downloads=False)
            if host:
                handler, counts = static_requests(host)
                context.route("**/*", handler)
            page = context.new_page()
            page.goto(target, wait_until="load", timeout=45000)
            result = page.evaluate(MEASURE, config["elements"])
            if host:
                result["network"] = counts
            inspect_page(result, config)
            report["pages"].append(result)
            if args.screenshots:
                args.screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=args.screenshots / f"layout-{width}.png", full_page=True, animations="disabled")
            context.close()
            print(f"{width}px: {len(result['issues'])} issue(s)")
            if result["issues"]:
                report["ok"] = False
        browser.close()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, BrowserError) as exc:
        print(f"Layout audit failed: {str(exc).splitlines()[0]}", file=sys.stderr)
        sys.exit(2)
