# AXS-032 — ADS1115 16-bit precision ADC PMOD module

Catalog #32 (`../README.md`), level **L3** (I2C, precision analog).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Real analog measurement from the FPGA: PGA setup, single-shot vs continuous
conversion, and the ALERT/RDY handshake — the general-purpose analog input
board for the whole line (potentiometers, LDRs, thermistors, soil probes).

## Design

- TI ADS1115 (TSSOP-10): 4 single-ended / 2 differential inputs on J2
  (AIN0–AIN3 + GND), PGA ±256 mV…±6.144 V.
- ALERT/RDY open-drain: 10 kΩ pull-up, 100 Ω series to PMOD 1.
- Address 0x48 (JP3 1-2, default) or 0x49 (2-3); the SDA/SCL address codes
  are not jumpered — note for multi-module buses.
- Inputs must stay within GND−0.3 V…VDD+0.3 V regardless of PGA gain.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout, HDL, BOM check, checklist.
