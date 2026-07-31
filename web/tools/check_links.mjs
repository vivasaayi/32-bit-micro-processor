#!/usr/bin/env node
/**
 * Verify every internal link in the built sites resolves to a real file.
 *
 * Runs as part of web/build.sh and exits non-zero on any dead link, so a broken
 * site fails the build instead of shipping. External (http) links are not
 * fetched — this checks structure, not the wider internet.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const distRoot = path.join(repoRoot, "web", "dist");

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    return entry.isDirectory() ? walk(full) : [full];
  });
}

let checked = 0;
let broken = 0;

for (const siteName of fs.existsSync(distRoot) ? fs.readdirSync(distRoot) : []) {
  const siteRoot = path.join(distRoot, siteName);
  if (!fs.statSync(siteRoot).isDirectory()) continue;

  for (const file of walk(siteRoot).filter((f) => f.endsWith(".html"))) {
    const html = fs.readFileSync(file, "utf8");
    for (const match of html.matchAll(/(?:href|src)="([^"]+)"/g)) {
      let url = match[1];
      if (/^(https?:|mailto:|#|data:)/.test(url)) continue;
      url = url.split("#")[0];
      if (!url) continue;
      checked++;
      // Site-absolute links (the 404 page) resolve from the site root.
      const target = url.startsWith("/")
        ? path.join(siteRoot, url)
        : path.join(path.dirname(file), url);
      const resolved = target.endsWith("/") ? path.join(target, "index.html") : target;
      if (!fs.existsSync(resolved)) {
        broken++;
        console.error(`  BROKEN ${path.relative(distRoot, file)} -> ${match[1]}`);
      }
    }
  }
}

console.log(`  ${checked} internal links checked, ${broken} broken`);
if (broken > 0) {
  console.error("Link check failed.");
  process.exit(1);
}
