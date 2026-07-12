# AXS-009 — BME280 environment sensor PMOD module

Catalog #9 (`../README.md`), level **L3** (I2C). Combined temperature,
humidity, and barometric pressure.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Multi-register I2C reads and fixed-point math: the raw ADC words are useless
until combined with the factory calibration coefficients read from NVM — a
substantial fabric arithmetic exercise.

## Design

- Bosch BME280 (LGA-8), hard-wired for I2C: CSB tied to 3V3.
- Address 0x76 with JP3 in the default 1-2 position (SDO low); 2-3 for 0x77.
- 4.7 kΩ bus pull-ups behind cut jumpers JP1/JP2; 100 nF on VDD and VDDIO.
- PMOD Type 6 extended, bus repeated on pins 9/10.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout, HDL (`i2c_master` +
compensation pipeline), BOM check, review checklist.
