# AXL-008 — Breadboard adapter PMOD module

Catalog #8 in the AruviX lab line (`../README.md`), level **L1**. PMOD to
labeled 2.54 mm DIP pins so any breadboard circuit reaches the FPGA.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## Design

Trivial by intent — the whole job is an exactly-right netlist, because the
silkscreen labels **are** the schematic net names:

- J1 PMOD plug → 100 Ω series on the 8 signals → two 1×06 pin-header rows
  (`PinHeader_1x06_P2.54mm_Vertical`, MPN TBD) to be placed at breadboard
  DIP spacing (0.3" row-to-row) at layout.
- Net `B<n>` = PMOD signal pin *n*, so the breadboard rows read like the
  PMOD spec: row A = B1 B2 B3 B4 GND 3V3, row B = B7 B8 B9 B10 GND 3V3.
- GND/3V3 pass straight through (no series). No ICs → no decoupling.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net (host) | P1 | P2 | P3 | P4 | GND | 3V3 | P7 | P8 | P9 | P10 | GND | 3V3 |
| Breadboard | B1 | B2 | B3 | B4 | GND | 3V3 | B7 | B8 | B9 | B10 | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (rows on 0.3" DIP spacing), silkscreen = net names, DRC
- [ ] Pin-header MPN
- [ ] BOM export and availability check, design-review checklist
