#!/usr/bin/env python3
"""Action-event check for the CraftShelf Studio site.

Serves the parent folder, opens each page, clicks the tracked links and buttons
and records what the GoatCounter script would send. The counter endpoint is
intercepted and link navigation is cancelled, so nothing leaves the machine.

    export LD_LIBRARY_PATH=/workspace/.cache/chrome/sysroot/usr/lib/x86_64-linux-gnu
    python3 test/event_check.py
"""

import functools
import http.server
import os
import socketserver
import sys
import json
import re
import threading
import time
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVE_DIR = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "test", "out")
PREFIX = "/" + os.path.basename(ROOT) + "/"
COUNT = "https://craftshelf.goatcounter.com/count"

STAY = """
document.addEventListener('click', function (e) {
  var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
  if (a && !a.hasAttribute('download')) e.preventDefault();
}, true);
"""

results = []


def check(ok, label, detail=""):
    results.append((bool(ok), label, detail))
    mark = "PASS" if ok else "FAIL"
    line = f"[{mark}] {label}"
    if detail:
        line += f"  ({detail})"
    print(line)
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=SERVE_DIR)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main():
    httpd, port = serve()
    base = "http://127.0.0.1:%d%s" % (port, PREFIX)
    hits = []

    def on_count(route):
        query = urlparse(route.request.url).query
        params = {}
        for part in query.split("&"):
            key, _, value = part.partition("=")
            params[key] = unquote(value)
        hits.append({"path": params.get("p", ""), "title": params.get("t", ""),
                     "event": params.get("e") in ("1", "true")})
        route.fulfill(status=200, body="ok", content_type="text/plain")

    def events():
        return [h["path"] for h in hits if h["event"]]

    def wait_event(name, seconds=12):
        # page.wait_for_timeout pumps the sync API so intercepted requests land.
        rounds = int(seconds / 0.2)
        for _ in range(rounds):
            if "event/" + name in events():
                return True
            page.wait_for_timeout(200)
        return "event/" + name in events()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        ctx.add_init_script("window.goatcounter = { allow_local: true };")
        ctx.add_init_script(STAY)
        ctx.route(COUNT + "*", on_count)
        ctx.route("**gumroad.com/**", lambda r: r.abort())

        def on_verify(route):
            route.fulfill(status=200, content_type="application/json",
                          body='{"success":true,"purchase":{"refunded":false,"chargebacked":false}}')

        ctx.route("https://api.gumroad.com/v2/licenses/verify*", on_verify)

        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def open_page(path):
            page.goto(base + path, wait_until="load")
            page.wait_for_timeout(500)
            del hits[:]

        # 1. Hub
        open_page("index.html")
        for selector, name in (
            ("a[href='./pattern/'] >> nth=0", "go-pattern"),
            ("a[href='./pattern/app.html'] >> nth=0", "pattern-open-app"),
            ("a[href='./pattern/quiz.html'] >> nth=0", "pattern-quiz"),
            ("a[data-gc='promo-coffee'] >> nth=0", "promo-coffee"),
            ("a[href='./pattern/pet-photo-to-cross-stitch.html'] >> nth=0", "landing-pet"),
        ):
            page.click(selector, no_wait_after=True)
            page.wait_for_timeout(250)
            check("event/" + name in events(), "hub sends event/" + name)

        # 2. Packages page
        open_page("backup/index.html")
        for slug in ("second-store-beta", "craftshelf-starter", "craftshelf-full"):
            page.click("a[href='https://kkotthreads.gumroad.com/l/%s']" % slug,
                       no_wait_after=True)
            page.wait_for_timeout(250)
        for slug in ("second-store-beta", "craftshelf-starter", "craftshelf-full"):
            check("event/gumroad-click-" + slug in events(),
                  "packages page sends event/gumroad-click-" + slug)

        # 3. Tools page
        open_page("tools/index.html")
        for name in ("printpacker", "csvbridge", "qrslip", "sizecare", "batchphoto"):
            page.click("a[data-gc='tool-open-%s']" % name, no_wait_after=True)
            page.wait_for_timeout(250)
        page.click("a[href='https://kkotthreads.gumroad.com/l/sellerkit-global']",
                   no_wait_after=True)
        page.wait_for_timeout(250)
        for name in ("printpacker", "csvbridge", "qrslip", "sizecare", "batchphoto"):
            check("event/tool-open-" + name in events(),
                  "tools page sends event/tool-open-" + name)
        check("event/gumroad-click-sellerkit-global" in events(),
              "tools page sends event/gumroad-click-sellerkit-global")

        # 4. Pattern page
        open_page("pattern/index.html")
        for selector, name in (
            ("a[href='./app.html'] >> nth=0", "pattern-open-app"),
            ("a[data-gc='promo-coffee'] >> nth=0", "promo-coffee"),
            ("a[href='./quiz.html'] >> nth=0", "pattern-quiz"),
            ("a[href='./house-portrait-cross-stitch.html'] >> nth=0", "landing-house"),
        ):
            page.click(selector, no_wait_after=True)
            page.wait_for_timeout(250)
            check("event/" + name in events(), "pattern page sends event/" + name)

        # 4b. Landing pages: the start button and the coffee link
        for path, label in (("pattern/pet-photo-to-cross-stitch.html", "pet"),
                            ("pattern/house-portrait-cross-stitch.html", "house"),
                            ("pattern/pet-memorial-cross-stitch.html", "memorial")):
            open_page(path)
            page.click("a.lp-start", no_wait_after=True)
            page.wait_for_timeout(250)
            check("event/landing-start" in events(), label + " page sends event/landing-start")
            page.click("a[data-gc='promo-coffee'] >> nth=0", no_wait_after=True)
            page.wait_for_timeout(250)
            check("event/promo-coffee" in events(), label + " page sends event/promo-coffee")

        # 5. Quiz, answered through to the result and the CTA
        open_page("pattern/quiz.html")
        for _ in range(9):
            page.click(".opt-btn >> nth=0")
            page.wait_for_timeout(120)
        page.wait_for_selector("#ctaPattern")
        page.click("#ctaPattern", no_wait_after=True)
        page.wait_for_timeout(300)
        quiz = events()
        check(quiz.count("event/quiz-start") == 1,
              "quiz sends one start on the first answer", str(quiz.count("event/quiz-start")))
        check("event/quiz-complete" in quiz, "quiz sends event/quiz-complete")
        check("event/quiz-to-pattern" in quiz, "quiz sends event/quiz-to-pattern")

        # 6. Converter app: a 300 x 300 chart, the free basic PDF, the Pro gate.
        open_page("pattern/app.html")
        check(page.locator("#btnUnlockTop").count() == 0, "app has no unlock button")
        page.click("[data-sample] >> nth=0")
        page.wait_for_timeout(1000)
        page.evaluate("() => window.STITCH.setGrid(300, 300)")
        page.wait_for_timeout(200)
        t0 = time.time()
        page.click("#btnGenerate")
        check(wait_event("pattern-generate", 120), "app sends event/pattern-generate")
        page.wait_for_function(
            "() => /^300 × 300, \\d+ colors, \\d+ ms$/.test(document.querySelector('#toast').textContent)",
            timeout=180000)
        gen_ms = int(re.search(r"(\d+) ms", page.locator("#toast").inner_text()).group(1))
        gen_s = time.time() - t0
        check(gen_ms < 20000 and gen_s < 60,
              "a 300 x 300 chart converts without stalling",
              f"{gen_ms} ms in page, {gen_s:.1f} s wall")
        stats = page.evaluate("() => window.STITCH.stats()")
        check(stats["w"] == 300 and stats["h"] == 300 and stats["stitches"] > 0,
              "the 300 x 300 chart is built", str(stats))

        # The free basic PDF: 40 x 40 split, no overlap, no page numbers, no map.
        with page.expect_download(timeout=240000) as dl:
            page.click("#btnBasicPdf")
        basic_path = os.path.join(OUT, "basic-300.pdf")
        dl.value.save_as(basic_path)
        check(wait_event("pattern-pdf", 60), "app sends event/pattern-pdf for the basic PDF")
        page.wait_for_function(
            "() => document.querySelector('#toast').textContent.indexOf('Basic PDF exported') >= 0",
            timeout=240000)
        import fitz
        basic = fitz.open(basic_path)
        bpages = [pg.get_text() for pg in basic]
        check(len(bpages) >= 66, "the basic PDF splits a 300 chart into pages",
              f"{len(bpages)} pages")
        check(any("Chart sheet R1-C1" in t for t in bpages),
              "the basic PDF carries the first 40 x 40 chart sheet")
        check(not any("Overview map" in t for t in bpages),
              "the basic PDF has no overview map page")
        check(not any(re.search(r"page \d+ of \d+", t) for t in bpages),
              "the basic PDF has no page numbers")
        check(not any("2-stitch overlap shaded" in t for t in bpages),
              "the basic PDF has no overlap band")
        basic_p1 = os.path.join(OUT, "basic-p1.png")
        basic[0].get_pixmap(dpi=110).save(basic_p1)
        basic[2].get_pixmap(dpi=110).save(os.path.join(OUT, "basic-p3.png"))
        basic.close()

        # The Pro gate: the tiled PDF and the project save ask for the key.
        del hits[:]
        page.click("#btnPdf")
        check(wait_event("tiled-pdf-try"), "app sends event/tiled-pdf-try")
        check(page.locator("#proModal").is_visible(), "the tiled PDF opens the Pro modal")
        check(page.locator("#proModal img").is_visible(),
              "the Pro modal shows the Pro PDF preview")
        page.click("#proClose")
        check(page.locator("#proModal").is_hidden(), "the modal closes on Not now")
        del hits[:]
        page.click("#btnSaveJson")
        check(wait_event("project-save-try"), "app sends event/project-save-try")
        check(page.locator("#proModal").is_visible(), "project save opens the Pro modal")

        # Unlock with the test key: the pending save runs once the key checks out.
        page.click("#proBuy", no_wait_after=True)
        page.wait_for_timeout(250)
        check("event/pro-buy-click" in events(), "app sends event/pro-buy-click")
        page.fill("#proKey", "TEST-LICENSE-0000")
        with page.expect_download(timeout=30000) as dlsave:
            page.click("#proVerify")
        save_path = os.path.join(OUT, "pro-project.json")
        dlsave.value.save_as(save_path)
        page.wait_for_function(
            "() => localStorage.getItem('stitchstudio.pro.v1') === 'TEST-LICENSE-0000'",
            timeout=30000)
        check("event/pro-unlock-success" in events(), "app sends event/pro-unlock-success")
        check(os.path.getsize(save_path) > 1000, "the project file downloads after unlock",
              f"{os.path.getsize(save_path)} bytes")

        # The saved project restores the chart after the chart has changed.
        saved = json.load(open(save_path, encoding="utf-8"))
        check(saved.get("w") == 300 and saved.get("h") == 300 and saved.get("cells"),
              "the project file holds the 300 x 300 chart")
        hash_before = page.evaluate("() => window.STITCH.patternHash()")
        page.evaluate("() => window.STITCH.setGrid(120, 120)")
        page.click("#btnGenerate")
        page.wait_for_function(
            "() => document.querySelector('#toast').textContent.indexOf('120 × 120') >= 0",
            timeout=120000)
        check(page.evaluate("() => window.STITCH.stats().w") == 120,
              "a new 120 chart replaces the old one")
        page.set_input_files("#jsonInput", save_path)
        page.wait_for_function("() => window.STITCH.stats().w === 300", timeout=30000)
        check(page.evaluate("() => window.STITCH.patternHash()") == hash_before,
              "loading the project restores the same 300 x 300 chart")

        # The Pro PDF: overlap, page numbers and the overview map, then pages 1 and 2.
        with page.expect_download(timeout=240000) as dlpro:
            page.click("#btnPdf")
        pro_path = os.path.join(OUT, "pro-300.pdf")
        dlpro.value.save_as(pro_path)
        check(wait_event("pro-pdf", 60), "app sends event/pro-pdf for the Pro PDF")
        page.wait_for_function(
            "() => document.querySelector('#toast').textContent.indexOf('Pro print PDF exported') >= 0",
            timeout=240000)
        pro = fitz.open(pro_path)
        ppages = [pg.get_text() for pg in pro]
        check(any("Overview map" in t for t in ppages),
              "the Pro PDF has the full-chart map page")
        check(any(re.search(r"Sheet \d+ of \d+", t) for t in ppages),
              "the Pro PDF numbers its sheets")
        check(any("2-stitch overlap shaded" in t for t in ppages),
              "the Pro PDF shades the 2-stitch overlap")
        pro[0].get_pixmap(dpi=110).save(os.path.join(OUT, "pdf-p1.png"))
        pro[1].get_pixmap(dpi=110).save(os.path.join(OUT, "pdf-p2.png"))
        pro.close()

        page.click("a[data-gc='promo-coffee']", no_wait_after=True)
        page.wait_for_timeout(250)
        check("event/promo-coffee" in events(), "app sends event/promo-coffee")
        check(page.locator("a[href*='gumroad']").count() >= 1,
              "the app links the $4 Pro license on Gumroad")

        check(not errors, "no JavaScript errors on the tracked pages", " | ".join(errors)[:300])
        ctx.close()
        browser.close()

    httpd.shutdown()
    failed = [r for r in results if not r[0]]
    print("\n%d passed, %d failed" % (len(results) - len(failed), len(failed)))
    if failed:
        print("\nFailures:")
        for _, label, detail in failed:
            print("  - " + label + " " + detail)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
