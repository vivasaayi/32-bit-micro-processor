# AXS-027 — SPH0641LU4H-1 PDM microphone PMOD module

Catalog #27 in the AruviX sensor line (`../README.md`), level **L4** (PDM).
Uses the Knowles **SPH0641LU4H-1** instead of the catalog's original
MP34DT06, which has no stock KiCad assets; it is the same 1-bit-PDM part
class, so the CIC-decimator lesson is unchanged.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The CIC-filter lesson: the host drives CLK at 1–3.2 MHz, the mic returns a
1-bit PDM stream, and the fabric builds the CIC decimator plus the
droop-compensation FIR that recovers PCM audio. (The SPH0641LU4H-1 also has
an ultrasonic mode up to 4.8 MHz for a stretch exercise.)

## Design

- SPH0641LU4H-1, Knowles LGA-5, bottom port. 3V3 with 100 nF decoupling
  close to the mic.
- Mic-driven DATA passes through a 100 Ω series resistor.
- JP1 straps SELECT: 1-2 (default) = GND → the mic drives DATA during the
  **clock-LOW half-cycle** and tri-states during clock-high; 2-3 = VDD →
  clock-high half. Two mics strapped oppositely can share one DATA line
  (stereo PDM).

Custom PMOD map (documented here because it is neither a Digilent SPI nor
I2C type — PDM is just clock out, data in):

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | DATA | NC | CLK | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline; bottom-side port hole kept clear of
      paste and copper pour), DRC, fab outputs
- [ ] `hdl/`: PDM clock generator, CIC decimator + compensation FIR,
      testbench, ECP5 level-meter demo
- [ ] BOM export and availability check, design-review checklist
