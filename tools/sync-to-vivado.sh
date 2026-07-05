#!/usr/bin/env bash
# Push the AruviX source tree to the Linux Vivado/build box (`ssh vivado`).
# Excludes rebuildable artifacts and machine-specific binaries (ccompiler is
# ELF-vs-Mach-O — the box rebuilds its own). Run from the repo root.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
rsync -az --delete \
  --exclude 'target/' --exclude '*/target/' \
  --exclude '*.vvp' --exclude '*.vcd' \
  --exclude 'AruviCompiler/ccompiler' --exclude 'AruviCompiler/*.o' \
  --exclude 'board_top.json' --exclude 'board_top.config' \
  --exclude 'board_top.bit' --exclude 'board_top_timing.json' \
  --exclude '.DS_Store' \
  -e ssh "$ROOT/" vivado:/root/AruviXPlatform/
echo "synced -> vivado:/root/AruviXPlatform"
