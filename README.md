# Amano public website

Static marketing, Terms, Privacy and Support pages for https://getamano.app.
No app source or document data.

Published by GitHub Pages from `main` at the repository root.

## Editing

`build.py` generates the seven localized home pages, `sitemap.xml`,
`robots.txt` and `llms.txt` from its `S` and `STORY` dictionaries, and the
guides from `src/guides/<lang>/<slug>.md`. Privacy, Terms, Support and
`404.html` are edited directly; a new hand-edited page also goes in
`build.py`'s `EXTRAS`, so the sitemap and `llms.txt` list it.

Each sitemap `lastmod` comes from git: today for a page with uncommitted
changes, otherwise the day of the last commit that touched it. Build and commit
on the same day. GitHub Pages publishes the whole repository, so anything
committed here is public.

Pages load nothing from other sites. The fonts (Fraunces and Instrument
Sans, under the SIL Open Font License) are served from `assets/fonts/`; the
privacy page says the site uses no third parties beyond GitHub's hosting, so
never link Google Fonts or any other outside script, style or font again.
## Guides

Each guide is one Markdown file in `src/guides/<lang>/`, published under
that language's hub (`/guides/<slug>/` in English, `/es/guias/<slug>/` in
Spanish; `GUIDE_TEXT` in `build.py` sets the folder), linked from that
language's home page. The header at the top of the file sets the title,
the description, the search it answers, the dates, the "checked" line shown
under the title and the related guides; the comment above `GUIDE_TEXT` in
`build.py` lists the Markdown it understands. A guide's sitemap `lastmod` is
its `updated` date, so change that date when the content changes.

Rules for every guide:

- The first paragraph answers the search, in 50 words or fewer.
- Every claim about Amano is true of the version on the App Store, with the
  app's own button names in that language. Apple's features use Apple's
  names, in bold.
- Official procedures link the official page and say when it was checked.
  A guide never presents itself as official.
- No Amano price numbers, and no price words in titles. Official fees only
  with their source and the date they were checked. Store links carry
  `ct=guide-<lang>`.
- Pictures only from real screens of the current version.

## Tools

A tool is a small job that runs entirely in the browser, such as photos to
one PDF. Its page is `src/tools/<lang>/<slug>.md` (a guide's header plus
`script`, with a `{{tool}}` line where `<slug>.ui.html`, the localized form,
goes), and its code is `assets/tools/<script>.js`, shared by every language.
Tools are published under `/tools/` and `/mx/herramientas/` (`TOOL_TEXT` in
`build.py`).

- A tool never uploads what people pick. Every tool page carries a
  Content-Security-Policy with `connect-src 'none'`, so the browser blocks any
  request its script might make; check-site stops on a tool page without it,
  and on any script from another site.
- No libraries from other sites; if one is ever needed, it is copied into
  `assets/`, like the fonts.
- The "checked" line says where the tool was really tried.

`scripts/check-site.py` runs at the end of every build and stops on a broken
link, a page missing from the sitemap, a guide without its "checked" line or
a related guide, and the other checks listed at its top.

**Do not edit the generated HTML by hand** — the next build overwrites it.
Change the copy in `build.py`, then:

```
python3 build.py
```

and commit both the generator and the regenerated pages.

## App Store links

Acquisition links carry Apple Search Ads campaign attribution built from
`APP_ID` and `PROVIDER_TOKEN`, with a per-locale `ct` (`web-en`, `web-es`, …)
so App Store Connect reports each language page separately. Guides share one
`ct` per language (`guide-es`): a token per guide would fall under App Store
Connect's reporting floor. `llms.txt` uses `web-llms`.

Each tool page has its own tokens, `web-<lang>-<tool>-<placement>` (`TOOL_NUDGE`
in `build.py`), so App Store Connect counts downloads per tool and per place on
the page, and the token tells an es-MX page from an English one even in the US
store. The tools are `photos`, `watermark` and `reminder`, the languages `en`
and `mx`, and the placements:

- `line`: the quiet line above the tool;
- `done`: the App Store badge in the "Done" card that appears with the result;
- `qr`: the QR code beside it on a computer, drawn at build time by `qr.py`;
- `banner`: Safari's Smart App Banner on iPhone (`affiliate-data` in the
  `apple-itunes-app` meta tag).

So twelve per language, from `web-en-photos-line` to `web-mx-reminder-banner`.
Nothing on the page reports back: the token rides in the App Store link.

Safari's Smart App Banner carries a campaign too: the guides' shared
`guide-<lang>` on guides and their hubs, `web-<lang>-alt` on the comparison
pages and their hubs, and the tool's own `…-banner` on tool pages.

The "write a review" link is deliberately **untagged**: it is aimed at people
who already installed, and tagging it would count them as new installs.

## Claims that must match the app

The 7-day trial and one-time lifetime price must match the app's StoreKit
configuration and App Store Connect listing. €7.99 is the Spain price; the app
shows each customer's local price before purchase. The phone scenes follow
the current listing metadata in the app repository at
`docs/localization/app-store-metadata.json`.

## Matte phone images

The site's background is `#F4F6F9` in `build.py`. Render phone stills from the
app's current screenshot captures with `goldie/make-store-shot.py --still`.
Do not use that script's default H.264 video-to-frame export for the website:
it changes the background from `#F4F6F9` to a darker, nonuniform color. The
direct Matte PNG capture preserves the exact background and phone shadow.

For each locale and scene, run the renderer from the app repository with the
same Matte arguments as the existing images:

```sh
python3 goldie/make-store-shot.py --raw RAW.png --headline '.' \
  --out /tmp/amano-phone.png --background '#F4F6F9' --width 1200 --height 1600 \
  --frame-color glacier --device-scale 0.95 --device-offset-y 0 \
  --rotation-x 3 --rotation-y -7 --still
```

Then, from this website repository:

```sh
magick /tmp/amano-phone.png -define webp:lossless=true assets/phones/en/folders.webp
sh scripts/check-phone-background.sh
```

Use each scene's matching output path, rather than the example `en/folders.webp`.
Lossless WebP matters here: lossy encoding can shift the edge pixels by a
point even when the PNG is correct. The check verifies all 56 images against
the current `--paper` color.

Each of the eight home pages has seven scenes: `folders` (the hero),
`signature`, `scan-review`, `share`, `private`, `extraction` and `renewals`.
All but `extraction` were rendered by amano-aso from the 1.7.1 captures of
12 Dec 2026 (Mexico's from the es-MX captures); `extraction` is older, as no
capture of it was made then, and Mexico reuses Spain's. The app has one
Spanish, so Mexico's stills show its Spain-Spanish strings. A still
must never show the plan rows in Settings ("Unlimited · One-time purchase" or
the unlock price), the same rule as the store's shots.
