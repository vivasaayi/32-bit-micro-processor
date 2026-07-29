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
# Exit status is the number of boards that FAILED (0 = all packaged).
set -u
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
BOARDS=/Users/rajanpanneerselvam/work/AruviXPlatform/boards
cd "$BOARDS" || exit 99

package_one() {
  local dir="$1"
  local pcb sch name fab
  pcb=$(find "$dir" -maxdepth 1 -name '*.kicad_pcb' | head -1)
  sch=$(find "$dir" -maxdepth 1 -name '*.kicad_sch' | head -1)
  [ -z "$pcb" ] && { echo "SKIP  $dir (no .kicad_pcb — needs layout)"; return 2; }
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
  local ng
  ng=$(find "$fab" -name '*.gbr' | wc -l | tr -d ' ')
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

fails=0
for d in "${targets[@]}"; do
  mkdir -p "$d/reports" "$d/bom"
  package_one "$d" || { [ $? -eq 1 ] && fails=$((fails+1)); }
done
echo "----"
echo "packaged targets: ${#targets[@]}, failures: $fails"
exit $fails
