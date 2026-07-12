# AXS-016 — ADXL343 3-axis accelerometer PMOD module

Catalog #16 in the AruviX sensor line (`../README.md`), level **L3** (SPI).
Uses the **ADXL343** instead of the catalog's original ADXL345: pin- and
register-compatible, cheaper, and present in the stock KiCad libraries, so
every ADXL345 tutorial and driver applies unchanged.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A 4-wire SPI master (mode 3, ≤5 MHz), multi-byte register reads, the FIFO,
and interrupt-driven design: INT1/INT2 carry tap, double-tap, activity, and
free-fall events.

## Design

- ADXL343BCCZ, LGA-14. Vs and Vdd_I/O both on 3V3.
- I2C fallback deliberately not wired — AXS-007 is the I2C lesson.
- 10 kΩ pull-up on ~CS so an unconfigured host can't drop the part into
  I2C mode; sensor-driven MISO/INT1/INT2 pass through 100 Ω series
  resistors; RES pins left open per datasheet.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | MISO | SCK | GND | 3V3 | INT1 | INT2 | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: SPI master core, ADXL343 controller, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
