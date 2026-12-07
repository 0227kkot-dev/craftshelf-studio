#!/usr/bin/env python3
"""Round 2 and 3 browser check for the CraftShelf Studio site.

Serves the parent folder so the site is opened at a /craftshelf-studio/ subpath,
the same shape as a GitHub Pages project address, then loads every page at
1280 px and 390 px.

    export LD_LIBRARY_PATH=/workspace/.cache/chrome/sysroot/usr/lib/x86_64-linux-gnu
    python3 test/browser_check.py

Screenshots: /workspace/downloads/craftshelf-v2-{hub,backup,tools}.png
and test/out/{desktop,mobile}-<page>.png
"""

import functools
import http.server
import os
import socket
import socketserver
import sys
import threading
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVE_DIR = os.path.dirname(ROOT)
PREFIX = "/" + os.path.basename(ROOT) + "/"
DOWNLOADS = "/workspace/downloads"
OUT = os.path.join(ROOT, "test", "out")

PAGES = [
    ("hub", "index.html"),
    ("backup", "backup/index.html"),
    ("tools", "tools/index.html"),
    ("pattern", "pattern/index.html"),
    ("pet", "pattern/pet-photo-to-cross-stitch.html"),
    ("house", "pattern/house-portrait-cross-stitch.html"),
    ("memorial", "pattern/pet-memorial-cross-stitch.html"),
    ("privacy", "privacy.html"),
    ("terms", "terms.html"),
]
LANDING = {"pet", "house", "memorial"}
SHOT_PAGES = {"hub", "backup", "tools", "pattern"}
VIEWPORTS = [("desktop", 1280, 900), ("mobile", 390, 844)]

# Smallest of the five file names printed in assets/before-after.png is set at
# this size inside the 1000 px wide picture (test/make_before_after.py fits it).
IMAGE_NAME_PX = 33
IMAGE_NAME_MIN_CSS = 11.0

OVERLAP_GROUPS = [
    ".header-inner > .brand, .header-inner > .site-nav",
    ".hero-grid > *",
    ".tool-hero > *",
    ".card-grid > *",
    ".path-grid > *",
    ".scan-grid > *",
    ".stat-row > *",
    ".price-grid > *",
    ".mini-tools > *",
    ".steps > *",
    ".two-col > *",
    ".checker-band > *",
    ".pass-band > *",
    ".footer-bottom > *",
    ".footer-grid > *",
]

results = []


def check(ok, label, detail=""):
    results.append((bool(ok), label, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f"  ({detail})" if detail else ""))
    return ok


def warn(label, detail=""):
    results.append((True, "WARN " + label, detail))
    print(f"[WARN] {label}" + (f"  ({detail})" if detail else ""))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=SERVE_DIR)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


LAYOUT_JS = """
(groups) => {
  const out = {overflow: [], offenders: [], overlaps: [], tiny: 0};
  const vw = window.innerWidth;
  out.scrollWidth = document.documentElement.scrollWidth;
  out.docHeight = document.documentElement.scrollHeight;

  const visible = (el) => {
    const s = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0;
  };

  document.querySelectorAll('body *').forEach((el) => {
    if (!visible(el)) return;
    if (el.closest('.table-wrap')) return;
    if (el.closest('.compare-wrap')) return;
    if (el.closest('.skip')) return;
    const r = el.getBoundingClientRect();
    if (r.right > vw + 1.5 || r.left < -1.5) {
      out.offenders.push({
        tag: el.tagName.toLowerCase(),
        cls: (el.className || '').toString().slice(0, 60),
        left: Math.round(r.left), right: Math.round(r.right)
      });
    }
  });

  groups.forEach((selector) => {
    const els = Array.from(document.querySelectorAll(selector)).filter(visible);
    for (let i = 0; i < els.length; i++) {
      for (let j = i + 1; j < els.length; j++) {
        const a = els[i].getBoundingClientRect();
        const b = els[j].getBoundingClientRect();
        const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (w > 2 && h > 2) {
          out.overlaps.push({
            group: selector,
            a: els[i].tagName.toLowerCase() + '.' + (els[i].className || '').toString().split(' ')[0],
            b: els[j].tagName.toLowerCase() + '.' + (els[j].className || '').toString().split(' ')[0],
            area: Math.round(w * h)
          });
        }
      }
    }
  });

  // Tap targets on mobile: primary buttons should be at least 40 px tall.
  out.tiny = Array.from(document.querySelectorAll('.btn')).filter((el) => {
    const r = el.getBoundingClientRect();
    return r.height > 0 && r.height < 40;
  }).length;

  return out;
}
"""


def run():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DOWNLOADS, exist_ok=True)
    port = free_port()
    httpd = serve(port)
    base = f"http://127.0.0.1:{port}{PREFIX}"
    print(f"Serving {SERVE_DIR} at {base}\n")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for vp_name, width, height in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": width, "height": height},
                                          device_scale_factor=1)
                page = ctx.new_page()
                console_errors = []
                page_errors = []
                failed = []
                bad_responses = []

                def on_console(msg, store=console_errors):
                    if msg.type == "error":
                        store.append((msg.text, (msg.location or {}).get("url", "")))

                def on_pageerror(exc, store=page_errors):
                    store.append(str(exc))

                def on_failed(req, store=failed):
                    store.append((req.url, req.failure or ""))

                def on_response(resp, store=bad_responses):
                    if resp.status >= 400:
                        store.append((resp.url, resp.status))

                page.on("console", on_console)
                page.on("pageerror", on_pageerror)
                page.on("requestfailed", on_failed)
                page.on("response", on_response)

                for name, rel in PAGES:
                    console_errors.clear(); page_errors.clear()
                    failed.clear(); bad_responses.clear()
                    url = base + rel
                    page.goto(url, wait_until="load", timeout=30000)
                    page.wait_for_timeout(700)

                    label = f"{name} @ {width}px"
                    check(page.title().strip() != "", f"title set: {label}", page.title())
                    check(page.locator("link[rel=stylesheet]").count() > 0,
                          f"stylesheet linked: {label}")

                    local_bad = [u for u, s in bad_responses if u.startswith(base)]
                    check(not local_bad, f"no local 4xx/5xx: {label}", ", ".join(local_bad))

                    local_console = [t for t, u in console_errors
                                     if not u or u.startswith("http://127.0.0.1")]
                    check(not local_console, f"no console errors from the page: {label}",
                          " | ".join(local_console)[:300])
                    check(not page_errors, f"no JavaScript exceptions: {label}",
                          " | ".join(page_errors)[:300])

                    ext_only = [f"{u} {r}" for u, r in failed if not u.startswith("http://127.0.0.1")]
                    if ext_only:
                        warn(f"external requests that did not load: {label}", "; ".join(ext_only)[:200])

                    layout = page.evaluate(LAYOUT_JS, OVERLAP_GROUPS)
                    check(layout["scrollWidth"] <= width + 1,
                          f"no sideways scroll: {label}",
                          f"scrollWidth {layout['scrollWidth']} vs viewport {width}")
                    check(not layout["offenders"],
                          f"nothing runs past the viewport edge: {label}",
                          "; ".join(f"{o['tag']}.{o['cls']} {o['left']}..{o['right']}"
                                    for o in layout["offenders"])[:300])
                    check(not layout["overlaps"],
                          f"no overlapping blocks: {label}",
                          "; ".join(f"{o['a']} / {o['b']} {o['area']}px2"
                                    for o in layout["overlaps"])[:300])
                    check(layout["tiny"] == 0, f"buttons are at least 40px tall: {label}",
                          f"{layout['tiny']} short")

                    # Every internal link on the page answers 200.
                    hrefs = page.eval_on_selector_all(
                        "a[href]", "els => els.map(e => e.getAttribute('href'))")
                    internal = []
                    for href in hrefs:
                        if not href or href.startswith(("[", "#", "mailto:", "tel:", "data:")):
                            continue
                        if href.startswith("http") and not href.startswith(base):
                            continue
                        internal.append(urljoin(url, href))
                    bad = []
                    for link in sorted(set(internal)):
                        resp = page.request.get(link)
                        if resp.status >= 400:
                            bad.append(f"{link} {resp.status}")
                    check(not bad, f"internal links answer 200: {label}", "; ".join(bad)[:300])

                    # The before and after picture has to render, not just resolve.
                    if name == "tools":
                        shots = page.eval_on_selector_all(
                            "img.before-after",
                            "els => els.map(e => ({w: e.naturalWidth, h: e.naturalHeight, src: e.currentSrc}))")
                        check(len(shots) == 1, f"one before and after image: {label}",
                              str(len(shots)))
                        check(bool(shots) and shots[0]["w"] == 1000 and shots[0]["h"] == 640,
                              f"before and after image decodes at full size: {label}",
                              str(shots))
                        # The file names have to be readable, not just present:
                        # the picture is drawn at 1000 px and scaled to the column.
                        shown = page.eval_on_selector(
                            "img.before-after",
                            "e => e.getBoundingClientRect().width")
                        eff = shown * IMAGE_NAME_PX / 1000.0
                        check(eff >= IMAGE_NAME_MIN_CSS,
                              f"file names render at least {IMAGE_NAME_MIN_CSS:.0f}px: {label}",
                              f"image {shown:.0f}px wide, names {eff:.1f}px")

                    # The landing pages must offer the start button in the first
                    # screen, with no scrolling at a phone viewport.
                    if name in LANDING:
                        box = page.eval_on_selector(
                            ".lp-start",
                            "e => { const r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, h: r.height}; }")
                        check(box["h"] >= 56,
                              f"start button is large: {label}", f"{box['h']:.0f}px tall")
                        check(box["bottom"] <= height,
                              f"start button is above the fold: {label}",
                              f"bottom {box['bottom']:.0f} vs viewport {height}")

                    # Buy buttons point at the live Gumroad pages.
                    if name in ("backup", "tools"):
                        gum = page.eval_on_selector_all(
                            "a.gumroad-button", "els => els.map(e => e.getAttribute('href'))")
                        check(len(gum) >= 1, f"Gumroad overlay button present: {label}")
                        check(all(u.startswith("https://kkotthreads.gumroad.com/l/") for u in gum),
                              f"Gumroad buttons use a live product URL: {label}", ", ".join(gum))
                        paint = page.eval_on_selector_all(
                            "a.gumroad-button",
                            "els => els.map(e => { const c = getComputedStyle(e);"
                            " const r = e.getBoundingClientRect();"
                            " return {bg: c.backgroundColor, h: Math.round(r.height),"
                            " logo: !!e.querySelector('.logo-full') ? getComputedStyle(e.querySelector('.logo-full')).display : 'none'}; })")
                        check(all(p["bg"] not in ("rgba(0, 0, 0, 0)", "transparent") for p in paint),
                              f"Gumroad button keeps its own fill: {label}",
                              str([p["bg"] for p in paint]))
                        check(all(p["h"] >= 44 for p in paint),
                              f"Gumroad button is at least 44px tall: {label}",
                              str([p["h"] for p in paint]))
                        check(all(p["logo"] == "none" for p in paint),
                              f"Gumroad's injected logo stays hidden: {label}",
                              str([p["logo"] for p in paint]))

                    page.evaluate("window.scrollTo(0, 0)")
                    if vp_name == "desktop":
                        page.screenshot(path=os.path.join(OUT, f"desktop-{name}.png"),
                                        full_page=True)
                        if name in SHOT_PAGES:
                            page.screenshot(
                                path=os.path.join(DOWNLOADS, f"craftshelf-v2-{name}.png"),
                                full_page=True)
                    else:
                        page.screenshot(path=os.path.join(OUT, f"mobile-{name}.png"),
                                        full_page=True)

                ctx.close()

            # The free trial app: one self-contained file opened from /pattern/.
            for vp_name, width, height in VIEWPORTS:
                actx = browser.new_context(viewport={"width": width, "height": height},
                                          device_scale_factor=1)
                apage = actx.new_page()
                aerr = []
                apage.on("pageerror", lambda exc, store=aerr: store.append(str(exc)))
                apage.goto(base + "pattern/app.html", wait_until="load", timeout=30000)
                apage.wait_for_timeout(1200)
                label = f"pattern app @ {width}px"
                check("Pattern Studio" in apage.title(), f"app title set: {label}", apage.title())
                check(not aerr, f"app has no JavaScript exceptions: {label}",
                      " | ".join(aerr)[:300])
                limit = apage.locator("#limitNote").inner_text()
                check("300" in limit and "$4" in limit and "Pro" in limit and "one-time" in limit,
                      f"app states the free range, the Pro price and the full limit: {label}", limit)
                check(apage.locator("#btnBasicPdf").count() == 1
                      and "Basic PDF" in apage.locator("#btnBasicPdf").inner_text(),
                      f"the basic PDF button is free and named: {label}")
                check("Tiled Print PDF" in apage.locator("#btnPdf").inner_text(),
                      f"the tiled PDF button names Pro: {label}")
                check(apage.locator("#btnSaveJson").inner_text().endswith("(Pro)"),
                      f"project save is marked Pro: {label}")
                check(apage.locator("#proModal").is_hidden(),
                      f"the license modal starts closed: {label}")
                check(apage.locator("#btnUnlockTop").count() == 0,
                      f"app has no unlock button: {label}")
                check(apage.locator("#merge").count() == 1,
                      f"app has the similar color merge control: {label}")
                check(apage.locator("#fileInput").count() == 1,
                      f"app has the photo input: {label}")
                check(apage.locator("#btnPng").count() == 1,
                      f"app has the PNG export: {label}")
                shot = apage.eval_on_selector(
                    "#proModal img",
                    "e => ({w: e.naturalWidth, h: e.naturalHeight, shown: getComputedStyle(e).display})")
                check(shot["w"] > 0 and shot["h"] > 0,
                      f"the Pro modal preview image loads: {label}", str(shot))
                apage.evaluate("() => { document.querySelector('#proModal').hidden = false; }")
                apage.wait_for_timeout(150)
                box = apage.eval_on_selector("#proModal img", "e => e.getBoundingClientRect()")
                check(box["width"] > 60 and box["height"] > 60,
                      f"the Pro modal shows the preview at a readable size: {label}",
                      f"{box['width']:.0f}x{box['height']:.0f}")
                apage.evaluate("() => { document.querySelector('#proModal').hidden = true; }")

                sw = apage.evaluate("() => document.documentElement.scrollWidth")
                check(sw <= width + 1, f"app has no sideways scroll: {label}",
                      f"scrollWidth {sw} vs viewport {width}")
                apage.screenshot(path=os.path.join(OUT, f"{vp_name}-pattern-app.png"))
                actx.close()

            # What a phone actually shows: the picture at 390 px wide, drawn at
            # 2x so the file names can be judged without zooming.
            phone = browser.new_context(viewport={"width": 390, "height": 844},
                                       device_scale_factor=2)
            ppage = phone.new_page()
            ppage.goto(base + "tools/index.html", wait_until="load", timeout=30000)
            ppage.wait_for_timeout(600)
            shot = os.path.join(DOWNLOADS, "craftshelf-v2-before-after.png")
            ppage.locator("img.before-after").screenshot(path=shot)
            from PIL import Image as PILImage
            with PILImage.open(shot) as im:
                print(f"\nphone shot {shot} {im.size[0]}x{im.size[1]}")
            phone.close()
            browser.close()
    finally:
        httpd.shutdown()

    failed_items = [r for r in results if not r[0]]
    warns = [r for r in results if r[1].startswith("WARN")]
    print(f"\n{len(results) - len(failed_items)} passed, {len(failed_items)} failed, "
          f"{len(warns)} warnings")
    if failed_items:
        print("\nFailures:")
        for _, label, detail in failed_items:
            print(f"  - {label} {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run())
