#!/usr/bin/env node
/**
 * Build oliyam.com — the public front for the AruviX hardware platform.
 *
 *   node web/tools/extract_catalog.mjs && node web/tools/gen_www.mjs
 *
 * Output: web/dist/www/
 *
 * Copy discipline: nothing here may imply the boards are manufactured or
 * bench-proven. They are designed, rule-checked and fab-packaged — that is a
 * real and interesting claim on its own, and it is the true one.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { renderMarkdown, escapeHtml, toPlainText } from "./lib/markdown.mjs";
import { page, statusBadges, readiness, BRAND } from "./lib/page.mjs";
import { cardBlurb, shortTitle } from "./lib/text.mjs";
import { writeSitemap, writeRobots, writeHeaders, write404 } from "./lib/deploy.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const outRoot = path.join(repoRoot, "web", "dist", "www");
const catalog = JSON.parse(
  fs.readFileSync(path.join(repoRoot, "web", "data", "catalog.json"), "utf8"),
);
const DOCS = BRAND.docsUrl;

const NAV = [
  { id: "catalog", label: "Catalog", href: "{base}catalog/index.html" },
  { id: "platform", label: "Platform", href: "{base}platform/index.html" },
  { id: "status", label: "Status", href: "{base}status/index.html" },
  { id: "about", label: "About", href: "{base}about/index.html" },
  { id: "docs", label: "Docs ↗", href: DOCS },
];
const nav = (base) => NAV.map((n) => ({ ...n, href: n.href.replace("{base}", base) }));

function write(relPath, html) {
  const full = path.join(outRoot, relPath);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, html);
}

function readIfExists(file) {
  try {
    return fs.readFileSync(file, "utf8");
  } catch {
    return null;
  }
}

const t = catalog.totals;

/** One representative board per line for the home-page strip. */
const HERO_BOARDS = [
  "axs-007-sht31",
  "axa-011-rs485",
  "axo-005-lcd1602",
  "axc-003-wifi",
];

/* -------------------------------------------------------------------- home */

function home() {
  const lineCards = catalog.lines
    .map(
      (l) => `<a class="card" href="catalog/index.html#${l.id}">
      <span class="card-code">${l.count} boards</span>
      <h3>${escapeHtml(l.name)}</h3>
      <p>${escapeHtml(l.tagline)}</p>
      <span class="card-foot"><span class="badge muted">${l.fabReady} fab-ready</span></span>
    </a>`,
    )
    .join("");

  const body = `<main>
  <section class="wrap hero">
    <h1>Learn FPGA design by building real hardware.</h1>
    <p class="lede">${escapeHtml(BRAND.product)} is an open hardware platform of
      ${t.modules} PMOD modules — sensors, actuators, displays, radios and lab instruments —
      designed as a graded curriculum. Each module teaches one digital interface, from a
      debounced button up to parallel video capture.</p>
    <div class="hero-actions">
      <a class="btn primary" href="catalog/index.html">Browse the catalog</a>
      <a class="btn ghost" href="${DOCS}/">Read the documentation</a>
    </div>
  </section>

  <section class="wrap">
    <div class="hero-strip">
      ${HERO_BOARDS.map((id) => {
        const b = catalog.boards.find((x) => x.id === id);
        const src = renderFor(id, "");
        if (!b || !src) return "";
        return `<a class="hero-shot" href="${DOCS}/boards/${id}.html">
          <img src="${src}" alt="${escapeHtml(b.code)} PCB render" loading="lazy" width="800" height="600">
          <span>${escapeHtml(b.code)}</span>
        </a>`;
      }).join("")}
    </div>
  </section>

  <section class="wrap">
    <div class="stats">
      <div class="stat"><div class="num">${t.boards}</div><div class="label">Boards designed</div></div>
      <div class="stat"><div class="num">${t.laidOut}</div><div class="label">PCB layouts complete</div></div>
      <div class="stat"><div class="num">${t.fabReady}</div><div class="label">Manufacturing packages</div></div>
      <div class="stat"><div class="num">${t.components}</div><div class="label">Components documented</div></div>
    </div>

    <aside class="callout warn"><p><strong>Where this project actually is:</strong> every board here
      is a completed design that passes electrical rule checks, and most have a manufacturing package
      ready to send to a fab. <strong>None have been manufactured or bench-tested yet.</strong>
      This site documents a design catalog, not a product you can buy today.</p></aside>
  </section>

  <section class="wrap">
    <h2>Module lines and power boards</h2>
    <p class="lede" style="max-width:64ch">Every module is a small PCB that plugs into an FPGA
      board over the standard PMOD connector — so the same catalog works with the AruviX ECP5 board
      or any other PMOD host.</p>
    <div class="grid cols-3" style="margin-top:26px">${lineCards}</div>
  </section>

  <section class="wrap" style="margin-top:70px">
    <h2>Designed to be read, not just built</h2>
    <div class="grid cols-2" style="margin-top:22px">
      <div class="card">
        <h3>Every component is explained</h3>
        <p>Not just a bill of materials. Each part carries the reason it is on that board —
           why this resistor is 390 Ω, what happens if you cut that jumper — pulled straight
           from the schematic source.</p>
      </div>
      <div class="card">
        <h3>Graded from L1 to L5</h3>
        <p>Start with a debounced button and a shift register. Finish with I²S audio, video
           output and a soft CPU driving a display. The catalog is a curriculum with an order.</p>
      </div>
      <div class="card">
        <h3>Open and reproducible</h3>
        <p>Boards are generated by Python scripts against KiCad, then rule-checked and exported
           automatically. The documentation you are reading is generated from those same files.</p>
      </div>
      <div class="card">
        <h3>Honest about status</h3>
        <p>Every board page states exactly how far it has come: schematic, layout, rule checks,
           manufacturing package. Nothing claims to be tested that has not been.</p>
      </div>
    </div>
  </section>

  <section class="wrap" style="margin-top:70px">
    <h2>Start reading</h2>
    <div class="grid cols-3" style="margin-top:22px">
      <a class="card" href="catalog/index.html"><span class="card-code">Catalog</span>
        <h3>All ${t.boards} boards</h3><p>Filter by line, level and readiness.</p></a>
      <a class="card" href="${DOCS}/parts/index.html"><span class="card-code">Reference</span>
        <h3>Parts catalog</h3><p>${t.distinctParts} parts with manufacturer datasheet links.</p></a>
      <a class="card" href="status/index.html"><span class="card-code">Transparency</span>
        <h3>Production status</h3><p>Exactly what is done and what is not.</p></a>
    </div>
  </section>
</main>`;

  return page({
    title: `${BRAND.product} — open FPGA learning hardware`,
    description: `${t.modules} open-source PMOD modules designed as a graded curriculum for learning FPGA design.`,
    body,
    assetBase: "",
    nav: nav(""),
    brandHref: "index.html",
  });
}

/* ----------------------------------------------------------------- catalog */

function catalogPage() {
  const chips = catalog.lines
    .map(
      (l) =>
        `<button class="chip" data-filter-line="${l.id}" aria-pressed="false">${escapeHtml(l.name)} (${l.count})</button>`,
    )
    .join("");

  const levels = [...new Set(catalog.boards.map((b) => b.level).filter(Boolean))].sort();
  const levelChips = levels
    .map((lv) => `<button class="chip" data-filter-level="${lv}" aria-pressed="false">${lv}</button>`)
    .join("");

  const sections = catalog.lines
    .map((line) => {
      const cards = catalog.boards
        .filter((b) => b.line === line.id)
        .map(
          (b) => `<a class="card" href="${DOCS}/boards/${b.id}.html"
        data-line="${b.line}" data-level="${b.level || ""}" data-ready="${readiness(b.status)}"
        data-search="${escapeHtml(`${b.id} ${b.code} ${b.title} ${cardBlurb(b, 140)}`.toLowerCase())}">
        ${
          renderFor(b.id, "../")
            ? `<span class="card-media"><img src="${renderFor(b.id, "../")}" alt="" loading="lazy" width="800" height="600"></span>`
            : `<span class="card-media empty" aria-hidden="true">Layout in progress</span>`
        }
        <span class="card-code">${escapeHtml(b.code || "")}</span>
        <h3>${escapeHtml(shortTitle(b))}</h3>
        <p>${escapeHtml(cardBlurb(b, 140))}</p>
        <span class="card-foot">${b.level ? `<span class="badge level">${escapeHtml(b.level)}</span>` : ""}${statusBadges(b.status)}</span>
      </a>`,
        )
        .join("");
      return `<section class="line-section" data-line-section="${line.id}" id="${line.id}">
      <h2>${escapeHtml(line.name)}</h2>
      <p class="lede" style="max-width:66ch">${escapeHtml(line.tagline)}</p>
      <div class="grid cols-3" style="margin-top:20px">${cards}</div>
    </section>`;
    })
    .join("\n");

  const body = `<main class="wrap" style="padding-top:40px;padding-bottom:60px">
  <h1>Module catalog</h1>
  <p class="lede">${t.boards} boards: ${t.modules} PMOD modules across ${catalog.lines.length - 1}
     lines, plus ${catalog.lines.find((l) => l.id === "power")?.count ?? 0} power boards.
     Every card links to full component-level documentation.</p>

  <div class="filter-bar">
    <input type="search" id="q" placeholder="Search ${t.boards} boards…" aria-label="Search boards">
    ${chips}
  </div>
  <div class="filter-bar" style="margin-top:-6px">
    <span style="color:var(--text-muted);font-size:13.5px">Level:</span>${levelChips}
    <button class="chip" data-filter-ready="fab-ready" aria-pressed="false">Fab-ready only</button>
  </div>
  <p id="count" style="color:var(--text-muted);font-size:14px"></p>

  ${sections}
  <div class="empty-state" id="empty" hidden>No boards match those filters.</div>
</main>`;

  const scripts = `
(function () {
  var q = document.getElementById('q');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card[data-line]'));
  var sections = Array.prototype.slice.call(document.querySelectorAll('.line-section'));
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var lines = new Set(), levels = new Set();
  var readyOnly = false;

  function apply() {
    var term = q.value.trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {
      var visible =
        (!term || card.dataset.search.indexOf(term) !== -1) &&
        (lines.size === 0 || lines.has(card.dataset.line)) &&
        (levels.size === 0 || levels.has(card.dataset.level)) &&
        (!readyOnly || card.dataset.ready === 'fab-ready');
      card.hidden = !visible;
      if (visible) shown++;
    });
    // Hide a line heading entirely when nothing under it survives the filter.
    sections.forEach(function (section) {
      var any = section.querySelector('.card[data-line]:not([hidden])');
      section.hidden = !any;
    });
    count.textContent = shown + ' of ' + cards.length + ' boards';
    empty.hidden = shown !== 0;
  }

  function toggle(set, key, btn) {
    if (set.has(key)) { set.delete(key); btn.setAttribute('aria-pressed', 'false'); }
    else { set.add(key); btn.setAttribute('aria-pressed', 'true'); }
    apply();
  }

  q.addEventListener('input', apply);
  document.querySelectorAll('[data-filter-line]').forEach(function (b) {
    b.addEventListener('click', function () { toggle(lines, b.dataset.filterLine, b); });
  });
  document.querySelectorAll('[data-filter-level]').forEach(function (b) {
    b.addEventListener('click', function () { toggle(levels, b.dataset.filterLevel, b); });
  });
  var rb = document.querySelector('[data-filter-ready]');
  rb.addEventListener('click', function () {
    readyOnly = !readyOnly;
    rb.setAttribute('aria-pressed', String(readyOnly));
    apply();
  });
  apply();
})();`;

  return page({
    title: "Module catalog",
    description: `All ${t.boards} AruviX boards — sensors, actuators, I/O, comms and lab instruments.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "catalog",
    brandHref: "../index.html",
    scripts,
  });
}

/* --------------------------------------------------------------- platform */

function platformPage() {
  const md = readIfExists(path.join(repoRoot, "boards", "README.md"));
  const rendered = md ? renderMarkdown(md) : { html: "" };
  // Repo-relative links mean nothing here; keep the text, drop the link.
  const html = rendered.html.replace(
    /<a href="(?!https?:|#)[^"]*"[^>]*>([\s\S]*?)<\/a>/g,
    "<span>$1</span>",
  );

  const body = `<main class="wrap-narrow" style="padding-top:40px;padding-bottom:60px">
  <h1>The platform</h1>
  <p class="lede">How the ${escapeHtml(BRAND.product)} board catalog is organised, and the
     engineering rules every module follows.</p>
  ${html}
</main>`;

  return page({
    title: "The platform",
    description: `How the ${BRAND.product} hardware platform is organised.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "platform",
    brandHref: "../index.html",
  });
}

/* ----------------------------------------------------------------- status */

function statusPage() {
  const lineRows = catalog.lines
    .map(
      (l) => `<tr><td>${escapeHtml(l.name)}</td>
      <td style="text-align:right">${l.count}</td>
      <td style="text-align:right">${l.laidOut}</td>
      <td style="text-align:right">${l.fabReady}</td>
      <td style="text-align:right">0</td></tr>`,
    )
    .join("");

  const pct = (n) => Math.round((n / t.boards) * 100);

  const body = `<main class="wrap-narrow" style="padding-top:40px;padding-bottom:60px">
  <h1>Production status</h1>
  <p class="lede">This page is generated from build artifacts — rule-check reports and exported
     manufacturing packages — not from anyone's notes. It is deliberately unflattering.</p>

  <div class="stats">
    <div class="stat"><div class="num">${t.boards}</div><div class="label">Boards designed</div></div>
    <div class="stat"><div class="num">${pct(t.laidOut)}%</div><div class="label">PCB laid out</div></div>
    <div class="stat"><div class="num">${pct(t.fabReady)}%</div><div class="label">Fab package ready</div></div>
    <div class="stat"><div class="num">0</div><div class="label">Fabricated</div></div>
  </div>

  <h2>What each stage means</h2>
  <div class="table-wrap"><table><tbody>
    <tr><th style="width:32%">Schematic</th><td>Circuit designed and passing KiCad's electrical rule check.</td></tr>
    <tr><th>PCB layout</th><td>Components placed and tracks routed on a real board outline.</td></tr>
    <tr><th>DRC</th><td>Layout passes the manufacturer's design-rule check with zones refilled.</td></tr>
    <tr><th>Fab package</th><td>Gerbers, drill file, placement and BOM exported — ready to upload to a board house.</td></tr>
    <tr><th>Fabricated</th><td><strong>Not started.</strong> No physical board exists. Every electrical
        value in the documentation is a calculated design-stage figure awaiting first-article measurement.</td></tr>
  </tbody></table></div>

  <h2>By line</h2>
  <div class="table-wrap"><table>
    <thead><tr><th>Line</th><th style="text-align:right">Boards</th><th style="text-align:right">Laid out</th>
      <th style="text-align:right">Fab-ready</th><th style="text-align:right">Built</th></tr></thead>
    <tbody>${lineRows}</tbody>
  </table></div>

  <p style="margin-top:26px"><a class="btn ghost" href="${DOCS}/status.html">Per-board status →</a></p>
</main>`;

  return page({
    title: "Production status",
    description: "Exactly how far each AruviX board has progressed, generated from build artifacts.",
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "status",
    brandHref: "../index.html",
  });
}

/* ------------------------------------------------------------------ about */

function aboutPage() {
  const body = `<main class="wrap-narrow" style="padding-top:40px;padding-bottom:60px">
  <h1>About ${escapeHtml(BRAND.name)}</h1>
  <p class="lede">${escapeHtml(BRAND.name)} publishes ${escapeHtml(BRAND.product)}: an open hardware
     platform for learning FPGA design by building things that do something in the physical world.</p>

  <h2>Why it exists</h2>
  <p>Most FPGA learning stops at simulation and blinking LEDs. The gap between "my testbench passes"
     and "my design drives a real motor over a real bus" is where the interesting engineering lives —
     timing that only matters against a real sensor, protocols that only bite you on a real wire.</p>
  <p>${escapeHtml(BRAND.product)} closes that gap with a graded catalog of small, cheap, plug-in
     modules. Each one isolates a single interface so you can learn it properly before combining it
     with the next.</p>

  <h2>How the boards are made</h2>
  <p>Every board is generated by a Python script that emits KiCad schematics and PCB layouts, then
     verified automatically: electrical rule check on the schematic, design rule check on the layout
     with copper zones refilled, and a manufacturing package exported only if both pass. The
     documentation on this site is generated from those same source files, so it cannot drift from
     what the boards actually are.</p>

  <h2>Current state</h2>
  <aside class="callout warn"><p><strong>Design stage.</strong> ${t.boards} boards are designed,
    ${t.laidOut} are laid out and ${t.fabReady} have manufacturing packages. None have been
    fabricated, assembled or bench-tested. Component values, thresholds and margins in the
    documentation are calculated, not measured.</p></aside>
  <p>The per-board circuit review guides record the design reasoning and set out the bench-test
     procedure each board will go through once first articles exist.</p>

  <h2>Documentation</h2>
  <p>Full component-level documentation lives at
     <a href="${DOCS}/">docs.oliyam.com</a> — every board, every part, and manufacturer datasheet
     links for each component.</p>
</main>`;

  return page({
    title: `About ${BRAND.name}`,
    description: `${BRAND.name} publishes ${BRAND.product}, an open FPGA-learning hardware platform.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "about",
    brandHref: "../index.html",
  });
}

/* -------------------------------------------------------------------- run */

function copyAssets() {
  // Recursive: assets/ now contains a renders/ subdirectory of board images.
  fs.cpSync(path.join(repoRoot, "web", "assets"), path.join(outRoot, "assets"), {
    recursive: true,
  });
}

/** Board render if one has been generated; null otherwise. */
function renderFor(boardId, base) {
  const file = path.join(repoRoot, "web", "assets", "renders", `${boardId}.png`);
  return fs.existsSync(file) ? `${base}assets/renders/${boardId}.png` : null;
}

function main() {
  fs.rmSync(outRoot, { recursive: true, force: true });
  copyAssets();
  write("index.html", home());
  write("catalog/index.html", catalogPage());
  write("platform/index.html", platformPage());
  write("status/index.html", statusPage());
  write("about/index.html", aboutPage());

  // Served from any path, so links must be site-absolute.
  write404(outRoot, { assetBase: "/", nav: nav("/"), homeHref: "/" });
  writeHeaders(outRoot);
  writeRobots(outRoot, BRAND.wwwUrl);
  const urls = writeSitemap(outRoot, BRAND.wwwUrl);
  console.log(
    `Wrote 6 pages to ${path.relative(repoRoot, outRoot)} ` +
      `(sitemap: ${urls} URLs, _headers, robots.txt, 404)`,
  );
}

main();
