#!/usr/bin/env python3
"""Builds the Pro PDF sample that sits in the license modal.

Opens the converter in Chromium, converts the built-in sample at 300 x 300,
unlocks the Pro key against an intercepted Gumroad answer, exports the Pro
print PDF and crops one chart sheet. The crop shows the shaded 2-stitch
overlap bands and the sheet number in the corner, so the modal shows what the
$4 actually adds.

    export LD_LIBRARY_PATH=/workspace/.cache/chrome/sysroot/usr/lib/x86_64-linux-gnu
    python3 test/make_pro_preview.py

Writes assets/pro-pdf-preview.png and test/out/pro-preview-page.png.
"""

import functools
import http.server
import os
import socketserver
import threading

import fitz
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVE_DIR = os.path.dirname(ROOT)
PREFIX = "/" + os.path.basename(ROOT) + "/"
OUT = os.path.join(ROOT, "test", "out")
ASSET = os.path.join(ROOT, "assets", "pro-pdf-preview.png")
COUNT = "https://craftshelf.goatcounter.com/count"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    os.makedirs(OUT, exist_ok=True)
    handler = functools.partial(Quiet, directory=SERVE_DIR)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d%s" % (httpd.server_address[1], PREFIX)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                                      accept_downloads=True)
            ctx.route(COUNT + "*", lambda r: r.fulfill(status=200, body="ok"))
            ctx.route("**gumroad.com/**", lambda r: r.abort())
            ctx.route("https://api.gumroad.com/v2/licenses/verify*",
                      lambda r: r.fulfill(status=200, content_type="application/json",
                                          body='{"success":true,"purchase":{"refunded":false,"chargebacked":false}}'))
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "pattern/app.html", wait_until="load")
            page.wait_for_timeout(800)
            page.click("[data-sample] >> nth=0")
            page.wait_for_timeout(900)
            page.evaluate("() => window.STITCH.setGrid(300, 300)")
            page.click("#btnGenerate")
            page.wait_for_function(
                "() => document.querySelector('#toast').textContent.indexOf('300 × 300') === 0",
                timeout=180000)
            print("chart:", page.evaluate("() => window.STITCH.stats()"))

            page.click("#btnPdf")
            page.wait_for_selector("#proModal:not([hidden])")
            page.click("#proBuy")
            page.fill("#proKey", "TEST-LICENSE-0000")
            with page.expect_download(timeout=240000) as dl:
                page.click("#proVerify")
            pdf_path = os.path.join(OUT, "pro-preview.pdf")
            dl.value.save_as(pdf_path)
            print("pdf:", pdf_path, os.path.getsize(pdf_path), "bytes")

            doc = fitz.open(pdf_path)
            target = None
            for i, pg in enumerate(doc):
                text = pg.get_text()
                if "Chart sheet R2-C2" in text:
                    target = i
                    break
            if target is None:
                raise SystemExit("sheet R2-C2 not found in the PDF")
            print("sheet page:", target + 1, "of", doc.page_count)
            pix = doc[target].get_pixmap(dpi=150)
            full = os.path.join(OUT, "pro-preview-page.png")
            pix.save(full)
            doc.close()

            with Image.open(full) as im:
                w, h = im.size
                # the sheet header with its page number, then the lower rows
                # where the shaded overlap band runs along the bottom edge
                top = im.crop((0, 0, w, int(h * 0.105)))
                mid = im.crop((0, int(h * 0.47), w, int(h * 0.72)))
                target_w = 620
                def fit(piece):
                    return piece.resize((target_w, round(piece.height * target_w / piece.width)),
                                        Image.LANCZOS)
                top, mid = fit(top), fit(mid)
                gap = 16
                canvas = Image.new("RGB", (target_w, top.height + gap + mid.height), "white")
                canvas.paste(top, (0, 0))
                canvas.paste(mid, (0, top.height + gap))
                canvas.save(ASSET, optimize=True)
            print("preview:", ASSET, os.path.getsize(ASSET) // 1024, "KB")
            if errors:
                print("page errors:", errors)
            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
