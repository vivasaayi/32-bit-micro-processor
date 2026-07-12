# AXS-023 — VL53L1X time-of-flight ranger PMOD module

Catalog #23 (`../README.md`), level **L3** (I2C, interrupt-driven).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A rich I2C register model (timing budgets, ROI, distance modes) plus
interrupt-driven design: program a threshold, wait for GPIO1 instead of
polling. XSHUT enables address reassignment for multi-sensor buses.

## Design

- ST VL53L1X run at 3.3 V (rated 2.6–3.5 V), address 0x29.
- GPIO1 is open-drain: 10 kΩ pull-up on-module, 100 Ω series to PMOD 1.
- XSHUT on PMOD 2 with a 10 kΩ pull-up (sensor enabled by default).
- 4.7 µF reservoir for VCSEL current pulses next to 100 nF decoupling.
- PMOD Type 6 extended: 1 INT, 2 XSHUT, 3 SCL, 4 SDA, 9/10 bus repeat.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout (keep the optical aperture
clear), HDL, BOM check, review checklist.
