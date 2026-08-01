# AXS-008 — BMP280 barometric-pressure PMOD module

Catalog #8 in the AruviX sensor line (`../README.md`), level **L3** (I2C).
Uses the **BMP280** instead of the catalog's original BMP390: the BMP280 is
the stock-supported Bosch sibling in the same driver family, so the lesson
(burst register reads, calibration-coefficient compensation math) carries
over unchanged.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

I2C burst reads of multi-byte registers, reading the factory calibration
block once at init, and the BMP280's fixed-point compensation formulas —
a substantial arithmetic exercise (32/64-bit intermediates) on top of the
I2C master FSM.

## Design

- Bosch BMP280, LGA-8. VDD and VDDIO both on 3V3, 100 nF each.
- CSB tied to 3V3: the part is latched into I2C mode from power-on
  (a floating CSB can drop it into SPI mode on a bus glitch).
- SDO is the I2C address pin: JP3 1-2 (default) = GND = 0x76,
  2-3 = 3V3 = 0x77. Never float SDO in I2C mode.
- 4.7 kΩ bus pull-ups through JP1 (SDA) / JP2 (SCL), fitted by default;
  cut when another module on the chain provides the pull-ups.
- No interrupt output on the BMP280 — PMOD pins 1/2/7/8 are NC.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: I2C master core, BMP280 controller + compensation math,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
