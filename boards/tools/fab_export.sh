#!/usr/bin/env bash
# AruviX board fabrication-package exporter.
#
# Takes any board directory containing <name>.kicad_pcb + <name>.kicad_sch and
# produces a fab/ subdirectory with a DRC-verified, JLCPCB/PCBWay-ready
# package: gerbers, Excellon drill, BOM, and component-placement (CPL) files,
# zipped. A board is only packaged if it passes DRC (with zones refilled) at
# error severity with zero violations.
#
# Usage:  tools/fab_export.sh <board-dir> [<board-dir> ...]
#         tools/fab_export.sh --all            # every board with a PCB
#
# Board directories are resolved relative to $BOARDS (this script cd's there),
# so pass `actuator-modules/axa-005-servo-bank`, NOT `boards/actuator-modules/...`.
#
# Exit status is the number of targets that did not produce a package — DRC
# failures, missing layouts, bad paths and empty exports all count. Only a
# genuine 0 means every named target is fab-ready.
set -u
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
BOARDS=/Users/rajanpanneerselvam/work/AruviXPlatform/boards
cd "$BOARDS" || exit 99

package_one() {
  local dir="$1"
  local pcb sch name fab
  # A mistyped/boards-prefixed path used to fall through as a harmless-looking
  # SKIP. Call it out as an error instead — a fab gate must not pass by default.
  [ -d "$dir" ] || { echo "BADPATH $dir (no such directory under $BOARDS)"; return 3; }
  pcb=$(find "$dir" -maxdepth 1 -name '*.kicad_pcb' | head -1)
  sch=$(find "$dir" -maxdepth 1 -name '*.kicad_sch' | head -1)
  [ -z "$pcb" ] && { echo "SKIP  $dir (no .kicad_pcb — needs layout)"; return 2; }
  [ -z "$sch" ] && { echo "SKIP  $dir (no .kicad_sch — cannot build BOM)"; return 2; }
  name=$(basename "${pcb%.kicad_pcb}")
  fab="$dir/fab"

  # 1. Gate on DRC with zones refilled at error severity.
  if ! $CLI pcb drc --refill-zones --save-board --severity-error \
        --exit-code-violations "$pcb" -o "$dir/reports/drc.rpt" >/dev/null 2>&1; then
    echo "FAIL  $name — DRC not clean (see $dir/reports/drc.rpt)"; return 1
  fi

  mkdir -p "$fab"
  # 2. Gerbers + drill (JLCPCB layer set).
  $CLI pcb export gerbers --no-protel-ext -o "$fab/" "$pcb" >/dev/null 2>&1
  $CLI pcb export drill --format excellon --drill-origin plot \
       --excellon-units mm -o "$fab/" "$pcb" >/dev/null 2>&1
  # 3. Placement (CPL) for assembly, both sides.
  $CLI pcb export pos --format csv --units mm --side both \
       -o "$fab/${name}-cpl.csv" "$pcb" >/dev/null 2>&1
  # 4. BOM from the schematic (grouped, with MPN/Manufacturer fields).
  $CLI sch export bom \
       --fields 'Reference,Value,Footprint,${QUANTITY},Manufacturer,MPN,DNP' \
       --group-by 'Value,Footprint' \
       -o "$dir/bom/${name}-bom.csv" "$sch" >/dev/null 2>&1
  # 5. Zip the gerber+drill set for upload.
  ( cd "$fab" && zip -q "${name}-gerbers.zip" ./*.gbr ./*.drl 2>/dev/null )
  # Every export above swallows its output, so verify the artifacts actually
  # landed rather than trusting that the commands ran.
  local ng
  ng=$(find "$fab" -name '*.gbr' | wc -l | tr -d ' ')
  if [ "$ng" -eq 0 ] || [ ! -f "$fab/${name}-gerbers.zip" ] \
     || [ ! -f "$fab/${name}-cpl.csv" ] || [ ! -f "$dir/bom/${name}-bom.csv" ]; then
    echo "FAIL  $name — export produced no usable package (${ng} gerbers; check zip/CPL/BOM)"
    return 1
  fi
  echo "OK    $name — DRC clean, ${ng} gerbers, drill, CPL, BOM, zip"
  return 0
}

targets=()
if [ "${1:-}" = "--all" ]; then
  for line in sensor-modules actuator-modules io-modules comms-modules lab-modules \
              usb-c-5v-breakout usb-c-pd-trigger usb-c-multi-rail-power \
              battery-power-input robot-power-dist; do
    if [ -f "$line" ] || find "$line" -maxdepth 1 -name '*.kicad_pcb' >/dev/null 2>&1; then :; fi
    for d in "$line"/*/ "$line"/; do
      [ -d "$d" ] || continue
      find "$d" -maxdepth 1 -name '*.kicad_pcb' | grep -q . && targets+=("${d%/}")
    done
  done
else
  targets=("$@")
fi

if [ "${#targets[@]}" -eq 0 ]; then
  echo "ERROR no board directories given (paths are relative to $BOARDS)" >&2
  exit 99
fi

ok=0; fails=0; skips=0; bad=0
for d in "${targets[@]}"; do
  [ -d "$d" ] && mkdir -p "$d/reports" "$d/bom"
  package_one "$d"; rc=$?
  case $rc in
    0) ok=$((ok+1)) ;;
    1) fails=$((fails+1)) ;;
    2) skips=$((skips+1)) ;;
    *) bad=$((bad+1)) ;;
  esac
done
echo "----"
echo "targets: ${#targets[@]}, packaged: $ok, DRC/export failures: $fails, skipped (no layout): $skips, bad paths: $bad"
exit $((fails + skips + bad))
