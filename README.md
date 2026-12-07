# CraftShelf Studio, free cross-stitch pattern studio

A small static site built around one free tool: Pattern Studio turns a photo into a cross-stitch chart with DMC thread matching, similar color merge, skein counts and a print-ready PDF. No account, no payment, and the photo never leaves the browser tab.

Plain HTML, CSS and one self-contained app file. No framework, no build step, no server. The fonts (Plus Jakarta Sans for headings, Inter for body) are self-hosted woff2 files in `assets/fonts/`. The only outside scripts are GoatCounter (`//gc.zgo.at/count.js`, one anonymous visit and action count) and, on the two pages that still carry a Gumroad button, Gumroad's overlay.

```
index.html                          hub: the free converter, the quiz,
                                    subject landing pages, the coffee link
pattern/index.html                  the tool page: features, sizes, the coffee band
pattern/app.html                    the converter itself: 489 DMC colors, 300 x 300, 48 colors,
                                    similar color merge, confetti cleanup, skein list, PNG,
                                    Basic PDF (free) and Pro print PDF, project save
pattern/pet-photo-to-cross-stitch.html
pattern/house-portrait-cross-stitch.html
pattern/pet-memorial-cross-stitch.html
                                    search landing pages, each with a start button above the fold
pattern/quiz.html                   the nine question stitcher quiz
backup/index.html                   the closed setup packages, kept reachable but no longer linked
tools/index.html                    the five browser tools, kept reachable but no longer linked
privacy.html                        files, browser storage, order data
terms.html                          scope, payment, refunds, what lifetime means
style.css                           shared styles for every page
assets/fonts/                       plus-jakarta-sans-var.woff2 and inter-var.woff2
assets/pattern-preview.png          the chart cover and symbol sheet, used on the hub and the tool page
assets/before-after.png             the five print file names, still used on the tools page
test/audit.py                       static checks: sizes, wording, links, required content
test/browser_check.py               Playwright at 1280 px and 390 px, console, layout, screenshots
test/event_check.py                 clicks every tracked link and button, captured offline
test/out/                           screenshots and exported files from the checks
```

## The free model

The converter is free up to 300 x 300 stitches: conversion, editing, the 2400 px PNG, the thread list and the Basic PDF (cover, thread list, 40 x 40 chart sheets split without overlap and no page numbers). Two things take a one-time $4 key for the Gumroad product `cross-stitch-studio`: the Pro print PDF (the same sheets with a shaded 2-stitch overlap, page numbers and a full-chart map page) and the project save file. Load stays free. The key is checked with `https://api.gumroad.com/v2/licenses/verify` (`product_permalink=cross-stitch-studio`) and kept in this browser as `stitchstudio.pro.v1`, so the same browser asks only once. The license modal shows `assets/pro-pdf-preview.png`, a crop of a real Pro chart sheet with its page number and overlap band.

Money sits outside the tool:

- The $4 Pro license on Gumroad (tiled print PDF and project save).
- A $3 coffee through Buy Me a Coffee.
- Both links appear under the export buttons in the app, on the tool page, on the hub and on the landing pages, and on the last page of every generated PDF, next to a QR code for the tool page.

## The PDF

The PDF is built in the browser with no library. `buildPatternPdf(pat, opts)` takes `opts.mode`: `basic` writes a cover, the DMC thread list with stitches, meters and skeins to buy, 40 x 40 chart sheets split without overlap (no page numbers, no map) and the final Pattern Studio page; `pro` adds the overview map, the 2 stitch overlap on every sheet and the page number in the sheet header. Both use a cover with a digital preview, and a final Pattern Studio page with the tool title, a 33 x 33 QR code (version 4, error correction M) drawn as vector squares, the coffee link, the $4 note and the DMC notice. `test/audit.py` checks that the QR matrix and its drawing function are present; the rendered page was decoded with OpenCV during the build.

## Deploy on GitHub Pages

The site uses relative links only (`../style.css`, `./app.html`), so it works at a project address like `https://0227kkot-dev.github.io/craftshelf-studio/` and at a domain root without a change. Never replace them with paths that start with `/`.

1. Push to `0227kkot-dev/craftshelf-studio` on `main`.
2. Settings > Pages > Build and deployment > Source: `Deploy from a branch`, Branch: `main`, folder `/ (root)`.
3. Open the live address and check the hub, `/pattern/`, `/pattern/app.html` and the three landing pages.

## Checks

```bash
cd projects/craftshelf-studio
python3 test/audit.py           # static: size, wording, relative paths, required content
export LD_LIBRARY_PATH=/workspace/.cache/chrome/sysroot/usr/lib/x86_64-linux-gnu
python3 test/browser_check.py   # live pages at 1280 px and 390 px, console, layout
python3 test/event_check.py     # every tracked link and button, captured offline
```

`audit.py` fails on any internal `href` or `src` that starts with `/`, any em dash, middle dot, Korean text or won symbol, any "ai", "bot" or "automation" wording, the banned hype words, a page over 100 KB, or a required element that has gone missing. It also keeps the six policy paragraphs of the closed package pages word for word, and checks that the landing pages carry a start button inside their first section.

## Action counts

GoatCounter counts visits and a small set of actions. Each page has one inline helper that sends `{path: 'event/<name>', event: true}` through `craftshelf.goatcounter.com`, and only when `window.goatcounter.count` exists, so a blocked counter never interrupts a click.

The events are: `go-pattern`, `pattern-open-app`, `pattern-quiz`, `promo-coffee`, `landing-pet`, `landing-house`, `landing-memorial` on the hub; `pattern-open-app`, `pattern-quiz`, `promo-coffee`, `landing-pet`, `landing-house`, `landing-memorial` on the tool page; `landing-start` and `promo-coffee` on each landing page; `quiz-start`, `quiz-complete`, `quiz-to-pattern` in the quiz; `pattern-generate`, `pattern-pdf`, `pro-pdf`, `tiled-pdf-try`, `project-save-try`, `pro-modal-open`, `pro-buy-click`, `pro-unlock-success`, `promo-coffee` in the app; and the older tool and package events on `backup/` and `tools/`.

No cookie and no identifier is added. The GoatCounter site stays private (`Only logged in users`).

## Copy rules

- English only. No Korean, no won symbol.
- No em dash and no middle dot.
- No "ai", "bot" or "automation" wording.
- No hype adjectives and no promise of sales or traffic.
- Thread amounts are estimates, the previews are digital renderings, and Pattern Keeper compatibility is not promised.
- Not affiliated with Etsy, Gumroad, Pinterest or DMC.
- Contact address: `paperkit615@gmail.com`, in the footer of every public page.

## Notes

- `backup/` and `tools/` still describe the closed setup packages and the $19 tools pass. They are no longer linked from the hub or listed in `sitemap.xml`, and their `terms.html` paragraphs are still the owner's original wording. If those pages are ever removed, retire their audit checks at the same time.
- Prices are USD only.
