# AXS-034 — INA219 current/power monitor PMOD module

Catalog #34 (`../README.md`), level **L3** (I2C, fixed-point calibration).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

High-side current sensing and the INA219 calibration-register dance
(current_LSB selection, calibration value, overflow handling) — fixed-point
design with a purpose. Measure the AruviX board's own rails.

## Design

- TI INA219A (SOIC-8) + 0.1 Ω 1 % 2 W shunt (2512): 3.2 A full scale at the
  ±320 mV PGA setting.
- Load path on J2: 1 = supply in, 2 = load out (through the shunt),
  3 = GND reference. Bus rail up to 26 V; grounds must be common.
- Address 0x40–0x45 via JP3 (A0) and JP4 (A1), both default GND.
- Layout note: kelvin-route IN+/IN− to the shunt pads.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout (kelvin sense), HDL, BOM
check, checklist.
