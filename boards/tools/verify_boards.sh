#!/usr/bin/env bash
# Batch-verify layout results: DRC (zones refilled) + schematic-parity + fab zip.
# Usage: tools/verify_boards.sh <board-dir> [<board-dir> ...]
#        tools/verify_boards.sh --wave <file-of-dirs>
set -u
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
cd /Users/rajanpanneerselvam/work/AruviXPlatform/boards || exit 1
if [ "${1:-}" = "--wave" ]; then mapfile -t targets < "$2" 2>/dev/null || targets=($(cat "$2")); else targets=("$@"); fi
pass=0; fail=0
for d in "${targets[@]}"; do
  d="${d%/}"; b=$(basename "$d")
  pcb=$(find "$d" -maxdepth 1 -name '*.kicad_pcb' -size +5k | head -1)
  if [ -z "$pcb" ]; then printf "%-26s NO-PCB (agent not done / failed)\n" "$b"; fail=$((fail+1)); continue; fi
  $CLI pcb drc --refill-zones --severity-error --exit-code-violations "$pcb" -o /tmp/vb_d.rpt >/dev/null 2>&1; drc=$?
  $CLI pcb drc --schematic-parity --severity-error --exit-code-violations "$pcb" -o /tmp/vb_p.rpt >/dev/null 2>&1; par=$?
  zip=$(find "$d/fab" -name '*-gerbers.zip' 2>/dev/null | head -1)
  if [ $drc -eq 0 ] && [ $par -eq 0 ] && [ -n "$zip" ]; then
    printf "%-26s ✅ DRC+parity 0/0, fab zip\n" "$b"; pass=$((pass+1))
  else
    printf "%-26s ❌ drc=%s parity=%s zip=%s\n" "$b" "$drc" "$par" "${zip:+yes}"; fail=$((fail+1))
  fi
done
echo "----"; echo "PASS=$pass FAIL=$fail / ${#targets[@]}"
