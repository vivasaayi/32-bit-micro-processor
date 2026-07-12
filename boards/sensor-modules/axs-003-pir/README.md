# AXS-003 — PIR motion sensor carrier PMOD module

Catalog #3 in the AruviX sensor line (`../README.md`), level **L1** (GPIO).
Socketed carrier (same pattern as AXS-046) for a **3.3 V mini PIR breakout**
of the AS312/AM312 class — the pyro element and its BISS0001-style
controller stay on the plug-in board.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A slow, self-timed digital input: the PIR holds OUT high for roughly two
seconds per detection. Poll it, build level- vs edge-sensitive triggers,
and time the hold-off in fabric.

## Design

- J2 is a 1×03 pin socket assuming pin order **VCC / OUT / GND**
  (AS312/AM312 style). **Check your breakout's pinout against the J2
  silkscreen before plugging in** — vendors vary.
- Only 3.3 V mini PIR modules fit electrically; classic HC-SR501 boards
  want 5 V and are not supported.
- Module-driven OUT passes a 100 Ω series resistor to PMOD pin 1 (PIR).
- 100 nF + 10 µF at the socket: pyroelectric front ends are sensitive to
  supply ripple.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | PIR | NC | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: motion-event latch + timeout counter, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
