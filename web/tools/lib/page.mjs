/**
 * Shared HTML page shell for both oliyam.com and docs.oliyam.com.
 *
 * Everything is emitted as static HTML with relative asset paths, so the build
 * output works from a CDN, a plain file server, or file:// during review.
 */

import { escapeHtml } from "./markdown.mjs";

export const BRAND = {
  name: "Oliyam",
  product: "AruviX",
  docsUrl: "https://docs.oliyam.com",
  wwwUrl: "https://oliyam.com",
};

/** Inline brand mark: an aperture throwing light, echoing the name. */
export function brandMark(size = 26) {
  return `<svg class="mark" width="${size}" height="${size}" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
  <circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" stroke-width="2" opacity=".28"/>
  <circle cx="16" cy="16" r="5.5" fill="currentColor"/>
  <g stroke="currentColor" stroke-width="2" stroke-linecap="round">
    <path d="M16 1.6v5"/><path d="M16 25.4v5"/>
    <path d="M1.6 16h5"/><path d="M25.4 16h5"/>
    <path d="M5.8 5.8l3.5 3.5" opacity=".55"/><path d="M22.7 22.7l3.5 3.5" opacity=".55"/>
    <path d="M26.2 5.8l-3.5 3.5" opacity=".55"/><path d="M9.3 22.7l-3.5 3.5" opacity=".55"/>
  </g>
</svg>`;
}

function navLinks(links, current) {
  return links
    .map((link) => {
      const active = link.id && link.id === current ? ' aria-current="page"' : "";
      return `<a href="${link.href}"${active}>${escapeHtml(link.label)}</a>`;
    })
    .join("\n        ");
}

/**
 * @param {object} o
 * @param {string} o.title           document title (without the brand suffix)
 * @param {string} [o.description]   meta description
 * @param {string} o.body            page body HTML
 * @param {string} [o.assetBase]     relative prefix to the asset root, e.g. "../"
 * @param {Array}  [o.nav]           header nav links
 * @param {string} [o.navCurrent]    id of the active nav link
 * @param {string} [o.brandSub]      small text after the wordmark, e.g. "Docs"
 * @param {string} [o.brandHref]     where the wordmark links
 * @param {string} [o.bodyClass]
 * @param {string} [o.headExtra]
 * @param {string} [o.scripts]       inline JS appended before </body>
 * @param {boolean}[o.footer=true]
 */
export function page(o) {
  const base = o.assetBase ?? "";
  const desc = o.description
    ? `\n  <meta name="description" content="${escapeHtml(o.description)}">`
    : "";
  const nav = o.nav?.length
    ? `\n      <nav class="site-nav" id="site-nav">\n        ${navLinks(o.nav, o.navCurrent)}\n      </nav>` +
      `\n      <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>`
    : "";

  const footer =
    o.footer === false
      ? ""
      : `
<footer class="site-footer">
  <div class="wrap">
    <div class="cols">
      <div>
        <h4>${escapeHtml(BRAND.product)}</h4>
        <ul>
          <li><a href="${BRAND.wwwUrl}/catalog/">Module catalog</a></li>
          <li><a href="${BRAND.wwwUrl}/platform/">The platform</a></li>
          <li><a href="${BRAND.wwwUrl}/status/">Production status</a></li>
        </ul>
      </div>
      <div>
        <h4>Documentation</h4>
        <ul>
          <li><a href="${BRAND.docsUrl}/">Docs home</a></li>
          <li><a href="${BRAND.docsUrl}/boards/">All boards</a></li>
          <li><a href="${BRAND.docsUrl}/parts/">Parts catalog</a></li>
          <li><a href="${BRAND.docsUrl}/pmod/">PMOD interface</a></li>
        </ul>
      </div>
      <div>
        <h4>Project</h4>
        <ul>
          <li><a href="${BRAND.wwwUrl}/about/">About ${escapeHtml(BRAND.name)}</a></li>
        </ul>
      </div>
    </div>
    <p class="footer-note">
      ${escapeHtml(BRAND.product)} is an open FPGA-learning hardware platform.
      Boards are documented from their KiCad sources; none have been fabricated or
      bench-validated yet, so treat every figure here as a design-stage value.
      Datasheet links point to the manufacturers' own documents.
    </p>
  </div>
</footer>`;

  const scripts = o.scripts ? `\n<script>\n${o.scripts}\n</script>` : "";

  // Progressive enhancement only: the mobile menu toggle. The site is fully
  // usable with JavaScript disabled.
  const navScript = o.nav?.length
    ? `
<script>
(function () {
  var btn = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (!btn || !nav) return;
  btn.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', String(open));
  });
})();
</script>`
    : "";

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(o.title)} · ${escapeHtml(BRAND.name)}</title>${desc}
  <link rel="stylesheet" href="${base}assets/site.css">
  <link rel="icon" href="${base}assets/favicon.svg" type="image/svg+xml">
  <meta name="color-scheme" content="light dark">
  <meta property="og:title" content="${escapeHtml(o.title)}">
  <meta property="og:site_name" content="${escapeHtml(BRAND.name)}">${
    o.description ? `\n  <meta property="og:description" content="${escapeHtml(o.description)}">` : ""
  }
  <meta property="og:type" content="website">${o.headExtra ? `\n  ${o.headExtra}` : ""}
</head>
<body${o.bodyClass ? ` class="${o.bodyClass}"` : ""}>
  <header class="site-header">
    <a class="brand" href="${o.brandHref ?? `${base}index.html`}">
      ${brandMark()}
      <span>${escapeHtml(BRAND.name)}</span>${
        o.brandSub ? `<span class="sub">${escapeHtml(o.brandSub)}</span>` : ""
      }
    </a>${nav}
  </header>
${o.body}
${footer}${navScript}${scripts}
</body>
</html>
`;
}

/** Status pill markup shared by the catalog, board pages and dashboards. */
export function statusBadges(status) {
  const out = [];
  if (status.ercErrors === 0) out.push('<span class="badge ok">ERC clean</span>');
  else if (status.ercErrors > 0)
    out.push(`<span class="badge bad">ERC ${status.ercErrors} error${status.ercErrors > 1 ? "s" : ""}</span>`);

  if (!status.hasLayout) out.push('<span class="badge muted">No layout</span>');
  else if (status.drcViolations === 0) out.push('<span class="badge ok">DRC clean</span>');
  else if (status.drcViolations > 0)
    out.push(`<span class="badge warn">DRC ${status.drcViolations}</span>`);

  out.push(
    status.fabReady
      ? '<span class="badge ok">Fab package</span>'
      : '<span class="badge muted">No fab package</span>',
  );
  return out.join(" ");
}

/** Single-word readiness used for filtering in the catalog. */
export function readiness(status) {
  if (status.fabReady) return "fab-ready";
  if (status.hasLayout) return "laid-out";
  return "schematic";
}
