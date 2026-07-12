# AXS-042 — SCD40 true-NDIR CO2 sensor PMOD module

Catalog #42 (`../README.md`), level **L3** (I2C command protocol).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Sensirion's command-based I2C protocol: 16-bit commands, CRC-8 on every data
word, millisecond command latencies, and periodic-measurement state — a step
up in protocol discipline from register-style devices. Reports true CO2 ppm
(photoacoustic NDIR), not an eCO2 estimate, plus temperature and humidity.

## Design

- Sensirion SCD40-D-R2, fixed address 0x62, 3.3 V.
- Emitter pulses draw >100 mA peaks: 2 × 10 µF reservoirs + 100 nF fitted
  at the sensor.
- 4.7 kΩ bus pull-ups behind cut jumpers JP1/JP2; bus repeated on 9/10.
- Layout notes: keep the sensor opening unobstructed; no paste on the
  exposed-pad opening per Sensirion handling guidance.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout, HDL, BOM check, checklist.
