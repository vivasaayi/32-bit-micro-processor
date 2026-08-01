# AXS-037 — Force sensitive resistor PMOD module

Catalog #37 in the AruviX sensor line (`../README.md`), level **L3** (analog
acquisition + calibration). An FSR divider through an anti-alias RC into an
**ADS7042** 12-bit 1 MSPS SPI ADC — same acquisition pattern as AXS-030.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Nonlinear sensor calibration. An FSR is >1 MΩ untouched and a few kΩ under a
hard press, and its resistance-vs-force law is roughly a power curve, so the
divider output is deliberately *not* linear in force. The lesson: capture a
calibration data set with known weights, fit the force curve (log-log fit or
lookup table), and implement the correction in fabric or software. Also:
part-to-part spread and drift — why FSRs are pressure *indicators*, not
scales (contrast with AXS-036).

## Design

- FSR attaches via J2 (1×2 header, value "FSR TERMINAL", MPN TBD — target
  Interlink FSR-402; polarity irrelevant). It sits between 3V3 and the
  divider node.
- 10 kΩ 1% lower leg: output rises with force, mid-range sensitivity around
  the FSR's ~10 kΩ region.
- 1 kΩ + 10 nF C0G anti-alias RC (fc ≈ 16 kHz) also serves as the SAR
  input charge reservoir.
- ADS7042IDCUR (VSSOP-8), AVDD = DVDD = 3V3 (AVDD is the reference),
  AINM to GND, 100 nF + 1 µF decoupling.
- cs-framed read-only interface (no MOSI); SDO passes 100 Ω; ~CS has a
  10 k idle pull-up.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | NC | MISO | SCK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: sampler FSM + calibration LUT, ECP5 demo
- [ ] Pin the FSR MPN (Interlink FSR-402 vs Ohmite FSR01CE)
- [ ] BOM export and availability check, design-review checklist
