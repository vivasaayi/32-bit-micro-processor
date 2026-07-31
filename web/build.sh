#!/usr/bin/env bash
# Build the Oliyam websites from the KiCad board sources.
#
#   web/build.sh          # build both sites
#   web/build.sh www      # oliyam.com only
#   web/build.sh docs     # docs.oliyam.com only
#
# Requires Node 18+ and nothing else — no npm install, no dependencies.
# Output: web/dist/www and web/dist/docs, each self-contained and deployable.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

target="${1:-all}"

echo "==> Extracting catalog from KiCad sources"
node web/tools/extract_catalog.mjs

if [ "$target" = "all" ] || [ "$target" = "www" ]; then
  echo "==> Building oliyam.com"
  node web/tools/gen_www.mjs
fi

if [ "$target" = "all" ] || [ "$target" = "docs" ]; then
  echo "==> Building docs.oliyam.com"
  node web/tools/gen_docs.mjs
fi

echo "==> Checking internal links"
node web/tools/check_links.mjs

echo "==> Done"
