# AXS-013 — APDS-9251 RGB+IR color-sensor PMOD module

Catalog #13 in the AruviX sensor line (`../README.md`), level **L3** (I2C).
Uses the **APDS-9251-001** instead of the catalog's original TCS34725: no
stock KiCad assets exist for the TCS34725, and the APDS-9251 teaches the
same color-sensing lesson (four channels, gain/integration control,
threshold interrupt) from stock symbols and footprints.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Multi-channel I2C data acquisition: R/G/B/IR raw counts, per-channel gain
and integration-time trade-offs, color-balance normalization math, and a
programmable threshold interrupt.

## Design

- Broadcom APDS-9251-001 (LGA-8, `OptoDevice:Broadcom_LGA-8_2x2mm_P0.5mm`),
  100 nF + 1 µF decoupling.
- **Fixed I2C address 0x52** — no address jumper exists on this part; use
  bus chaining for multiple color modules.
- **INT** is open-drain: 10 kΩ pull-up on-module (R3), then 100 Ω series
  (R4) to PMOD pin 1 as `COLOR_INT`.
- 4.7 kΩ bus pull-ups through JP1 (SDA) / JP2 (SCL), fitted by default;
  cut when another module on the chain provides the pull-ups.
- Symbol pins 1/4/8 are hidden no-connect substrate pads (nothing to wire).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | COLOR_INT | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Remaining for release

- [ ] PCB layout (clear optical aperture over U1), DRC, fab outputs
- [ ] `hdl/`: I2C master core, APDS-9251 controller + color-balance math,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
