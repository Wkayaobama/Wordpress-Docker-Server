"""Check the generated pages with local Chrome. --break-stack demonstrates a real regression."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

WIDTHS = (320, 390, 639, 640, 740, 741, 768, 1023, 1024, 1440, 1920)


def exercise(page, name):
    assert page.locator(".ws-pair").evaluate_all(
        "els=>els.every(el=>el.firstElementChild.matches('.ws-words') && el.lastElementChild.matches('.ws-art'))"
    ), (name, "expected text first in source order")
    target = f"#ws-{name}-exercises"
    ids = page.locator("[id]").evaluate_all("els => els.map(e => e.id)")
    assert all(ids) and len(ids) == len(set(ids)), (name, "duplicate or empty ID")
    assert page.locator("section").count() == page.get_by_role("region").count()
    levels = page.locator("h1,h2,h3").evaluate_all("els => els.map(e => +e.tagName[1])")
    expected = [1, 2] + [3] * 4 if name == "overview" else [1] + [2] * 4
    assert levels == expected + [2], (name, levels)

    links = page.get_by_role("link")
    assert links.count() == (2 if name == "overview" else 1)
    for link in links.all():
        assert link.get_attribute("href") == target
        link.press("Enter")
        assert page.url.endswith(target) and page.locator(target).evaluate("e => e === document.activeElement")
    # An anchor jump must put the next Tab on the first disclosure.
    page.keyboard.press("Tab")
    summaries = page.locator("summary")
    assert summaries.count() == 4 and summaries.first.evaluate("e => e.matches(':focus-visible')")
    for summary in summaries.all():
        summary.press("Space")
    assert page.locator("details[open] p:visible").count() == 4


def check_layout(page, name, width):
    page.set_viewport_size({"width": width, "height": 900})
    here = f"{name} at {width}px"

    def boxes(selector):
        return page.locator(selector).evaluate_all("els => els.map(e => e.getBoundingClientRect().toJSON())")

    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (here, "page overflow")
    clipped = page.locator(".ws-page *").evaluate_all("""els => els.filter(e =>
        e.clientWidth && e.scrollWidth > e.clientWidth + 1).map(e => e.outerHTML.slice(0, 60))""")
    assert not clipped, (here, "local overflow", clipped)
    assert all(min(b["width"], b["height"]) >= 44 for b in boxes("a,summary")), (here, "small target")
    frame, = boxes(".ws-page")
    assert frame["left"] >= 16 and frame["width"] <= 1152 and abs(frame["left"] + frame["right"] - width) < 1, here
    sections = boxes("section")
    for before, after in zip(sections, sections[1:]):
        assert 40 <= after["top"] - before["bottom"] <= 88, (here, "section gap")
    title = page.locator("h1").evaluate("e => parseFloat(getComputedStyle(e).fontSize)")
    assert 36 <= title <= 64, (here, "heading size", title)

    cards = boxes(".ws-card")
    columns = len({round(c["left"]) for c in cards})
    assert columns == (1 if width < 640 else 2 if width < 1024 else 4), (here, "columns", columns)
    assert all(c["width"] >= 208 for c in cards), (here, "narrow card")
    words, art = boxes(".ws-words"), boxes(".ws-art[aria-hidden=true]")
    assert len(words) == len(art) == (2 if name == "overview" else 1)
    for index, (copy, image) in enumerate(zip(words, art)):
        assert image["width"] > 0 and abs(image["width"] * .75 - image["height"]) < 1, (here, "4:3 art")
        if width <= 740:
            gap = image["top"] - copy["bottom"]
            assert 24 <= gap <= 64, (here, "expected text before media", index, gap)
        else:
            left, right = (image, copy) if index == len(words) - 1 else (copy, image)
            assert 24 <= right["left"] - left["right"] <= 64, (here, "desktop order or gap", index)
    print(f"{here}: columns={columns}, h1={title:g}px")


def main():
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--break-stack", action="store_true", help="inject a browser-only fault at 740px")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        shared_cards = None
        for name in ("overview", "catalogue"):
            preview = (args.directory / f"{name}.html").resolve()
            block = preview.with_suffix(".wp.html").read_bytes()
            assert block.count(b"<!-- wp:html -->") == block.count(b"<!-- /wp:html -->") == 1
            assert preview.read_bytes().count(block) == 1, (name, "preview and block differ")
            page = browser.new_page(offline=True, viewport={"width": 390, "height": 900})
            page.goto(preview.as_uri())
            copy = page.locator(".ws-card").all_text_contents()
            if shared_cards is not None:
                assert copy == shared_cards, "card content diverged between page compositions"
            shared_cards = copy
            exercise(page, name)
            if args.break_stack:
                page.add_style_tag(content="@media (width:740px) { .ws-reverse .ws-art { order:-1 } }")
            for width in WIDTHS:
                check_layout(page, name, width)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
