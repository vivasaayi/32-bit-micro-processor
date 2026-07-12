# AXS-020 — TLV493D 3D hall-effect sensor PMOD module

Catalog #20 in the AruviX sensor line (`../README.md`), level **L3** (I2C).
Uses the **TLV493D-A1B6** instead of the catalog's original AS5600 (no stock
KiCad assets): for the rotary-position lesson a diametral magnet spinning
over a 3D hall sensor gives the shaft angle via `atan2(By, Bx)` computed in
fabric, and adds a 3D-field-measurement and CORDIC exercise on top.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

I2C register access to a 3-axis hall sensor, then rotary position: mount a
diametral magnet on a shaft above the SOT-23 package and compute
`angle = atan2(By, Bx)` (CORDIC or small-LUT lesson) in fabric.

## Design

- TLV493D-A1B6 HTSA1, SOT-23-6, Infineon. 3V3 with 100 nF decoupling.
- I2C address **0x5E**. The A1B6 variant latches its address bit from the
  SDA level at power-up — keep the bus idle (SDA high through the pull-up)
  while VDD ramps; the on-module pull-up guarantees this when nothing
  drives SDA low during power-on.
- No dedicated INT pin: when interrupt mode is enabled the sensor pulses
  the **SCL** line during bus idle. Leave interrupt mode off unless the
  host FSM tolerates it; no PMOD interrupt pin is wired.
- 4.7 kΩ bus pull-ups behind JP1 (SDA) / JP2 (SCL), bridged by default.
- All sensor lines are the open-drain bus itself, so there is no separate
  sensor-driven line needing a 100 Ω series resistor.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline, magnet-over-sensor mounting target
      marked on silk), DRC, fab outputs
- [ ] `hdl/`: I2C master, TLV493D controller, atan2/CORDIC angle demo
- [ ] BOM export and availability check, design-review checklist
