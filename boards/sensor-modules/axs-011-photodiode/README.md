# AXS-011 — Photodiode light sensor PMOD module

Catalog #11 in the AruviX sensor line (`../README.md`), level **L1** (GPIO).
An **ams-OSRAM BPW34S** PIN photodiode in photoconductive mode with an
**LMV7219** comparator and **Bourns TC33X** threshold trimmer.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

An analog quantity squeezed through a comparator: light level becomes a
node voltage, the trimmer sets the slicing point, and the raw analog node
is brought out on PMOD pin 2 so users can scope the truth behind the
digital LIGHT bit (and later feed it to an ADC module).

## Design

- BPW34S reverse biased: cathode on 3V3, anode into a 1 MΩ load to GND —
  photocurrent × 1 MΩ makes the node voltage **rise with brightness**.
- LMV7219M5 (SOT-23-5, push-pull): +in = photodiode node, −in = RV1 wiper
  (TC33X-2-103E 10 k across 3V3–GND). LIGHT is high above the threshold.
- 100 Ω series resistors on both module-driven lines: LIGHT (pin 1) and
  the raw analog node LIGHT_RAW (pin 2). Keep host loading on LIGHT_RAW
  light — the source impedance is ~1 MΩ.
- MPN is **BPW34S** (the SMD variant matching the Osram_BPW34S-SMD
  footprint); 100 nF comparator decoupling.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | LIGHT | LIGHT_RAW | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline, diode clear of shadowing parts), DRC
- [ ] `hdl/`: light-edge events + hysteresis-in-time, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
