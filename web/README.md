# Oliyam websites

Two static sites generated from the KiCad board sources in `../boards/`:

| Site | Output | Purpose |
| --- | --- | --- |
| `oliyam.com` | `dist/www/` | Brand and product catalog — introduces the AruviX platform |
| `docs.oliyam.com` | `dist/docs/` | Full technical documentation — every board, every component |

Everything is **dependency-free**. No `npm install`, no `node_modules`, no
external fonts, scripts or images. Node 18+ is the only requirement.

## Build

```sh
web/build.sh          # both sites, then verify every internal link
web/build.sh www      # oliyam.com only
web/build.sh docs     # docs.oliyam.com only
```

The build fails if any internal link is dead, so a broken site cannot ship.

To preview locally:

```sh
cd web/dist/docs && python3 -m http.server 8000
```

## Board renders

```sh
web/tools/render_boards.sh          # render boards whose image is missing or stale
web/tools/render_boards.sh --force  # re-render everything (~3 min for 91 boards)
```

Produces `assets/renders/<board-id>.png` — a 3D product shot per laid-out board,
via `kicad-cli pcb render`, on a transparent background so the same image works
on both the light and dark themes.

**These PNGs are committed to the repo, deliberately.** Cloudflare Pages has
Node but not KiCad, so renders cannot be produced at deploy time. Run this
script locally after changing a layout and commit the result; the site build
itself needs nothing but Node.

Rendering is incremental — a board is skipped when its PNG is newer than its
`.kicad_pcb` — so re-running costs nothing. Boards with no layout simply have no
image, and the sites fall back to a "layout in progress" placeholder.

## How it works

```
boards/**/*.kicad_sch          the source of truth — schematics carry
boards/**/README.md            Description, Datasheet, MPN and Manufacturer
boards/**/CIRCUIT_REVIEW…md    for every component
          │
          ▼
tools/extract_catalog.mjs  →   data/catalog.json
          │
          ├─→ tools/gen_www.mjs   →  dist/www/
          └─→ tools/gen_docs.mjs  →  dist/docs/
```

Component documentation is **extracted, never hand-written**. The board
generators already record why each part exists ("390R holds A-B at 236 mV with
both bus ends terminated"), so the docs cannot drift from the design. Fix the
schematic and rebuild; never edit the generated HTML.

### Files

| Path | Role |
| --- | --- |
| `tools/extract_catalog.mjs` | Parses every `.kicad_sch`, builds `data/catalog.json` |
| `tools/render_boards.sh` | 3D board renders via kicad-cli (run locally, committed) |
| `tools/gen_www.mjs` | Builds oliyam.com |
| `tools/gen_docs.mjs` | Builds docs.oliyam.com |
| `tools/check_links.mjs` | Fails the build on dead internal links |
| `tools/lib/sexpr.mjs` | S-expression reader for KiCad files |
| `tools/lib/markdown.mjs` | Markdown → HTML renderer |
| `tools/lib/page.mjs` | Shared page shell, brand mark, status badges |
| `tools/lib/text.mjs` | Summary/blurb cleanup shared by both sites |
| `tools/lib/deploy.mjs` | Sitemap, robots.txt, `_headers`, 404 |
| `assets/site.css` | The entire design system, light and dark |

## Deploying to Cloudflare Pages

Both sites live in one repo, so create **two Pages projects** pointing at the
same repository with different build settings.

### Project 1 — `oliyam-www`

| Setting | Value |
| --- | --- |
| Build command | `node web/tools/extract_catalog.mjs && node web/tools/gen_www.mjs` |
| Output directory | `web/dist/www` |
| Custom domain | `oliyam.com` (and `www.oliyam.com` redirecting to it) |

### Project 2 — `oliyam-docs`

| Setting | Value |
| --- | --- |
| Build command | `node web/tools/extract_catalog.mjs && node web/tools/gen_docs.mjs` |
| Output directory | `web/dist/docs` |
| Custom domain | `docs.oliyam.com` |

Since DNS for `oliyam.com` is already on Cloudflare, adding each custom domain
in the Pages project creates the required record automatically — no manual DNS
entry and no certificate step.

Both output directories include a `_headers` file that Cloudflare applies
automatically: a strict Content-Security-Policy (safe because the sites load
nothing external), one-year immutable caching for `/assets/*`, and
revalidate-always for HTML so a deploy is visible immediately.

### Notes

- `dist/` and `data/catalog.json` are **not committed** — they are derived, and
  Cloudflare regenerates them on every build.
- Build output is ~27 MB for docs and ~16 MB for www; the board renders in
  `assets/renders/` (16 MB, committed) are copied into both.
- No build-time environment variables or secrets are needed.

## Editorial rule

Nothing on either site may imply the boards have been manufactured or
bench-tested. They have not. Every board is a completed design that passes
electrical and design rule checks, and most have an exported manufacturing
package — that is the true claim, and it is a strong enough one. Electrical
figures in the documentation are calculated, not measured.
