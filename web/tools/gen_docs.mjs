#!/usr/bin/env node
/**
 * Build docs.oliyam.com from web/data/catalog.json plus the Markdown that
 * already lives beside each board.
 *
 *   node web/tools/extract_catalog.mjs && node web/tools/gen_docs.mjs
 *
 * Output: web/dist/docs/ — self-contained static HTML with relative paths.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { renderMarkdown, escapeHtml, toPlainText, inline } from "./lib/markdown.mjs";
import { page, statusBadges, readiness, BRAND } from "./lib/page.mjs";
import { cleanSummary, cardBlurb } from "./lib/text.mjs";
import { writeSitemap, writeRobots, writeHeaders, write404 } from "./lib/deploy.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const outRoot = path.join(repoRoot, "web", "dist", "docs");
const DOCS_ORIGIN = BRAND.docsUrl;
const catalog = JSON.parse(
  fs.readFileSync(path.join(repoRoot, "web", "data", "catalog.json"), "utf8"),
);

const NAV = [
  { id: "boards", label: "Boards", href: "{base}boards/index.html" },
  { id: "parts", label: "Parts", href: "{base}parts/index.html" },
  { id: "pmod", label: "PMOD", href: "{base}pmod.html" },
  { id: "status", label: "Status", href: "{base}status.html" },
  { id: "www", label: "oliyam.com ↗", href: BRAND.wwwUrl },
];

function nav(base) {
  return NAV.map((n) => ({ ...n, href: n.href.replace("{base}", base) }));
}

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

function slugifyPart(part) {
  const raw = part.mpn || `${part.value}-${part.footprint.split(":").pop()}`;
  return (
    raw
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "")
      .slice(0, 80) || "part"
  );
}

/** Placeholder MPNs are recorded honestly rather than rendered as real parts. */
function isPlaceholder(mpn) {
  return /^\s*TBD/i.test(mpn || "");
}

/**
 * Board READMEs link to sibling files in the repo (`../README.md`,
 * `STATUS.md`, KiCad sources). Those paths mean nothing on the web, so map the
 * ones that have a published equivalent and unlink the rest — leaving the label
 * as plain text rather than shipping a 404.
 */
const LINK_MAP = new Map([
  ["STATUS.md", "status.html"],
  ["ROADMAP.md", "reference/roadmap.html"],
  ["BACKLOG.md", "reference/backlog.html"],
  ["REVIEW_FINDINGS.md", "reference/review-findings.html"],
  ["LAYOUT_REVIEW_NOTES.md", "reference/layout-notes.html"],
  ["../README.md", "boards/index.html"],
  ["../../README.md", "reference/platform.html"],
]);

function rewriteRelativeLinks(html, { base = "", boardId = null } = {}) {
  return html.replace(/<a href="([^"]+)"([^>]*)>([\s\S]*?)<\/a>/g, (whole, href, attrs, label) => {
    if (/^(https?:|mailto:|#)/.test(href)) return whole;
    // Note: this only ever runs over markdown-derived HTML, never over the
    // generated navigation, so every relative target here is a repo path.
    // Anything not explicitly mapped below has no published equivalent —
    // including sibling .html artifacts such as qa/report.html.
    const bare = href.split("#")[0].replace(/^\.\//, "");
    if (boardId && bare.endsWith("CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md")) {
      return `<a href="${base}boards/${boardId}-bench.html"${attrs}>${label}</a>`;
    }
    const mapped = LINK_MAP.get(bare);
    if (mapped) return `<a href="${base}${mapped}"${attrs}>${label}</a>`;

    // No published equivalent (KiCad sources, generated reports, sibling
    // READMEs). Keep the text, drop the dead link.
    return `<span class="src-ref" title="${escapeHtml(bare)}">${label}</span>`;
  });
}

const partSlugs = new Map();
for (const part of catalog.parts) {
  let slug = slugifyPart(part);
  let n = 2;
  while ([...partSlugs.values()].includes(slug)) slug = `${slugifyPart(part)}-${n++}`;
  partSlugs.set(part.key, slug);
}

const boardsById = new Map(catalog.boards.map((b) => [b.id, b]));
const lineById = new Map(catalog.lines.map((l) => [l.id, l]));

/* ---------------------------------------------------------------- sidebar */

function sidebar(currentBoardId, base = "../") {
  const sections = catalog.lines
    .map((line) => {
      const items = catalog.boards
        .filter((b) => b.line === line.id)
        .map((b) => {
          const active = b.id === currentBoardId ? ' aria-current="page"' : "";
          const label = b.code || b.id.toUpperCase();
          return `<li><a href="${base}boards/${b.id}.html"${active}>${escapeHtml(label)} <span style="color:var(--text-faint)">${escapeHtml(shortName(b))}</span></a></li>`;
        })
        .join("");
      return `<h3>${escapeHtml(line.name)}</h3><ul>${items}</ul>`;
    })
    .join("");
  return `<aside class="sidebar">
    <h3>Documentation</h3>
    <ul>
      <li><a href="${base}index.html">Overview</a></li>
      <li><a href="${base}boards/index.html">All boards</a></li>
      <li><a href="${base}parts/index.html">Parts catalog</a></li>
      <li><a href="${base}pmod.html">PMOD interface</a></li>
      <li><a href="${base}status.html">Production status</a></li>
    </ul>
    ${sections}
  </aside>`;
}

/** Board title minus the code prefix, for compact nav labels. */
function shortName(board) {
  const t = board.title.replace(/^AX[SAOCL]-\d+\s*[—-]\s*/i, "");
  return t.replace(/\s+PMOD module$/i, "").slice(0, 34);
}

function tocFor(headings) {
  if (!headings.length) return "";
  const items = headings
    .filter((h) => h.level <= 3)
    .map((h) => `<li><a class="lvl-${h.level}" href="#${h.id}">${inline(h.title)}</a></li>`)
    .join("");
  return `<nav class="toc"><h3>On this page</h3><ul>${items}</ul></nav>`;
}

/* ------------------------------------------------------------ board pages */

function componentsTable(board) {
  const rows = board.components
    .map((c) => {
      // The datasheet link rides in the part-number cell: a sixth column pushed
      // the table wide enough that it scrolled out of sight on a laptop.
      const datasheet = c.datasheet
        ? `<br><a href="${escapeHtml(c.datasheet)}" target="_blank" rel="noopener noreferrer" style="font-size:12.5px">Datasheet ↗</a>`
        : "";
      const mpn = isPlaceholder(c.mpn)
        ? `<span class="badge warn">not selected</span>`
        : c.mpn
          ? `<code>${escapeHtml(c.mpn)}</code>`
          : '<span style="color:var(--text-faint)">—</span>';
      const partSlug = partSlugs.get(c.mpn || `${c.value}|${c.footprint}`);
      const valueCell =
        partSlug && !isPlaceholder(c.mpn)
          ? `<a href="../parts/${partSlug}.html">${escapeHtml(c.value)}</a>`
          : escapeHtml(c.value);
      return `<tr>
        <td><code>${escapeHtml(c.ref)}</code></td>
        <td>${valueCell}${c.dnp ? ' <span class="badge muted">DNP</span>' : ""}</td>
        <td>${escapeHtml(c.description || "—")}</td>
        <td>${mpn}${c.manufacturer ? `<br><span style="color:var(--text-muted);font-size:12.5px">${escapeHtml(c.manufacturer)}</span>` : ""}${datasheet}</td>
        <td><code style="font-size:11.5px;white-space:normal">${escapeHtml(c.footprint.split(":").pop() || "—")}</code></td>
      </tr>`;
    })
    .join("");

  return `<div class="table-wrap"><table>
    <thead><tr><th>Ref</th><th>Value</th><th>What it does on this board</th><th>Part number</th><th>Footprint</th></tr></thead>
    <tbody>${rows}</tbody>
  </table></div>`;
}

function boardPage(board, prev, next) {
  const line = lineById.get(board.line);
  const readme = readIfExists(path.join(repoRoot, board.dir, "README.md"));
  const rendered = readme ? renderMarkdown(readme) : { html: "", headings: [] };

  const signals = board.signals.length
    ? `<h2 id="signals">Signals<a class="anchor" href="#signals" aria-label="Link to this section">#</a></h2>
       <p>Net labels used in the schematic, which are also the names the HDL top level should use.</p>
       <p>${board.signals.map((s) => `<code>${escapeHtml(s)}</code>`).join(" ")}</p>`
    : "";

  const guideLink = board.hasGuide
    ? `<a class="btn ghost" href="${board.id}-bench.html">Circuit review &amp; bench-test guide →</a>`
    : "";

  const st = board.status;
  const statusRows = [
    ["Schematic ERC", st.ercErrors === null ? "not run" : st.ercErrors === 0 ? "0 violations" : `${st.ercErrors} errors`],
    ["PCB layout", st.hasLayout ? "complete" : "not started"],
    ["DRC", st.drcViolations === null ? "not run" : st.drcViolations === 0 ? "0 violations" : `${st.drcViolations} violations`],
    ["Fab package", st.fabReady ? `exported (${st.gerbers} gerbers + drill + CPL + BOM)` : "not exported"],
    ["Fabricated", "no — design stage only"],
  ]
    .map(([k, v]) => `<tr><th style="width:38%">${k}</th><td>${escapeHtml(v)}</td></tr>`)
    .join("");

  const placeholders = board.components.filter((c) => isPlaceholder(c.mpn));
  const placeholderNote = placeholders.length
    ? `<aside class="callout warn"><p><strong>Not yet orderable:</strong>
       ${placeholders.length} component${placeholders.length > 1 ? "s have" : " has"} a placeholder part number
       (${placeholders.map((c) => `<code>${escapeHtml(c.ref)}</code>`).join(", ")}).
       A specific manufacturer part must be chosen before this board can be assembled.</p></aside>`
    : "";

  const heads = [
    { level: 2, title: "Components", id: "components" },
    ...(board.signals.length ? [{ level: 2, title: "Signals", id: "signals" }] : []),
    { level: 2, title: "Production status", id: "production-status" },
    ...rendered.headings.filter((h) => h.level === 2),
  ];

  const body = `<div class="docs-layout">
  ${sidebar(board.id)}
  <main class="content board-page">
    <p class="card-code">${escapeHtml(line?.name ?? board.line)}</p>
    <h1>${escapeHtml(board.title)}</h1>
    ${board.summary ? `<p class="lede">${inline(cleanSummary(board.summary))}</p>` : ""}
    <div class="page-meta">
      ${board.level ? `<span class="badge level">Level ${escapeHtml(board.level)}</span>` : ""}
      ${statusBadges(st)}
      <span class="badge muted">${board.components.length} components</span>
    </div>
    ${
      renderFor(board.id, "../")
        ? `<figure class="board-shot">
             <img src="${renderFor(board.id, "../")}" width="800" height="600"
                  alt="3D render of the ${escapeHtml(board.code || board.id)} PCB" loading="lazy">
             <figcaption>Rendered from the PCB layout. No physical board has been manufactured.</figcaption>
           </figure>`
        : ""
    }
    ${guideLink ? `<p>${guideLink}</p>` : ""}
    ${placeholderNote}

    <h2 id="components">Components<a class="anchor" href="#components" aria-label="Link to this section">#</a></h2>
    <p>Every placed component, with the reason it is on the board. Extracted directly
       from the schematic, so this cannot drift from the design.</p>
    ${componentsTable(board)}

    ${signals}

    <h2 id="production-status">Production status<a class="anchor" href="#production-status" aria-label="Link to this section">#</a></h2>
    <div class="table-wrap"><table><tbody>${statusRows}</tbody></table></div>
    <p style="color:var(--text-muted);font-size:14px">Source: <code>${escapeHtml(board.dir)}</code></p>

    ${rendered.html ? `<hr>${rewriteRelativeLinks(rendered.html, { base: "../", boardId: board.id })}` : ""}

    <nav class="pager">
      ${prev ? `<a href="${prev.id}.html"><span class="dir">Previous</span><span class="ttl">${escapeHtml(prev.code || prev.id)}</span></a>` : "<span></span>"}
      ${next ? `<a class="next" href="${next.id}.html"><span class="dir">Next</span><span class="ttl">${escapeHtml(next.code || next.id)}</span></a>` : "<span></span>"}
    </nav>
  </main>
  ${tocFor(heads)}
</div>`;

  return page({
    title: board.title,
    description: toPlainText(board.summary, 180) || `${board.title} — component-level documentation.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "boards",
    brandSub: "Docs",
    brandHref: "../index.html",
  });
}

function benchGuidePage(board) {
  const md = readIfExists(path.join(repoRoot, board.dir, "CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md"));
  if (!md) return null;
  const { html, headings } = renderMarkdown(md);
  const body = `<div class="docs-layout">
  ${sidebar(board.id)}
  <main class="content board-page">
    <p class="card-code"><a href="${board.id}.html">← ${escapeHtml(board.code || board.id)}</a></p>
    <h1>Circuit review &amp; bench-test guide</h1>
    <p class="lede">${escapeHtml(board.title)}</p>
    <div class="page-meta">
      <span class="badge warn">Design-stage — board not yet fabricated</span>
    </div>
    ${rewriteRelativeLinks(html, { base: "../", boardId: board.id })}
  </main>
  ${tocFor(headings)}
</div>`;
  return page({
    title: `${board.code || board.id} bench-test guide`,
    description: `Circuit review and ordered bench-test procedure for ${board.title}.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "boards",
    brandSub: "Docs",
    brandHref: "../index.html",
  });
}

/* ------------------------------------------------------------ index pages */

function boardCard(board) {
  const line = lineById.get(board.line);
  const summary = cardBlurb(board);
  return `<a class="card" href="${board.id}.html"
     data-line="${board.line}" data-ready="${readiness(board.status)}"
     data-search="${escapeHtml(`${board.id} ${board.code} ${board.title} ${summary}`.toLowerCase())}">
    ${
      renderFor(board.id, "../")
        ? `<span class="card-media"><img src="${renderFor(board.id, "../")}" alt="" loading="lazy" width="800" height="600"></span>`
        : `<span class="card-media empty" aria-hidden="true">No layout yet</span>`
    }
    <span class="card-code">${escapeHtml(board.code || line?.name || "")}</span>
    <h3>${escapeHtml(shortNameLong(board))}</h3>
    <p>${escapeHtml(summary || "Documentation generated from the KiCad source.")}</p>
    <span class="card-foot">${board.level ? `<span class="badge level">${escapeHtml(board.level)}</span>` : ""}${statusBadges(board.status)}</span>
  </a>`;
}

function shortNameLong(board) {
  return board.title.replace(/^AX[SAOCL]-\d+\s*[—-]\s*/i, "");
}

function boardsIndex() {
  const chips = catalog.lines
    .map((l) => `<button class="chip" data-filter-line="${l.id}" aria-pressed="false">${escapeHtml(l.name)} (${l.count})</button>`)
    .join("");
  const cards = catalog.boards.map(boardCard).join("\n");

  const body = `<main class="wrap" style="padding-top:36px;padding-bottom:60px">
  <h1>All boards</h1>
  <p class="lede">${catalog.totals.boards} boards — ${catalog.totals.modules} PMOD modules across
     ${catalog.lines.length - 1} lines, plus power boards. Every page is generated from the
     KiCad schematic, so component lists and status cannot drift from the design.</p>

  <div class="filter-bar">
    <input type="search" id="q" placeholder="Search boards by name, code or description…" aria-label="Search boards">
    ${chips}
    <button class="chip" data-filter-ready="fab-ready" aria-pressed="false">Fab-ready only</button>
  </div>
  <p id="count" style="color:var(--text-muted);font-size:14px"></p>
  <div class="grid cols-3" id="results">${cards}</div>
  <div class="empty-state" id="empty" hidden>No boards match those filters.</div>
</main>`;

  const scripts = `
(function () {
  var q = document.getElementById('q');
  var cards = Array.prototype.slice.call(document.querySelectorAll('#results .card'));
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var lineFilters = new Set();
  var readyFilter = null;

  function apply() {
    var term = q.value.trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {
      var okTerm = !term || card.dataset.search.indexOf(term) !== -1;
      var okLine = lineFilters.size === 0 || lineFilters.has(card.dataset.line);
      var okReady = !readyFilter || card.dataset.ready === readyFilter;
      var visible = okTerm && okLine && okReady;
      card.hidden = !visible;
      if (visible) shown++;
    });
    count.textContent = shown + ' of ' + cards.length + ' boards';
    empty.hidden = shown !== 0;
  }

  q.addEventListener('input', apply);
  document.querySelectorAll('[data-filter-line]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var id = btn.dataset.filterLine;
      if (lineFilters.has(id)) { lineFilters.delete(id); btn.setAttribute('aria-pressed', 'false'); }
      else { lineFilters.add(id); btn.setAttribute('aria-pressed', 'true'); }
      apply();
    });
  });
  var readyBtn = document.querySelector('[data-filter-ready]');
  readyBtn.addEventListener('click', function () {
    readyFilter = readyFilter ? null : readyBtn.dataset.filterReady;
    readyBtn.setAttribute('aria-pressed', String(Boolean(readyFilter)));
    apply();
  });
  apply();
})();`;

  return page({
    title: "All boards",
    description: `Component-level documentation for all ${catalog.totals.boards} AruviX boards.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "boards",
    brandSub: "Docs",
    brandHref: "../index.html",
    scripts,
  });
}

function partPage(part, slug) {
  const usage = part.usedOn
    .map((u) => {
      const board = boardsById.get(u.board);
      return `<tr>
        <td><a href="../boards/${u.board}.html">${escapeHtml(board?.code || u.board)}</a></td>
        <td>${escapeHtml(board ? shortNameLong(board) : "")}</td>
        <td>${u.refs.map((r) => `<code>${escapeHtml(r)}</code>`).join(" ")}</td>
      </tr>`;
    })
    .join("");

  const body = `<main class="wrap-narrow" style="padding-top:36px;padding-bottom:60px">
  <p class="card-code"><a href="index.html">← Parts catalog</a></p>
  <h1>${escapeHtml(part.mpn || part.value)}</h1>
  ${part.description ? `<p class="lede">${escapeHtml(part.description)}</p>` : ""}
  ${
    part.usedOn.length > 1
      ? `<p style="color:var(--text-muted);font-size:14px">That description comes from one board.
         A passive of this value does a different job on each design — see the per-board component
         tables below for what it does in each context.</p>`
      : ""
  }
  <div class="page-meta">
    ${part.manufacturer ? `<span class="badge muted">${escapeHtml(part.manufacturer)}</span>` : ""}
    <span class="badge muted">Used on ${part.usedOn.length} board${part.usedOn.length > 1 ? "s" : ""}</span>
    <span class="badge muted">${part.totalQty} placement${part.totalQty > 1 ? "s" : ""}</span>
  </div>

  <div class="table-wrap"><table><tbody>
    <tr><th style="width:34%">Value</th><td><code>${escapeHtml(part.value)}</code></td></tr>
    ${part.mpn ? `<tr><th>Manufacturer part</th><td><code>${escapeHtml(part.mpn)}</code></td></tr>` : ""}
    ${part.manufacturer ? `<tr><th>Manufacturer</th><td>${escapeHtml(part.manufacturer)}</td></tr>` : ""}
    <tr><th>Footprint</th><td><code>${escapeHtml(part.footprint)}</code></td></tr>
    ${part.libId ? `<tr><th>KiCad symbol</th><td><code>${escapeHtml(part.libId)}</code></td></tr>` : ""}
    <tr><th>Datasheet</th><td>${
      part.datasheet
        ? `<a href="${escapeHtml(part.datasheet)}" target="_blank" rel="noopener noreferrer">${escapeHtml(part.datasheet)} ↗</a>`
        : "Not applicable — generic passive or connector"
    }</td></tr>
  </tbody></table></div>

  <h2 id="used-on">Where it is used</h2>
  <div class="table-wrap"><table>
    <thead><tr><th>Board</th><th>Name</th><th>References</th></tr></thead>
    <tbody>${usage}</tbody>
  </table></div>
</main>`;

  return page({
    title: part.mpn || part.value,
    description: part.description || `${part.mpn || part.value} — used on ${part.usedOn.length} AruviX boards.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "parts",
    brandSub: "Docs",
    brandHref: "../index.html",
  });
}

function partsIndex() {
  const rows = catalog.parts
    .map((part) => {
      const slug = partSlugs.get(part.key);
      const name = part.mpn || part.value;
      const placeholder = isPlaceholder(part.mpn);
      return `<tr data-search="${escapeHtml(`${name} ${part.value} ${part.description} ${part.manufacturer}`.toLowerCase())}">
        <td>${placeholder ? escapeHtml(part.value) : `<a href="${slug}.html">${escapeHtml(name)}</a>`}</td>
        <td>${escapeHtml(part.manufacturer || "—")}</td>
        <td>${escapeHtml(part.description || "—")}</td>
        <td style="text-align:right">${part.usedOn.length}</td>
        <td>${
          part.datasheet
            ? `<a href="${escapeHtml(part.datasheet)}" target="_blank" rel="noopener noreferrer">↗</a>`
            : placeholder
              ? '<span class="badge warn">TBD</span>'
              : "—"
        }</td>
      </tr>`;
    })
    .join("");

  const body = `<main class="wrap" style="padding-top:36px;padding-bottom:60px">
  <h1>Parts catalog</h1>
  <p class="lede">${catalog.totals.distinctParts} distinct parts across ${catalog.totals.components}
     placements. ${catalog.totals.withDatasheet} carry a manufacturer datasheet link; the remainder are
     generic passives and connectors.</p>
  <div class="filter-bar">
    <input type="search" id="q" placeholder="Search parts by number, manufacturer or function…" aria-label="Search parts">
  </div>
  <p id="count" style="color:var(--text-muted);font-size:14px"></p>
  <div class="table-wrap"><table>
    <thead><tr><th>Part</th><th>Manufacturer</th><th>Example use</th><th style="text-align:right">Boards</th><th>Datasheet</th></tr></thead>
    <tbody id="rows">${rows}</tbody>
  </table></div>
</main>`;

  const scripts = `
(function () {
  var q = document.getElementById('q');
  var rows = Array.prototype.slice.call(document.querySelectorAll('#rows tr'));
  var count = document.getElementById('count');
  function apply() {
    var term = q.value.trim().toLowerCase();
    var shown = 0;
    rows.forEach(function (row) {
      var visible = !term || row.dataset.search.indexOf(term) !== -1;
      row.hidden = !visible;
      if (visible) shown++;
    });
    count.textContent = shown + ' of ' + rows.length + ' parts';
  }
  q.addEventListener('input', apply);
  apply();
})();`;

  return page({
    title: "Parts catalog",
    description: `Every component used across the AruviX board catalog, with datasheet links.`,
    body,
    assetBase: "../",
    nav: nav("../"),
    navCurrent: "parts",
    brandSub: "Docs",
    brandHref: "../index.html",
    scripts,
  });
}

/* ------------------------------------------------------- standalone pages */

function markdownPage(opts) {
  const md = readIfExists(opts.source);
  if (!md) return null;
  const { html, headings } = renderMarkdown(md);
  const body = `<div class="docs-layout">
  ${opts.withSidebar === false ? "<div></div>" : sidebar(null, opts.assetBase ?? "")}
  <main class="content">
    <h1>${escapeHtml(opts.title)}</h1>
    ${opts.lede ? `<p class="lede">${escapeHtml(opts.lede)}</p>` : ""}
    ${opts.note ?? ""}
    ${rewriteRelativeLinks(html, { base: opts.assetBase ?? "" })}
  </main>
  ${tocFor(headings)}
</div>`;
  return page({
    title: opts.title,
    description: opts.description || toPlainText(md, 180),
    body,
    assetBase: opts.assetBase ?? "",
    nav: nav(opts.assetBase ?? ""),
    navCurrent: opts.navCurrent,
    brandSub: "Docs",
    brandHref: `${opts.assetBase ?? ""}index.html`,
  });
}

function statusPage() {
  const t = catalog.totals;
  const lineRows = catalog.lines
    .map(
      (l) => `<tr>
      <td>${escapeHtml(l.name)}</td>
      <td style="text-align:right">${l.count}</td>
      <td style="text-align:right">${l.laidOut}</td>
      <td style="text-align:right">${l.fabReady}</td>
    </tr>`,
    )
    .join("");

  const boardRows = catalog.boards
    .map((b) => {
      const st = b.status;
      const cell = (ok, warn, text) =>
        `<td><span class="badge ${ok ? "ok" : warn ? "warn" : "muted"}">${text}</span></td>`;
      return `<tr>
        <td><a href="boards/${b.id}.html">${escapeHtml(b.code || b.id)}</a></td>
        <td>${escapeHtml(shortNameLong(b))}</td>
        ${cell(st.ercErrors === 0, st.ercErrors > 0, st.ercErrors === null ? "—" : st.ercErrors === 0 ? "clean" : `${st.ercErrors}`)}
        ${cell(st.hasLayout, false, st.hasLayout ? "done" : "—")}
        ${cell(st.drcViolations === 0 && st.hasLayout, st.drcViolations > 0, st.drcViolations === null ? "—" : st.drcViolations === 0 ? "clean" : `${st.drcViolations}`)}
        ${cell(st.fabReady, false, st.fabReady ? "ready" : "—")}
      </tr>`;
    })
    .join("");

  const body = `<main class="wrap" style="padding-top:36px;padding-bottom:60px">
  <h1>Production status</h1>
  <p class="lede">Generated from build artifacts — ERC and DRC reports and exported fab packages —
     not from README claims.</p>

  <aside class="callout warn"><p><strong>Important:</strong> "fab-ready" means the design passes
    electrical rule checks and a manufacturing package has been exported. <strong>No board in this
    catalog has been fabricated, assembled or bench-tested.</strong> Every electrical figure in these
    docs is a design-stage calculation awaiting first-article validation.</p></aside>

  <div class="stats">
    <div class="stat"><div class="num">${t.modules}</div><div class="label">PMOD modules</div></div>
    <div class="stat"><div class="num">${t.laidOut}</div><div class="label">PCB laid out</div></div>
    <div class="stat"><div class="num">${t.fabReady}</div><div class="label">Fab package exported</div></div>
    <div class="stat"><div class="num">0</div><div class="label">Fabricated</div></div>
  </div>

  <h2 id="by-line">By line</h2>
  <div class="table-wrap"><table>
    <thead><tr><th>Line</th><th style="text-align:right">Boards</th><th style="text-align:right">Laid out</th><th style="text-align:right">Fab-ready</th></tr></thead>
    <tbody>${lineRows}</tbody>
  </table></div>

  <h2 id="by-board">By board</h2>
  <div class="table-wrap"><table>
    <thead><tr><th>Code</th><th>Board</th><th>ERC</th><th>PCB</th><th>DRC</th><th>Fab</th></tr></thead>
    <tbody>${boardRows}</tbody>
  </table></div>
</main>`;

  return page({
    title: "Production status",
    description: "Live pipeline status for every AruviX board, derived from build artifacts.",
    body,
    assetBase: "",
    nav: nav(""),
    navCurrent: "status",
    brandSub: "Docs",
    brandHref: "index.html",
  });
}

function docsHome() {
  const t = catalog.totals;
  const lineCards = catalog.lines
    .map(
      (l) => `<a class="card" href="boards/index.html">
      <span class="card-code">${l.count} boards</span>
      <h3>${escapeHtml(l.name)}</h3>
      <p>${escapeHtml(l.tagline)}</p>
      <span class="card-foot"><span class="badge muted">${l.fabReady} fab-ready</span></span>
    </a>`,
    )
    .join("");

  const body = `<main class="wrap" style="padding-top:44px;padding-bottom:60px">
  <h1>${escapeHtml(BRAND.product)} documentation</h1>
  <p class="lede">Component-level reference for every board in the ${escapeHtml(BRAND.product)} FPGA-learning
     platform. Generated directly from the KiCad schematics, so what you read here is what the
     design actually contains.</p>

  <div class="stats">
    <div class="stat"><div class="num">${t.boards}</div><div class="label">Boards documented</div></div>
    <div class="stat"><div class="num">${t.components}</div><div class="label">Components explained</div></div>
    <div class="stat"><div class="num">${t.distinctParts}</div><div class="label">Distinct parts</div></div>
    <div class="stat"><div class="num">${t.withDatasheet}</div><div class="label">Datasheet links</div></div>
  </div>

  <h2 id="start">Start here</h2>
  <div class="grid cols-3">
    <a class="card" href="boards/index.html"><span class="card-code">Reference</span><h3>All boards</h3>
      <p>Every board, its components, and why each part is there.</p>
      <span class="card-foot"><span class="badge level">Browse →</span></span></a>
    <a class="card" href="parts/index.html"><span class="card-code">Reference</span><h3>Parts catalog</h3>
      <p>Every part across the catalog with manufacturer datasheet links.</p>
      <span class="card-foot"><span class="badge level">Browse →</span></span></a>
    <a class="card" href="pmod.html"><span class="card-code">Interface</span><h3>PMOD spec notes</h3>
      <p>The connector contract every module in the catalog obeys.</p>
      <span class="card-foot"><span class="badge level">Read →</span></span></a>
  </div>

  <h2 id="lines">Module lines</h2>
  <div class="grid cols-3">${lineCards}</div>
</main>`;

  return page({
    title: "Documentation",
    description: `Component-level documentation for the ${BRAND.product} FPGA-learning hardware platform.`,
    body,
    assetBase: "",
    nav: nav(""),
    brandSub: "Docs",
    brandHref: "index.html",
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

  let count = 0;
  write("index.html", docsHome());
  write("boards/index.html", boardsIndex());
  write("status.html", statusPage());
  count += 3;

  catalog.boards.forEach((board, i) => {
    const prev = catalog.boards[i - 1];
    const next = catalog.boards[i + 1];
    write(`boards/${board.id}.html`, boardPage(board, prev, next));
    count++;
    const guide = benchGuidePage(board);
    if (guide) {
      write(`boards/${board.id}-bench.html`, guide);
      count++;
    }
  });

  write("parts/index.html", partsIndex());
  count++;
  for (const part of catalog.parts) {
    if (isPlaceholder(part.mpn)) continue;
    write(`parts/${partSlugs.get(part.key)}.html`, partPage(part, partSlugs.get(part.key)));
    count++;
  }

  const pmod = markdownPage({
    source: path.join(repoRoot, "boards", "pmod-common", "PMOD-SPEC-NOTES.md"),
    title: "PMOD interface",
    lede: "The connector contract every module in the catalog obeys.",
    navCurrent: "pmod",
  });
  if (pmod) {
    write("pmod.html", pmod);
    count++;
  }

  const reference = [
    ["reference/roadmap.html", "ROADMAP.md", "Roadmap"],
    ["reference/review-findings.html", "REVIEW_FINDINGS.md", "Design-review findings"],
    ["reference/backlog.html", "BACKLOG.md", "Backlog"],
    ["reference/layout-notes.html", "LAYOUT_REVIEW_NOTES.md", "Layout review notes"],
    ["reference/platform.html", "README.md", "Board platform overview"],
  ];
  for (const [out, file, title] of reference) {
    const html = markdownPage({
      source: path.join(repoRoot, "boards", file),
      title,
      assetBase: "../",
      withSidebar: false,
    });
    if (html) {
      write(out, html);
      count++;
    }
  }

  // A 404 is served from any path, so its asset and nav links must be
  // site-absolute rather than relative to the output root.
  write404(outRoot, {
    assetBase: "/",
    nav: nav("/"),
    brandSub: "Docs",
    homeHref: "/",
  });
  writeHeaders(outRoot);
  writeRobots(outRoot, DOCS_ORIGIN);
  const urls = writeSitemap(outRoot, DOCS_ORIGIN);
  count++;

  console.log(
    `Wrote ${count} pages to ${path.relative(repoRoot, outRoot)} ` +
      `(sitemap: ${urls} URLs, _headers, robots.txt, 404)`,
  );
}

main();
