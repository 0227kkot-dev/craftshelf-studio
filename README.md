# CraftShelf Studio, hub site

A small static site for an Etsy pattern seller audience: a second storefront set up for you (`/backup/`) and five browser tools for listing day (`/tools/`).

Plain HTML and CSS. No framework, no build step, no server, no analytics. The only external script is Gumroad's checkout overlay on the two pages with live buy buttons. The two fonts (Plus Jakarta Sans for headings, Inter for body) are self-hosted woff2 files in `assets/fonts/`, so there is no external font request either.

```
index.html            hub: hero with the before and after preview, stat band,
                      self vs done-for-you choice, time table, scan cards, checker
backup/index.html     time table, packages, scope table, process, FAQ
tools/index.html      PrintPacker hero with the picture, four more tools, the $19 pass
privacy.html          what happens to files, browser storage, order data
terms.html            scope, payment, key, refunds, what lifetime means
style.css             shared styles for every page, self-hosted fonts
assets/fonts/         plus-jakarta-sans-var.woff2 and inter-var.woff2, latin subset,
                      downloaded from Google Fonts on 3 December 2026
assets/before-after.png  the before and after picture, now on the hub hero and the tools page
assets/craftshelf-starter-cover.png  Gumroad cover, Starter, 1280x720
assets/craftshelf-full-cover.png     Gumroad cover, Full, 1280x720
assets/craftshelf-starter-thumb.png  Gumroad thumbnail, 600x600
assets/craftshelf-full-thumb.png     Gumroad thumbnail, 600x600
README.md             this file
test/audit.py         static checks: sizes, wording, links, required specs
test/make_before_after.py  redraws assets/before-after.png with Pillow
test/make_covers.py        redraws the four Gumroad cover and thumbnail images
test/make_welcome_pdfs.py  redraws the two welcome PDFs in delivery/
delivery/                  the welcome PDFs uploaded to Gumroad, not published on Pages
test/browser_check.py Playwright checks at 1280 px and 390 px, plus screenshots
test/event_check.py   Playwright check that clicks every tracked link and button
                      and records what GoatCounter would send; the endpoint is
                      intercepted, so nothing reaches the live account
```

## Deploy on GitHub Pages

The site uses relative links only (`../style.css`, `./backup/`, `../index.html`), so it works at a project address like `https://<user>.github.io/craftshelf-studio/` and at a domain root without a single change. Never replace them with paths that start with `/`.

1. Create a new public repository named `craftshelf-studio`. Do not touch `second-store-kit` or `sellerkit-global`.
2. Upload the contents of this folder to the root of the new repository, keeping the `backup/` and `tools/` folders. With the GitHub CLI:

   ```bash
   cd projects/craftshelf-studio
   gh repo create craftshelf-studio --public --source=. --remote=origin --push
   ```

   Or with git:

   ```bash
   cd projects/craftshelf-studio
   git init
   git add .
   git commit -m "CraftShelf Studio hub site"
   git branch -M main
   git remote add origin git@github.com:0227kkot-dev/craftshelf-studio.git
   git push -u origin main
   ```

3. In the repository: Settings > Pages > Build and deployment > Source: `Deploy from a branch`, Branch: `main`, folder `/ (root)`. Save.
4. Wait for the first build (usually under two minutes), then open `https://0227kkot-dev.github.io/craftshelf-studio/`.
5. Check each page from the live address: hub, `/backup/`, `/tools/`, `/privacy.html`, `/terms.html`. The relative links are the part that a project subpath breaks, so open every page at least once.
6. After the first deploy, add the live address as `og:url` on each page if you want link previews to carry it. It is left out on purpose until the address exists.
7. Contact address is live: `paperkit615@gmail.com`, wrapped in `mailto:` in the footer of all five HTML files and in the body of `privacy.html` and `terms.html`. Change it in those files and in this README if the address ever moves.

## Live links and placeholders

| Item | Where | State |
|---|---|---|
| Beta setup, $99 | `backup/index.html` | Live: `https://kkotthreads.gumroad.com/l/second-store-beta` |
| Starter, $149 | `backup/index.html` | Live: `https://kkotthreads.gumroad.com/l/craftshelf-starter` |
| Full, $349 | `backup/index.html` | Live: `https://kkotthreads.gumroad.com/l/craftshelf-full` |
| Tools pass, $19 | `tools/index.html` | Live: `https://kkotthreads.gumroad.com/l/sellerkit-global` |
| Tools, free trial | `tools/index.html` | Live: `https://0227kkot-dev.github.io/sellerkit-global/` |
| Free checker | hub, `backup/` | Live: `https://0227kkot-dev.github.io/second-store-kit/checker.html` |
| Refund policy | `terms.html`, `backup/`, `tools/` | Written by the owner, same wording on all three |
| Contact address | footer of all five pages, privacy, terms | Live: `mailto:paperkit615@gmail.com` |
| Store build video | `backup/index.html` | No video. The block is replaced by a line about the preview link and the walkthrough |
| Before and after | `index.html`, `tools/index.html` | `assets/before-after.png` on the hub, `../assets/before-after.png` on the tools page, 1000x640, the five real PrintPacker file names |
| Key reissue, file retention, lifetime, liability cap | `terms.html`, `privacy.html`, `tools/` | Written by the owner |
| Governing law | `terms.html` section 9 | Filled: Republic of Korea |

Nothing on the site quotes a testimonial, a sales figure or a traffic number. None were invented.

The six policy paragraphs (service refunds, tools refunds, lost key, file retention, liability cap, and what lifetime means) are the owner's own wording. `audit.py` holds them word for word and fails if a page drifts from them.

The live links and the four Gumroad product pages were checked on 3 December 2026 and all answered 200. The $99 beta button was also opened in a browser: Gumroad's overlay loads the published product, "Etsy Safety Net: Second Store + Pinterest Setup (Beta)". Its cover art still shows the old KkotThreads Studio name, so the cover and the product copy may need a pass before traffic arrives.

The $149 Starter and $349 Full products were created on 3 December 2026 in the same Gumroad account, with their own covers and thumbnails, a one-page welcome PDF in the Content tab, 30-day refunds, and `paperkit615@gmail.com` as the only contact. Both are published.

## Changing the studio name

The name appears as `CraftShelf Studio` in page titles, meta tags, the brand mark in every header and footer, body copy, and this README. To rename it everywhere:

```bash
cd projects/craftshelf-studio
grep -rl "CraftShelf Studio" --include="*.html" . | xargs sed -i 's/CraftShelf Studio/New Name Studio/g'
grep -rl "CraftShelf</b> Studio" --include="*.html" . | xargs sed -i 's/CraftShelf<\/b> Studio/New Name<\/b> Studio/g'
```

The second line covers the two-part wordmark (`<b>CraftShelf</b> Studio`). The `--include` keeps this README out of the replacement, so edit the name here by hand afterwards. Then re-run the checks.

## Checks

```bash
cd projects/craftshelf-studio
python3 test/audit.py           # static: size, wording, relative paths, required content
export LD_LIBRARY_PATH=/workspace/.cache/chrome/sysroot/usr/lib/x86_64-linux-gnu
python3 test/browser_check.py   # live pages at 1280 px and 390 px, console, layout
python3 test/event_check.py     # every tracked link and button, captured offline
```

`audit.py` fails on any internal `href` or `src` that starts with `/`, any em dash, any Korean text or won symbol, the banned hype words, a page over 100 KB, or a required element that has gone missing. It also keeps the six policy paragraphs word for word, and checks that `assets/before-after.png` is the only image, is 1000x640 or 1200x720, and stays under 100 KB. It lists the remaining `[...]` placeholders rather than failing on them, because they are deliberate.

To redraw the picture after a colour or copy change: `python3 test/make_before_after.py`.

`browser_check.py` opens all five pages at desktop and mobile width, collects console errors and failed requests, checks for sideways scrolling and for text that runs outside its container, and writes screenshots to `test/out/`. The full-page desktop shots of the hub, backup and tools pages also land in `/workspace/downloads/` as `craftshelf-v2-hub.png`, `craftshelf-v2-backup.png` and `craftshelf-v2-tools.png`.

## Action counts

GoatCounter counts visits and, from 3 December 2026, a small set of actions. Each page has one inline helper that sends `{path: 'event/<name>', event: true}` through the same `craftshelf.goatcounter.com` account, and only when `window.goatcounter.count` exists, so a blocked or offline counter never interrupts a click. Clicks made before the counter script finishes are queued and flushed on load, on `pagehide` and on a short timer.

The events are: `go-tools`, `go-backup`, `go-pattern`, `checker-open` on the hub; `gumroad-click-second-store-beta`, `gumroad-click-craftshelf-starter`, `gumroad-click-craftshelf-full` on the packages page; `tool-open-printpacker`, `tool-open-csvbridge`, `tool-open-qrslip`, `tool-open-sizecare`, `tool-open-batchphoto` and `gumroad-click-sellerkit-global` on the tools page; `pattern-open-app`, `pattern-quiz` and `gumroad-pattern-pro` on the Pattern Studio page; `quiz-start`, `quiz-complete` and `quiz-to-pattern` in the quiz; `pattern-generate`, `pattern-pdf`, `pattern-pro-click` and `gumroad-pattern-pro` in the trial app.

No cookie and no identifier is added: an event is stored exactly like a page total, so the site still sets no cookies and stores no IP addresses. The privacy page says this in its own words. The checker itself runs on the separate `second-store-kit` site, so this repository can only count the clicks that leave for it (`checker-open`).

The GoatCounter site stays private (`Only logged in users`), so the dashboard and the event names are not public.

## Round 2 redesign notes

The first round used Georgia for headings and a plain system stack for body text. The second round moves to Plus Jakarta Sans (headings) and Inter (body), both loaded from `assets/fonts/` with `@font-face`, so the audit's no-external-script rule still holds. The hub gained an above-the-fold result preview (the before and after picture), a stat band, a self serve versus done-for-you choice, and a time comparison table; the backup page gained the same comparison table with per-package columns. Fear-led copy about Etsy trouble was softened into a second channel and asset ownership framing. The free trial limits, the prices, the Gumroad links, the six policy paragraphs and the contact address did not change.

## Notes

- Prices are USD only. Do not add a won price or a Korean version.
- Copy rule for future edits: no em dash, no hype adjectives, no promise of sales or traffic, no Etsy buyer being sent anywhere.
- The Etsy safe claim depends on the work happening outside Etsy. Keep the wording on `/backup/` about no edits, no messages and no external links inside Etsy.
