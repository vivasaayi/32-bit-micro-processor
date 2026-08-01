# AXS-035 — MAX31855K thermocouple front end PMOD module

Catalog #35 (`../README.md`), level **L3** (read-only SPI).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The simplest possible SPI device — no MOSI at all. ~CS low + 32 clocks
returns a fixed frame: 14-bit thermocouple temperature, 12-bit cold-junction
temperature, and open/short-to-GND/short-to-VCC fault bits. Clean
bit-slicing and fault-handling exercise; measures real flames, ovens, and
soldering irons up to +1350 °C.

## Design

- MAX31855KASA+ (type K), SOIC-8; 3.3 V supply, 100 nF decoupling.
- Thermocouple on a screw terminal (1 = T+, 2 = T−) with the
  datasheet-recommended 10 nF differential filter.
- SO through 100 Ω series to PMOD 3; ~CS pulled up 10 kΩ.
- Layout note: keep J2 and U1 close and isothermal for cold-junction
  accuracy; the datasheet suggests a ground-pour thermal island.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout, HDL, BOM check, checklist.
