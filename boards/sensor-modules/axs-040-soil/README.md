# AXS-040 — Capacitive soil-moisture carrier PMOD module

Catalog #40 in the AruviX sensor line (`../README.md`), level **L3**
(SPI ADC readout of an analog probe).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Bridging the analog world with the smallest possible ADC. The capacitive soil
probe outputs a slow analog voltage; an on-carrier **ADS7042** (12-bit, SAR,
SPI) digitizes it. The ADS7042 has no configuration registers at all: drop
~CS, clock 16 SCLKs, read 12 bits — the gentlest possible first
analog-acquisition core, plus practical lessons in RC input filtering and
averaging a noisy, slow-settling sensor.

## Design

- J2 = 1×3 pin socket for a 3.3 V analog capacitive soil probe (v1.2 style):
  **1 VCC, 2 GND, 3 AOUT**. Probe breakouts vary — **check the order against
  your probe before plugging in**, and use one specified for 3.3 V operation.
- AOUT → **RC 1k + 10 nF** → ADS7042 AINP; AINM tied to GND (single-ended).
  The RC pair doubles as anti-alias filter and SAR charge reservoir.
- 100 Ω series on the ADC-driven SDO line.
- ADC decoupling 100 nF + 1 µF at U1; 100 nF + 10 µF at the probe socket.
- Full scale = AVDD = 3.3 V (the ADS7042 uses its supply as reference).
- PMOD Type 2 SPI, read-only (no MOSI — pin 2 NC).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | NC | MISO | SCK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

Part choice: ADS7042IDCUR (VSSOP-8/DCU, stock KiCad symbol
`Analog_ADC:ADS7042xDCU` and footprint `Package_SO:VSSOP-8_2.3x2mm_P0.5mm`).

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (keep the RC filter and ADC decoupling at the pins), DRC, fab
- [ ] Verify probe VCC/GND/AOUT order against a purchased probe
- [ ] `hdl/`: SPI master, ADS7042 frame unpack, moving-average filter,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
