/**
 * Static-host plumbing shared by both sites: sitemap, robots, cache headers
 * and a 404 page. Cloudflare Pages reads _headers and _redirects from the
 * output root; other static hosts ignore them harmlessly.
 */

import fs from "node:fs";
import path from "node:path";
import { page, BRAND } from "./page.mjs";

/** Every .html file under `root`, as site-absolute URL paths. */
function htmlPaths(root) {
  const out = [];
  (function walk(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.endsWith(".html")) {
        let rel = path.relative(root, full).split(path.sep).join("/");
        rel = rel.replace(/(^|\/)index\.html$/, "$1");
        out.push(`/${rel}`);
      }
    }
  })(root);
  return out.sort();
}

export function writeSitemap(outRoot, origin) {
  const urls = htmlPaths(outRoot)
    .filter((u) => !u.endsWith("/404.html"))
    .map((u) => `  <url><loc>${origin}${u}</loc></url>`)
    .join("\n");
  fs.writeFileSync(
    path.join(outRoot, "sitemap.xml"),
    `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`,
  );
  return htmlPaths(outRoot).length;
}

export function writeRobots(outRoot, origin) {
  fs.writeFileSync(
    path.join(outRoot, "robots.txt"),
    `User-agent: *\nAllow: /\n\nSitemap: ${origin}/sitemap.xml\n`,
  );
}

/**
 * Long-lived caching for immutable assets, revalidation for HTML so a redeploy
 * is visible immediately. Security headers are the conservative defaults; the
 * CSP is tight because both sites are entirely self-contained — no external
 * scripts, fonts or images anywhere.
 */
export function writeHeaders(outRoot) {
  fs.writeFileSync(
    path.join(outRoot, "_headers"),
    `/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; base-uri 'self'; form-action 'none'; frame-ancestors 'self'

/assets/*
  Cache-Control: public, max-age=31536000, immutable

/*.html
  Cache-Control: public, max-age=0, must-revalidate
`,
  );
}

export function write404(outRoot, { assetBase = "", nav = [], brandSub, homeHref = "/" }) {
  const body = `<main class="wrap" style="padding-top:90px;padding-bottom:110px;text-align:center">
  <p class="card-code">404</p>
  <h1>That page isn't here.</h1>
  <p class="lede" style="margin:0 auto;max-width:52ch">The link may be out of date, or the board
     or part may have been renamed. Everything is reachable from the catalog.</p>
  <div class="hero-actions" style="justify-content:center">
    <a class="btn primary" href="${homeHref}">Go to the home page</a>
    <a class="btn ghost" href="${BRAND.docsUrl}/boards/index.html">Browse all boards</a>
  </div>
</main>`;
  fs.writeFileSync(
    path.join(outRoot, "404.html"),
    page({ title: "Page not found", body, assetBase, nav, brandSub, brandHref: homeHref }),
  );
}
