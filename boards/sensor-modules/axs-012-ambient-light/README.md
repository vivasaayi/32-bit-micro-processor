# AXS-012 — APDS-9301 ambient-light PMOD module

Catalog #12 in the AruviX sensor line (`../README.md`), level **L3** (I2C).
Uses the **APDS-9301** instead of the catalog's original BH1750: no stock
KiCad assets exist for the BH1750, and the APDS-9301 teaches the same lux-
sensor lesson (dual channels, lux computed from raw counts, threshold
interrupt) from stock symbols and footprints.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

I2C command/register access with the SMBus-style command byte, integrating
light on two photodiode channels (visible+IR and IR-only), the empirical
lux formula over the channel ratio (fixed-point exercise), and a
programmable threshold interrupt for event-driven design.

## Design

- Broadcom APDS-9301-020 (chipscale, `OptoDevice:Broadcom_APDS-9301`),
  100 nF decoupling.
- **Address (ADR_SEL, JP3):** 1-2 GND = 0x29 (default), 2-3 VDD = 0x49,
  float = 0x39 — floating requires JP3 fully open, i.e. cut the factory
  1-2 bridge and bridge nothing.
- **INT** is open-drain: 10 kΩ pull-up on-module (R3), then 100 Ω series
  (R4) to PMOD pin 1 as `LIGHT_INT`.
- 4.7 kΩ bus pull-ups through JP1 (SDA) / JP2 (SCL), fitted by default;
  cut when another module on the chain provides the pull-ups.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | LIGHT_INT | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Remaining for release

- [ ] PCB layout (light aperture over U1 — no silk/mask obstruction), DRC,
      fab outputs
- [ ] `hdl/`: I2C master core, APDS-9301 controller + lux math, testbench,
      ECP5 demo
- [ ] BOM export and availability check, design-review checklist
