# AXS-002 — Hall-effect + reed switch PMOD module

Catalog #2 in the AruviX sensor line (`../README.md`), level **L1** (GPIO).
Two magnetic detectors on one module: a **Diodes AH1806** omnipolar
hall-effect switch and a **Coto CT10-1540-G4** reed switch, so the same
magnet trips a clean solid-state edge and a bouncy mechanical contact.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Reading GPIO inputs, and the contrast between a debounce-free solid-state
sensor (HALL) and a chattering mechanical contact (REED) — wave a magnet,
scope both lines, then write the debouncer the reed switch needs.

## Design

- AH1806-W (SC-59), 2.5–5.5 V omnipolar hall switch; open-drain output with
  a 10 kΩ pull-up, active low near a magnet. 100 nF decoupling at the part.
- CT10-1540-G4 SMD reed switch: one side GND, the other pulled to 3V3
  through 10 kΩ; closes (goes low) in a magnetic field, and bounces.
- Both module-driven lines pass 100 Ω series resistors per line rules.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | HALL | REED | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: edge detector + debouncer, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
