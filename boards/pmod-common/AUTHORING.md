# AXS module schematic authoring guide

How to add a sensor-module schematic. Follow this exactly; the 13 existing
modules are the reference implementations.

## Read first (in this order)

1. `boards/pmod-common/sensor_module_lib.py` — the shared generator API.
2. `../sensor-modules/axs-007-sht31/generate_design.py` — I2C module template (pull-up
   jumpers, address jumper, series resistor).
3. `../sensor-modules/axs-016-adxl343/generate_design.py` — SPI module + `no_connect` on
   symbol pins that must stay open.
4. `../sensor-modules/axs-021-ultrasonic/generate_design.py` and `../sensor-modules/axs-046-gps/` —
   socketed-carrier pattern.
5. `../sensor-modules/axs-035-max31855/generate_design.py` — terminal blocks.

## Hard rules

- Directory `axs-0NN-<sensor>/` with `generate_design.py` + `README.md`.
- Stock KiCad symbols/footprints only, except where the module spec
  explicitly provides a custom-symbol pin table.
- PMOD pin maps follow Digilent types (Type 1 GPIO / 2(A) SPI / 4 UART /
  6 I2C extended with the bus repeated on pins 9/10). Pins 5/11 GND,
  6/12 3V3 always.
- Every module-driven (sensor→host) line passes a 100R series resistor
  (RC0603FR-07100RL). Open-drain outputs also get a 10k pull-up on-module.
- I2C modules: 4.7k pull-ups (RC0603FR-074K7L) through
  `SolderJumper_2_Bridged` jumpers, components named JP1 (SDA) / JP2 (SCL),
  nets `SDA_PU`/`SCL_PU` between resistor and jumper.
- All solder jumpers: `in_bom=False, in_pos=False`.
- `power_flag("#FLG01","3V3",...)` and `#FLG02` GND once each; more only
  for extra source nets (see axs-034 VIN_P).
- 100nF decoupling (Murata GRM188R71C104KA01D) minimum per IC; add bulk
  per the module spec.
- MPN/Manufacturer fields on every BOM component; `TBD:` prefix when the
  exact orderable part is not pinned.
- Title-block comments: 4 lines, last one is the NOT RELEASED line —
  copy the style of existing modules.

## Label placement (the #1 source of broken netlists)

Labels connect ONLY when placed exactly on a pin's connection point.
Extract the symbol's pin table from the stock library first
(`/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/<lib>.kicad_sym`),
then for a symbol placed at (x, y): a pin at local (px, py) connects at
schematic (x + px, y - py). Use angle 180 for left-side pins (px < 0),
0 for right/vertical pins. All coordinates must be multiples of 1.27.
Derived (`extends`) symbols are flattened by the library automatically —
read the PARENT symbol's pin table for geometry.

Stacked same-position pins (multiple GND pins at one point) need only one
label. Symbol pins typed `no_connect` need nothing; other unused pins need
`sch.no_connect(...)` markers.

## Verify (must all pass before you are done)

```sh
python3 generate_design.py
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli sch erc \
  --severity-all --format report --output reports/erc.rpt <proj>.kicad_sch
# must report: 0 Errors 0 Warnings
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli sch export netlist \
  --format kicadsexpr --output /tmp/<proj>.net <proj>.kicad_sch
```

Then parse the netlist and check EVERY net's membership against your
intended connectivity (see the net-dump snippets in the repo history /
write a small parser). An ERC pass alone is NOT sufficient — a label
placed off-pin produces a silent open, and a wrong net name produces a
silent split. Fix and re-verify until the dump matches the spec exactly.

## HDL cores

Reusable protocol/timing cores live in `hdl/` (see `hdl/README.md`); module
`hdl/` directories should instantiate those rather than reimplementing them.
A core merges only when `hdl/run_tests.sh` is fully green.

## README

Follow the structure of `../sensor-modules/axs-016-adxl343/README.md`: what it teaches,
design bullets, PMOD pin-map table, regenerate command, remaining-for-
release checklist. State part substitutions and their rationale.

Do NOT edit shared files (`../README.md`, `common/*.py`) — the line index
is maintained centrally.
