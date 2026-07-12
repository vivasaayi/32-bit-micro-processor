# AXS-017 — LSM6DSM 6-axis IMU PMOD module

Catalog #17 in the AruviX sensor line (`../README.md`), level **L3** (SPI).
Uses the **LSM6DSM** instead of the catalog's original LSM6DSO: the LSM6DSM
is the stock-KiCad-supported sibling (same LGA-14 3×2.5 mm class, same SPI
register discipline and FIFO lesson), so no custom symbol/footprint is
needed.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A 4-wire SPI master against a modern ST IMU: accel + gyro register maps,
the 4 kB FIFO, ODR configuration, and interrupt-driven design (INT1/INT2
carry data-ready, wake-up, tilt, and step events).

## Design

- LSM6DSMTR, LGA-14 3×2.5 mm. VDD and VDDIO both on 3V3, 100 nF each.
- 10 kΩ pull-up on ~CS so an unconfigured host can't drop the part into
  I2C mode; sensor-driven MISO/INT1/INT2 pass through 100 Ω series
  resistors.
- Aux (mode 3/4) interface unused: OCS_Aux (aux SPI chip select, must not
  float low) is tied to VDDIO; SDx/SCx/SDO_Aux are left open as on ST's
  STEVAL eval boards (the pads are gated while the aux interface is
  disabled).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | MISO | SCK | GND | 3V3 | INT1 | INT2 | NC | NC | GND | 3V3 |

SPI mode 0 or 3, max 10 MHz.

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: SPI master core, LSM6DSM controller + FIFO reader, testbench,
      ECP5 demo
- [ ] BOM export and availability check, design-review checklist
