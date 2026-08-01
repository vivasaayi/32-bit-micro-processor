# AXO-016 — PS/2 keyboard/mouse PMOD module

Catalog #16 in the AruviX output line (`../README.md`), level **L3** (PS/2
clock/data protocol). The keyboard keystone of the standalone-computer path:
PS/2 in, VGA out, microSD storage — AruviOS with its own keyboard.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The first "real peripheral": PS/2 is open-collector, device-clocked, and
slow (10–16.7 kHz) — ideal for a first serial-protocol receiver. Frames are
11 bits: start, 8 data LSB-first, odd parity, stop; the host samples DATA on
the falling edge of the device-driven CLK. HDL: instantiate the `ps2_rx`
core from `hdl/` (scan-code decode, then a keymap ROM, then an AruviOS
keyboard driver).

## Design

- **Connector fallback (documented deviation):** the stock
  `Connector:Mini-DIN-6` **symbol** exists, but KiCad 9 ships **no Mini-DIN
  footprint in any library** — `Connector_DIN.pretty` holds only DIN 41612
  backplane parts, and a full-library search finds no MiniDIN geometry.
  Per the never-invent-geometry rule, J2 is a **1x04 2.54 mm socket** for a
  PS/2 pigtail or panel-mount Mini-DIN-6 adapter: 1 VCC(5 V), 2 GND, 3 CLK,
  4 DATA. A rev can move to a real Mini-DIN-6 once a verified footprint
  exists.
- **5 V open-collector bus, 3.3 V PMOD:** each line gets the classic BSS138
  bidirectional shifter (gate to 3V3, source on the 3.3 V side, drain on the
  5 V side) with a **10 k pull-up on each side** (R1–R4). Open-collector in
  both directions — needed because the host also transmits (LED/typematic
  commands) by pulling the lines low.
- **External 5 V power (line pattern, like the axs-024 lidar carrier):**
  most keyboards need 5 V at up to ~100 mA, so keyboard power comes from the
  J3 screw terminal, never the PMOD. Some keyboards do run at 3.3 V — device
  specific, not relied on. J3 GND is common with the PMOD ground.
- Device-driven lines pass 100 R series resistors (R5/R6) per the line rule;
  10 µF + 100 nF on the 5 V feed, 100 nF on the 3.3 V pull-up rail.
- **ESD:** a hot-plugged, human-touched connector. Rev-A layout should add a
  TVS array (PESD5V0 class) on CLK/DATA/5V at J2; the host-side PMOD ESD
  diodes protect the FPGA, not this module's 5 V side.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | PS2_CLK | PS2_DATA | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

Drive rule: open-collector only — pull low or release; never drive high.

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (J2/J3 on the far edge, TVS array added), DRC, fab outputs
- [ ] `hdl/`: ps2_rx instantiation demo, scan-code-to-ASCII ROM, ps2_tx for LED commands
- [ ] BOM export and availability check, design-review checklist
- [ ] Source a PS/2 pigtail / Mini-DIN-6 panel adapter for the kit
