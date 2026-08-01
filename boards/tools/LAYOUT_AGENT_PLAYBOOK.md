# PCB layout agent playbook (AXS/AXO/AXA/AXC/AXL modules)

Your job: produce a **DRC-clean** `generate_pcb.py` for ONE module, matching
its already-final schematic. Success is defined ONLY by a passing DRC — never
report success without pasting the real DRC output.

## Environment
- KiCad Python (has `pcbnew`):
  `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`
- kicad-cli: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`
- Repo boards root: `/Users/rajanpanneerselvam/work/AruviXPlatform/boards`

## Read first (do not skip)
1. `sensor-modules/axs-007-sht31/generate_pcb.py` — the gold template. Copy its
   structure exactly: nets → `pcb.add(...)` placement → `set_fields` → `connect`
   pad-nets → `outline()` → `gnd_zones()` → explicit `track`/`via` routing →
   `silk` → `save()`.
2. `pmod-common/sensor_pcb_lib.py` — the `ModulePcb` API you must use. Note the
   default outline is 20×25 mm at origin (100,100). Pass `size=(20,40)` for
   boards that need more room.
3. YOUR schematic `<board>/<board>.kicad_sch` and `<board>/generate_design.py`
   — the netlist is FINAL. Extract every component's ref, value, footprint
   lib:name, the exact net on each pad, and the procurement fields
   (Manufacturer/MPN/Description) so the PCB mirrors them (schematic parity).

## Rules (from the module design standard)
- 2-layer, 0603 passives, GND pours on both layers carry GND (stitch SMD-only
  GND pads to the pour with a via; don't hand-route a GND net).
- The PMOD plug J1 is `Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Horizontal`
  placed on the bottom edge at rotation 270, exactly as in the template
  (position it like axs-007: body flush to the bottom edge).
- PMOD pad numbering: header pads 1/3/5/7/9/11 = PMOD pins 1–6 (odd row),
  2/4/6/8/10/12 = pins 7–12 (even row). Match the schematic's J1 pin→net map.
- Every net that exists in the schematic must be routed (or pour-connected for
  GND). Unrouted nets = DRC unconnected errors = failure.
- Keep tracks ≥0.15 mm, default signal 0.25 mm, power 0.35–0.5 mm; vias 0.6/0.3.

## Build loop (iterate until clean)
```
cd /Users/rajanpanneerselvam/work/AruviXPlatform/boards
PYKI=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$PYKI <board-dir>/generate_pcb.py            # generate the .kicad_pcb
$CLI pcb drc --refill-zones --save-board --severity-error --exit-code-violations \
     <board-dir>/<board>.kicad_pcb -o /tmp/<board>-drc.rpt
echo "exit=$?"; grep -E 'Found|@' /tmp/<board>-drc.rpt
```
- Use `$PYKI <board-dir>/generate_pcb.py --dump-pads` (add the same argparse as
  the template) to print real pad coordinates while planning routes.
- Fix every error and unconnected item. Dangling-via/unconnected-GND that
  clear after `--refill-zones` are fine; anything remaining at error severity
  is a real failure. Loop until `exit=0` and `Found 0 DRC violations` +
  `Found 0 unconnected pads`.
- Then confirm the fab package builds: `bash tools/fab_export.sh <board-dir>`
  and check it prints `OK`.

## Report back (exact format)
- Final DRC line(s) verbatim (the `Found 0 ...` lines) and the fab_export `OK`
  line, or an honest description of what still fails and why. Do not claim
  success otherwise.
