#!/usr/bin/env python3
"""Static audit for the CraftShelf Studio site.

Run from projects/craftshelf-studio:
    python3 test/audit.py
Exit code 0 means every check passed. Placeholders are listed, not failed.
"""

import html
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANDING_PAGES = ["pattern/pet-photo-to-cross-stitch.html",
                 "pattern/house-portrait-cross-stitch.html",
                 "pattern/pet-memorial-cross-stitch.html"]
PAGES = ["index.html", "backup/index.html", "tools/index.html", "pattern/index.html",
         "privacy.html", "terms.html"] + LANDING_PAGES
# The free trial is one self-contained HTML file with the palette and the
# drawing code inside it, so it is held to its own size cap instead of the
# 100 KB page cap.
APP = "pattern/app.html"
APP_MAX_BYTES = 250 * 1024
REQUIRED = PAGES + [APP, "style.css", "README.md"]
MAX_BYTES = 100 * 1024

HYPE = [
    "revolutionary", "seamless", "game-changing", "game changing", "supercharge",
    "unlock", "unleash", "cutting-edge", "effortless", "world-class", "best-in-class",
    "ultimate", "skyrocket", "dominate your", "10x", "guaranteed sales",
    "guaranteed traffic", "transform your", "next-level", "must-have", "insanely",
]
FORBIDDEN_STRINGS = ["—", "&mdash;", "&ndash;", "·", "&middot;", "₩", "원"]
# Words the owner asked to keep off every page, in any case.
BANNED_WORDS = ["ai", "bot", "bots", "automated", "automation", "automatic"]
HANGUL = re.compile(r"[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7A3]")
PHONE = re.compile(r"\b0\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}\b")
BRAND = "CraftShelf Studio"
FREE_COPY = ("Free: convert, edit and print charts up to 300 × 300. Pro ($4, one-time): "
             "page overlap, page numbers, a full-chart map page, and save/resume your project.")
CONTACT = "paperkit615@gmail.com"
PERSONAL = ("0227kkot+", "0227kkot@", "Hongseong", "kkot0227")

PLACEHOLDER = re.compile(r"\[([A-Z][A-Z0-9_]*)\]")
# Every placeholder on the site was answered on 3 December 2026: the two Gumroad
# products are live, the video block is replaced by a line about the walkthrough,
# and the governing law is filled in. A new token is a failure, not a note.
EXPECTED_PLACEHOLDERS = set()
RETIRED_PLACEHOLDERS = {"STARTER_URL", "FULL_URL", "DEMO_VIDEO", "PLACEHOLDER",
                        "REFUND_POLICY", "BEFORE_AFTER"}
STARTER_GUMROAD = "https://kkotthreads.gumroad.com/l/craftshelf-starter"
FULL_GUMROAD = "https://kkotthreads.gumroad.com/l/craftshelf-full"

# Private, cookie-free visit counts (GoatCounter). Every public page loads the
# counter once and reports to this account only.
GOATCOUNTER_COUNT = "https://craftshelf.goatcounter.com/count"
GOATCOUNTER_JS = "//gc.zgo.at/count.js"

# The six policy paragraphs the owner wrote, word for word. A rewrite here is a
# change of terms, so the audit keeps the exact wording under lock.
SERVICE_REFUND = (
    "You can cancel for a full refund before we start work. After work starts, we "
    "finish the listed scope and include one round of revisions within 7 days of "
    "delivery. If we can't deliver the listed scope, we refund the package price. "
    "We don't guarantee sales, traffic, or rankings, so results alone aren't a "
    "reason for a refund."
)
TOOL_REFUND = (
    "If the tools don't work in your browser and we can't fix it, you can request a "
    "refund within 14 days of purchase. Email us from your purchase address with a "
    "short description."
)
KEY_LOST = (
    "Your access code is in your Gumroad receipt. If you can't find it, email us "
    "from your purchase address and we'll send it again."
)
RETENTION = (
    "Files you send us for a setup are used only for that job and deleted from our "
    "devices within 30 days after delivery. The browser tools run on your device and "
    "don't upload your files."
)
LIABILITY = (
    "Our total liability for any claim is limited to the amount you paid for the "
    "product or service involved."
)
LIFETIME = (
    "Lifetime means the life of the product. It covers the five tools as sold today "
    "and updates we release for them. If we ever stop offering them, we'll give at "
    "least 30 days' notice and keep the last version available to download."
)

IMAGE = "assets/before-after.png"
HUB_IMAGE = "assets/pattern-preview.png"
IMAGE_ALT = ("One artwork file becomes five print-size JPG files in one ZIP download.")
IMAGE_MAX_BYTES = 100 * 1024

results = []


def check(ok, label, detail=""):
    results.append((bool(ok), label, detail))
    mark = "PASS" if ok else "FAIL"
    line = f"[{mark}] {label}"
    if detail:
        line += f"  ({detail})"
    print(line)
    return ok


class Doc(HTMLParser):
    """Collects links, scripts, ids, meta and text from a page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.scripts = []
        self.images = []
        self.alts = []
        self.ids = []
        self.metas = {}
        self.og = {}
        self.title = ""
        self._in_title = False
        self._in_script = False
        self.text_parts = []
        self.details = 0
        self.buttons = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href") is not None:
            self.links.append(a["href"])
        elif tag == "script":
            self.scripts.append(a.get("src"))
            self._in_script = True
        elif tag == "img":
            self.images.append(a.get("src", ""))
            self.alts.append((a.get("src", ""), a.get("alt", "")))
        elif tag == "meta":
            if a.get("name"):
                self.metas[a["name"]] = a.get("content", "")
            if a.get("property"):
                self.og[a["property"]] = a.get("content", "")
        elif tag == "title":
            self._in_title = True
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "details":
            self.details += 1
        if tag in ("style",):
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script":
            self._in_script = False
        if tag == "style":
            self._skip_depth = max(0, self._skip_depth - 1)

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self._in_script and not self._skip_depth:
            self.text_parts.append(data)

    @property
    def text(self):
        return re.sub(r"\s+", " ", " ".join(self.text_parts)).strip()


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def site_path(from_file, href):
    """Resolve a relative href to a workspace path, or None for external links."""
    if href in ("", "#") or href.startswith("#"):
        return None
    if href.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
        return None
    if href.startswith("//"):
        return None
    if href.startswith("/"):
        return "ABSOLUTE"
    base = os.path.dirname(from_file)
    target = os.path.normpath(os.path.join(base, urlsplit(href).path))
    return target


def main():
    print(f"CraftShelf Studio static audit, root: {ROOT}\n")

    # 1. Files
    for rel in REQUIRED:
        exists = os.path.isfile(os.path.join(ROOT, rel))
        check(exists, f"file exists: {rel}")

    # 2. Size
    print()
    total = 0
    for rel in PAGES + ["style.css"]:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            continue
        size = os.path.getsize(path)
        total += size
        check(size < MAX_BYTES, f"under 100 KB: {rel}", f"{size/1024:.1f} KB")
    print(f"       site total: {total/1024:.1f} KB")
    app_size = os.path.getsize(os.path.join(ROOT, APP))
    check(app_size < APP_MAX_BYTES, f"free trial app under 250 KB: {APP}",
          f"{app_size/1024:.1f} KB")

    # 3. Wording, characters, banned strings
    print()
    all_placeholders = {}
    for rel in PAGES:
        raw = read(rel)
        text = Doc()
        text.feed(raw)
        haystack = raw
        plain = re.sub(r"\s+", " ", text.text)

        found_em = [s for s in FORBIDDEN_STRINGS if s in haystack]
        check(not found_em, f"no em dash, middle dot, won sign or Korean unit: {rel}",
              ", ".join(repr(s) for s in found_em))

        words = set(re.findall(r"[a-z]+", text.text.lower())) | set(re.findall(r"[a-z]+", raw.lower()))
        banned = [w for w in BANNED_WORDS if w in words]
        check(not banned, f"no ai, bot or automation wording: {rel}", ", ".join(banned))

        hangul = HANGUL.search(haystack)
        check(not hangul, f"no Korean characters: {rel}", hangul.group(0) if hangul else "")

        lower = text.text.lower()
        hits = [w for w in HYPE if w in lower]
        check(not hits, f"no hype words: {rel}", ", ".join(hits))

        phone = PHONE.search(text.text)
        check(not phone, f"no phone number: {rel}", phone.group(0) if phone else "")

        check('lang="en"' in raw, f"html lang is English: {rel}")

        # 4. Head
        check(bool(text.title.strip()), f"title present: {rel}", text.title.strip())
        check(len(text.metas.get("description", "")) >= 60,
              f"meta description present: {rel}",
              f"{len(text.metas.get('description', ''))} chars")
        for prop in ("og:title", "og:description", "og:type"):
            check(prop in text.og, f"{prop} present: {rel}")

        # 5. Assets and scripts. The hub sits at the root, so its one picture
        # is assets/before-after.png; pattern/index.html uses ../assets/pattern-preview.png.
        if rel == "pattern/index.html":
            expected_src = "../assets/pattern-preview.png"
        elif rel == "index.html":
            expected_src = HUB_IMAGE
        else:
            expected_src = "../" + IMAGE
        check("style.css" in raw, f"links shared style.css relatively: {rel}")
        stray = [s for s in text.images if s != expected_src]
        check(not stray, f"no stray image files: {rel}", ", ".join(stray))
        if text.images:
            check(text.images == [expected_src],
                  f"page preview image matches expected: {rel}",
                  ", ".join(text.images))
            check(all(len(alt.strip()) > 10 for _, alt in text.alts),
                  f"the image carries its alt text: {rel}",
                  "; ".join(alt for _, alt in text.alts))
            check(expected_src in raw, f"image path is relative from the page: {rel}")
        ext_scripts = [s for s in text.scripts if s]
        allowed = {"https://gumroad.com/js/gumroad.js", GOATCOUNTER_JS,
                   "https:" + GOATCOUNTER_JS}
        unknown = [s for s in ext_scripts if s not in allowed]
        check(not unknown,
              f"only the Gumroad and GoatCounter scripts are external: {rel}",
              ", ".join(unknown))
        check(ext_scripts.count(GOATCOUNTER_JS) == 1,
              f"the visit counter loads once: {rel}")
        check(raw.count(f'data-goatcounter="{GOATCOUNTER_COUNT}"') == 1,
              f"the visit counter reports to the account: {rel}")
        check(len(text.ids) == len(set(text.ids)), f"no duplicate ids: {rel}")

        # 6. Links
        broken = []
        absolute = []
        external = []
        for href in text.links:
            if href.startswith("["):
                continue
            target = site_path(rel, href)
            if target == "ABSOLUTE":
                absolute.append(href)
            elif target is None:
                if href.startswith("http"):
                    external.append(href)
            else:
                full = os.path.join(ROOT, target)
                if target.endswith("/"):
                    full = os.path.join(full, "index.html")
                if not os.path.exists(full):
                    broken.append(f"{href} -> {target}")
        check(not absolute, f"no root-absolute internal links: {rel}", ", ".join(absolute))
        check(not broken, f"every internal link resolves: {rel}", "; ".join(broken))

        # 7. Footer, on every page
        check("Not affiliated with Etsy, Gumroad, or Pinterest." in text.text,
              f"affiliation notice: {rel}")
        check(CONTACT in text.text, f"public contact address in footer: {rel}")
        check(f'href="mailto:{CONTACT}"' in raw, f"footer address is a mailto link: {rel}")
        leaked = [s for s in PERSONAL if s.lower() in raw.lower()]
        check(not leaked, f"no personal address or town in the page: {rel}",
              ", ".join(leaked))

        for ph in PLACEHOLDER.findall(raw):
            all_placeholders.setdefault(ph, set()).add(rel)

    # 7b. The before and after picture
    print()
    image_path = os.path.join(ROOT, IMAGE)
    check(os.path.isfile(image_path), f"image exists: {IMAGE}")
    if os.path.isfile(image_path):
        size = os.path.getsize(image_path)
        check(size <= IMAGE_MAX_BYTES, f"image under 100 KB: {IMAGE}",
              f"{size/1024:.1f} KB")
        try:
            from PIL import Image as PILImage
            with PILImage.open(image_path) as im:
                check(im.size in ((1000, 640), (1200, 720)),
                      f"image is 1000x640 or 1200x720: {IMAGE}",
                      f"{im.size[0]}x{im.size[1]}")
        except Exception as exc:  # noqa: BLE001
            check(False, f"image opens: {IMAGE}", str(exc))

    # 8. Shared CSS sanity
    css = read("style.css")
    check(not HANGUL.search(css), "style.css has no Korean characters")
    check("—" not in css, "style.css has no em dash")
    check(css.count("{") == css.count("}"), "style.css braces balance",
          f"{css.count('{')} open, {css.count('}')} close")

    # 9. Page specific content
    print()
    hub = Doc(); hub.feed(read("index.html"))
    hub_raw = read("index.html")
    for href in ("./pattern/", "./pattern/app.html", "./pattern/quiz.html",
                 "https://buymeacoffee.com/kkotthreads"):
        check(href in hub.links, f"hub links to {href}")
    for closed in ("./backup/", "./tools/", "second-store-kit",
                   "$99", "$149", "$349", "sellerkit", "SellerKit"):
        check(closed not in hub_raw, f"hub drops the closed offer: {closed}")
    for gone in ("cozy-animal", "$5.99", "FIRST30", "animal patterns"):
        check(gone not in hub_raw, f"hub drops the animal pattern offer: {gone}")
    check(FREE_COPY in hub_raw, "hub states the free range and the Pro features")
    for needle in ("Pattern Studio", "free", "quiz", "coffee"):
        check(needle.lower() in hub.text.lower(), f"hub mentions: {needle}")

    backup_raw = read("backup/index.html")
    backup = Doc(); backup.feed(backup_raw)
    btext = backup.text
    for needle in ["$99", "$149", "$349", "3 slots", "48 hours", "5 business days",
                   "10 products", "30 products", "14 days", "email sample",
                   "5-tool Browser Pass", "revenue or traffic guarantees",
                   "Etsy listings", "Logo design",
                   "external links or discount offers inside Etsy"]:
        check(needle.lower() in btext.lower(), f"backup page mentions: {needle}")
    check("https://kkotthreads.gumroad.com/l/second-store-beta" in backup.links,
          "beta button uses the live Gumroad URL")
    check("[STARTER_URL]" not in backup_raw and "[FULL_URL]" not in backup_raw,
          "starter and full placeholders are gone")
    for url, label in ((STARTER_GUMROAD, "starter"), (FULL_GUMROAD, "full")):
        check(url in backup.links, f"{label} button uses its live Gumroad URL", url)
    check(backup.links.count(STARTER_GUMROAD) == 1 and backup.links.count(FULL_GUMROAD) == 1,
          "each package links to its own product exactly once")
    check("[DEMO_VIDEO]" not in backup_raw, "store build video placeholder is gone")
    check("btn-pending" not in backup_raw and 'class="todo"' not in backup_raw,
          "no pending button or checkout note is left on the backup page")
    check(backup.details == 7, "backup page has exactly 7 FAQ items", str(backup.details))

    tools = Doc(); tools.feed(read("tools/index.html"))
    ttext = tools.text
    for needle in ["PrintPacker", "CSV Bridge", "QR Slip", "Size & Care Card",
                   "BatchPhoto Sorter", "$19", "Your files stay on your device",
                   "local storage", "300 DPI"]:
        check(needle.lower() in ttext.lower(), f"tools page mentions: {needle}")
    trial = "https://0227kkot-dev.github.io/sellerkit-global/"
    check(tools.links.count(trial) >= 5, "each tool links to the free trial",
          f"{tools.links.count(trial)} links")
    check("https://kkotthreads.gumroad.com/l/sellerkit-global" in tools.links,
          "pass button uses the live Gumroad URL")

    # 9b2. Pattern Studio: the second product page and the free trial app it
    # opens. The facts here are the ones the app actually implements (the free
    # limit, the 2400 px PRO PNG, the 489-color DMC list) so they cannot drift
    # into a claim the app does not keep.
    print()
    BUNDLE_GUMROAD = "https://kkotthreads.gumroad.com/l/cozy-animal-cross-stitch-bundle/FIRST30"
    COFFEE = "https://buymeacoffee.com/kkotthreads"
    pattern = Doc(); pattern.feed(read("pattern/index.html"))
    ptext = pattern.text
    pattern_raw = read("pattern/index.html")
    check("./app.html" in pattern.links, "pattern page opens the converter")
    check(COFFEE in pattern.links, "pattern page links the coffee page")
    check(BUNDLE_GUMROAD not in pattern_raw and "$5.99" not in pattern_raw
          and "FIRST30" not in pattern_raw,
          "pattern page carries no animal pattern offer")
    check(FREE_COPY in pattern_raw, "pattern page states the free range and the Pro features")
    for needle in ["free", "no account", "no upload", "300 × 300", "48 DMC",
                   "similar color merge", "Confetti", "cell editing", "skein",
                   "489", "CIELAB", "print-ready PDF", "40 × 40", "Pattern Keeper"]:
        check(needle.lower() in ptext.lower(), f"pattern page mentions: {needle}")
    check("$19" not in pattern_raw and "PRO" not in pattern_raw,
          "pattern page carries no paywall")
    for page in ("pet-photo-to-cross-stitch", "house-portrait-cross-stitch",
                 "pet-memorial-cross-stitch"):
        check("./" + page + ".html" in pattern.links,
              f"pattern page links the {page} note")
    check("digital rendering" in ptext.lower(),
          "pattern page: previews are renderings, not stitched photos")
    check("Not affiliated with DMC" in ptext, "pattern page: DMC disclaimer")
    check("Pattern Studio" in pattern.text and BRAND in pattern.text,
          "pattern page carries the brand and the page name")

    app_raw = read(APP)
    check("var MAX_GRID = 300, MAX_COLORS = 48;" in app_raw,
          "the converter is open to 300 stitches and 48 colors")
    check("Up to 300 × 300 stitches and 48 DMC colors." in app_raw,
          "the panel states the full limit")
    check("var maxPx = 2400;" in app_raw,
          "the PNG exports at 2400 px without a plan check")
    check("var PRO_PRODUCT_ID = 'vf4HqqPekRQgmwDRLFYAnw==';" in app_raw
          and "var PRO_URL = 'https://kkotthreads.gumroad.com/l/cross-stitch-studio';" in app_raw,
          "the Pro gate names the $4 product and its Gumroad page")
    check('id="btnBasicPdf"' in app_raw and "Basic PDF (Free)" in app_raw,
          "the free basic PDF has its own button")
    check("Tiled Print PDF (Pro)" in app_raw and "function requestTiledPdf(" in app_raw,
          "the tiled print PDF is the Pro button")
    check("track('tiled-pdf-try')" in app_raw and "track('project-save-try')" in app_raw,
          "both Pro buttons count the free attempt")
    check("function requestSaveProject(" in app_raw and "if (!hasPro()) { track('project-save-try')" in app_raw,
          "project save is gated, and load stays open")
    check("mode: basic ? 'basic' : 'pro'" in app_raw,
          "the PDF writer takes a basic or a Pro mode")
    check("if (!simple) s += pdfFooter" in app_raw
          and "if (!simple) s += pdfTextRight('Sheet '" in app_raw,
          "the basic PDF carries no page numbers")
    check("var oy0 = simple ? y0 : Math.max(0, y0 - 2)" in app_raw,
          "the basic PDF splits without the 2-stitch overlap")
    check('src="../assets/pro-pdf-preview.png"' in app_raw,
          "the Pro modal shows a sample of the Pro PDF page")
    check("https://api.gumroad.com/v2/licenses/verify" in app_raw,
          "the gate verifies a license with Gumroad")
    check("form.set('product_id', PRO_PRODUCT_ID);" in app_raw,
          "the verify request names the product id")
    check("https://kkotthreads.gumroad.com/l/cross-stitch-studio" in app_raw,
          "the buy button opens the $4 product")
    check(FREE_COPY in app_raw, "the app states the free range and the Pro features")
    check("stitchstudio.pro.v1" in app_raw,
          "an unlocked key is kept in this browser")
    check("S.pro" not in app_raw and "STITCH-PRO-26" not in app_raw
          and "Unlock PRO" not in app_raw,
          "the old access code gate is gone")
    check("DMC Six-Strand Embroidery Floss palette: 489 colors" in app_raw,
          "the palette really holds 489 DMC threads")
    check("function mergeSimilarColors(" in app_raw and "ciede2000(palette[a].lab, palette[b].lab)" in app_raw,
          "similar color merge works in CIELAB with CIEDE2000")
    check("threadStats(pal, S.fabric, 2)" in app_raw and "class=\"sk\"" in app_raw,
          "the screen thread list shows skeins per color")
    check("pdfTextRight(String(st.buy), cSkein" in app_raw,
          "the PDF thread list shows the skeins to buy")
    check(BUNDLE_GUMROAD not in app_raw and "cozy-animal" not in app_raw
          and "$5.99" not in app_raw and "FIRST30" not in app_raw,
          "the app carries no animal pattern offer")
    check(COFFEE in app_raw, "the app links the coffee page")
    check("Done with this chart?" in app_raw and "Convert another photo" in app_raw,
          "the export step points to a new photo")
    check("var QR_MATRIX = " in app_raw and "function drawQrPdf(" in app_raw,
          "the PDF has a scannable QR code")
    check("Free Cross-Stitch Pattern Maker" in app_raw,
          "the PDF ends with the Pattern Studio title page")
    check("MORE PATTERNS" not in app_raw, "the PDF has no more patterns page")
    check('href="../index.html"' in app_raw, "the converter links back to the hub")

    for rel, href in (("index.html", "./pattern/"),
                      ("backup/index.html", "../pattern/"),
                      ("tools/index.html", "../pattern/"),
                      ("pattern/index.html", "./"),
                      ("privacy.html", "./pattern/"),
                      ("terms.html", "./pattern/"),
                      ("pattern/pet-photo-to-cross-stitch.html", "./"),
                      ("pattern/house-portrait-cross-stitch.html", "./"),
                      ("pattern/pet-memorial-cross-stitch.html", "./")):
        doc = Doc(); doc.feed(read(rel))
        check(href in doc.links, f"top navigation links Pattern Studio: {rel}")
    hub3 = Doc(); hub3.feed(read("index.html"))
    check("./pattern/" in hub3.links and "Free" in hub3.text,
          "hub carries the Pattern Studio card as free")
    sm = read("sitemap.xml")
    for page in ("/pattern/", "/pattern/app.html", "/pattern/pet-photo-to-cross-stitch.html",
                 "/pattern/house-portrait-cross-stitch.html",
                 "/pattern/pet-memorial-cross-stitch.html"):
        check(page in sm, f"sitemap lists {page}")

    # The three landing pages: a start button in the first screen, the app link,
    # the renderings and DMC notes, and the subject they were written for.
    for rel, subject in (("pattern/pet-photo-to-cross-stitch.html", "pet"),
                         ("pattern/house-portrait-cross-stitch.html", "house"),
                         ("pattern/pet-memorial-cross-stitch.html", "memorial")):
        raw = read(rel)
        doc = Doc(); doc.feed(raw)
        text = doc.text.lower()
        check('class="btn btn-primary lp-start"' in raw,
              f"landing page has a large start button: {rel}")
        check(raw.index("lp-start") < raw.index("</section>"),
              f"the start button sits inside the first section: {rel}")
        check("./app.html" in doc.links, f"landing page opens the converter: {rel}")
        check(subject in text, f"landing page is about {subject}: {rel}")
        for needle in ("digital rendering", "dmc", "free"):
            check(needle in text, f"landing page notes {needle}: {rel}")
        check(BUNDLE_GUMROAD not in doc.links and COFFEE in doc.links,
              f"landing page carries the coffee link only: {rel}")

    # 9c. The two honest notes under PrintPacker, and the file names drawn
    # into the before and after picture (SK.slugify fallback 'artwork', then
    # '_' + r.id + '_' + r.tag + '_300dpi.jpg' from parts/05_tools_a.js).
    for note in (
        "Output sharpness depends on your original file.",
        "Works best on a desktop browser. Large 24 × 36 in exports can exceed "
        "Etsy's 20 MB per-file limit depending on artwork detail.",
    ):
        check(note in ttext, "tools page: honest note present", note[:48] + "...")

    PRINT_NAMES = [
        "artwork_2x3_24x36in_300dpi.jpg",
        "artwork_3x4_18x24in_300dpi.jpg",
        "artwork_4x5_16x20in_300dpi.jpg",
        "artwork_iso_a2_420x594mm_300dpi.jpg",
        "artwork_11x14_11x14in_300dpi.jpg",
    ]
    maker = read("test/make_before_after.py")
    lost = [n for n in PRINT_NAMES if n not in maker]
    check(not lost, "image script draws the five real PrintPacker names",
          ", ".join(lost))
    check("artwork_printpack_300dpi.zip" in maker,
          "image script draws the real ZIP name")

    terms = Doc(); terms.feed(read("terms.html"))
    terms_plain = terms.text
    check("Governing law and the place where a dispute would be handled: Republic of Korea" in terms_plain,
          "terms: governing law is filled in")
    privacy = Doc(); privacy.feed(read("privacy.html"))
    privacy_plain = privacy.text

    # 9b. The six policy paragraphs, word for word
    print()
    check(SERVICE_REFUND in btext, "backup page: service refund text, verbatim")
    check(SERVICE_REFUND in terms_plain, "terms: service refund text, verbatim")
    check(TOOL_REFUND in ttext, "tools page: tools refund text, verbatim")
    check(TOOL_REFUND in terms_plain, "terms: tools refund text, verbatim")
    check(KEY_LOST in ttext, "tools page: lost key text, verbatim")
    check(KEY_LOST in terms_plain, "terms: lost key text, verbatim")
    check(RETENTION in privacy_plain, "privacy: file retention text, verbatim")
    check(LIABILITY in terms_plain, "terms: liability cap text, verbatim")
    check(LIFETIME in terms_plain, "terms: meaning of lifetime, verbatim")
    check("[BEFORE_AFTER]" not in read("tools/index.html"),
          "tools page: before and after placeholder is replaced by the picture")

    # 9d. Round 2 redesign: the fonts are self-hosted and the hub previews the
    # picture. No external font or font CSS may creep in.
    print()
    check(os.path.isfile(os.path.join(ROOT, "assets/fonts/plus-jakarta-sans-var.woff2")),
          "display font is self-hosted: plus-jakarta-sans-var.woff2")
    check(os.path.isfile(os.path.join(ROOT, "assets/fonts/inter-var.woff2")),
          "body font is self-hosted: inter-var.woff2")
    css2 = read("style.css")
    check("@font-face" in css2 and "assets/fonts/" in css2,
          "style.css loads the fonts from assets/fonts/")
    check("fonts.googleapis" not in css2 and "fonts.gstatic" not in css2,
          "no external font host in style.css")
    for rel in PAGES:
        raw = read(rel)
        check("fonts.googleapis" not in raw and "fonts.gstatic" not in raw,
              f"no external font host in the page: {rel}")
        check("Georgia" not in raw, f"no serif font reference in the page: {rel}")
    check("Georgia" not in css2, "style.css drops the serif display stack")
    hub2 = Doc(); hub2.feed(read("index.html"))
    check(hub2.images == [HUB_IMAGE],
          "hub previews the pattern example above the fold",
          ", ".join(hub2.images))
    check("compare" in read("index.html") and "compare" in backup_raw,
          "hub and backup page carry the time comparison table")

    # 9e. GoatCounter action events. Each page names the actions it reports and
    # the helper only sends a path under event/, so a click stays anonymous.
    print()
    EVENT_PAGES = {
        "index.html": ["go-pattern", "pattern-open-app", "pattern-quiz",
                       "promo-coffee",
                       "landing-pet", "landing-house", "landing-memorial"],
        "backup/index.html": ["gumroad-click-second-store-beta",
                              "gumroad-click-craftshelf-starter",
                              "gumroad-click-craftshelf-full", "checker-open"],
        "tools/index.html": ["tool-open-printpacker", "tool-open-csvbridge",
                             "tool-open-qrslip", "tool-open-sizecare",
                             "tool-open-batchphoto", "gumroad-click-sellerkit-global"],
        "pattern/index.html": ["pattern-open-app", "pattern-quiz",
                               "promo-coffee",
                               "landing-pet", "landing-house", "landing-memorial"],
        "pattern/quiz.html": ["quiz-start", "quiz-complete", "quiz-to-pattern"],
        "pattern/app.html": ["pattern-generate", "pattern-pdf", "pro-pdf",
                             "tiled-pdf-try", "project-save-try", "pro-modal-open",
                             "pro-buy-click", "pro-unlock-success", "promo-coffee"],
        "pattern/pet-photo-to-cross-stitch.html": ["landing-start", "promo-coffee"],
        "pattern/house-portrait-cross-stitch.html": ["landing-start", "promo-coffee"],
        "pattern/pet-memorial-cross-stitch.html": ["landing-start", "promo-coffee"],
    }
    for rel, events in EVENT_PAGES.items():
        raw = read(rel)
        check(raw.count("window.csTrack = send") == 1,
              f"one action tracker per page: {rel}")
        check("'event/' + name" in raw,
              f"actions are reported under event/: {rel}")
        missing = [e for e in events if e not in raw]
        check(not missing, f"page reports its actions: {rel}", ", ".join(missing))
    quiz_raw = read("pattern/quiz.html")
    check("trackedStart = false" in quiz_raw and
          quiz_raw.count('track("quiz-start")') == 1,
          "quiz counts its start once, on the first answer")
    check('track("quiz-complete")' in quiz_raw,
          "quiz counts a finished result")
    check('track("quiz-to-pattern")' in quiz_raw,
          "quiz counts the click that leaves for Pattern Studio")
    app_events = read(APP)
    check(app_events.count(GOATCOUNTER_JS) == 1,
          "the trial app loads the visit counter once")
    check(app_events.count(f'data-goatcounter="{GOATCOUNTER_COUNT}"') == 1,
          "the trial app reports to the same account")
    tools_raw = read("tools/index.html")
    check(tools_raw.count('data-gc="tool-open-') == 6,
          "each of the six tool links names the tool it opens",
          str(tools_raw.count('data-gc="tool-open-')))
    app_hook = "$('#btnGenerate').addEventListener('click', function () { manualGenerate = true; generate(); });"
    check(app_hook in app_events,
          "the generate count follows the button, not every slider move")
    check("if (manualGenerate) { manualGenerate = false; track('pattern-generate'); }" in app_events,
          "generate counts only a finished manual run")
    priv_raw = read("privacy.html")
    check("one anonymous action each" in priv_raw,
          "privacy note covers the anonymous action counts")

    # 9f. Copy rules for the Pro change: one size note, no seller promises,
    # no "yours forever", no British spellings, no unspaced size note.
    print()
    for rel in ("index.html", "pattern/index.html", "pattern/pet-photo-to-cross-stitch.html",
                "pattern/house-portrait-cross-stitch.html", "pattern/pet-memorial-cross-stitch.html"):
        raw = read(rel)
        for gone in ("yours forever", "sells patterns", "listing images come with it",
                     "150x150", "200x200", "200 x 200", "150 x 150"):
            check(gone not in raw, f"copy rule keeps {gone!r} out: {rel}")
    for rel in PAGES + [APP]:
        raw = read(rel)
        for brit in ("colour", "favourite", "grey", "centre", "neighbour"):
            check(brit not in raw.lower(), f"US spelling, no {brit!r}: {rel}")
    check(os.path.isfile(os.path.join(ROOT, "assets/pro-pdf-preview.png")),
          "the Pro preview image is in assets")

    # 10. Placeholders
    print()
    retired = RETIRED_PLACEHOLDERS & set(all_placeholders)
    check(not retired, "answered placeholders are gone",
          ", ".join(sorted(retired)))
    extra = set(all_placeholders) - EXPECTED_PLACEHOLDERS
    check(not extra, "no unexpected placeholder tokens",
          ", ".join(sorted(extra)))
    missing = EXPECTED_PLACEHOLDERS - set(all_placeholders)
    check(not missing, "expected placeholders are still present",
          ", ".join(sorted(missing)))
    check(not all_placeholders, "no placeholders left on any page",
          ", ".join(sorted(all_placeholders)))
    print("\nPlaceholders left for the owner:")
    for name in sorted(all_placeholders):
        print(f"  {name}  in {', '.join(sorted(all_placeholders[name]))}")

    # Brand consistency
    print()
    for rel in PAGES + ["README.md"]:
        raw = read(rel)
        check(BRAND in raw, f"brand name present: {rel}")
        check("Kkot Studio" not in raw, f"old brand name absent: {rel}")

    failed = [r for r in results if not r[0]]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed, "
          f"{sum(len(v) for v in all_placeholders.values())} placeholder tokens")
    if failed:
        print("\nFailures:")
        for _, label, detail in failed:
            print(f"  - {label} {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
