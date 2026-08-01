# AXO-015 — potentiometer + slider bank PMOD module

Catalog #15 in the AruviX output line (`../README.md`), level **L3**. The
"analog input fun" board: two rotary thumb pots and a real slide pot, all
digitized by an MCP3008.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Three continuously-variable human inputs: mixer faders, synth knobs (with
the DDS module axo-010), RGB color mixing on the LED bar, PID setpoint
twiddling. Same SPI ADC protocol as axs-031, so the HDL carries over.

## Part picks (verified against stock KiCad 9 libraries)

- **Rotary (RV1, RV2): Piher PT-10 vertical** — footprint
  `Potentiometer_THT:Potentiometer_Piher_PT-10-V10_Vertical` (stock,
  pads 1/2/3), MPN **PT10MV10-103A2020-S** (10 k linear). Chosen over the
  catalog's TC33X suggestion: the TC33X is a screwdriver trimmer, not
  finger-adjustable; the PT-10 vertical takes a thumbwheel/shaft.
- **Slide (RV3): a stock slide-pot footprint EXISTS** —
  `Potentiometer_THT:Potentiometer_Bourns_PTA2043_Single_Slide` (pads
  1/2/3 + MP), so the catalog's "substitute a third rotary" fallback is
  **not needed**. MPN **PTA2043-2015CPB103** (10 k linear, 20 mm travel).
  Symbol `Device:R_Potentiometer_MountingPin` carries the MP pad, tied to
  GND.
- **ADC: `Analog_ADC:MCP3008`** (8-ch 10-bit SPI, proven in axs-031),
  MCP3008-I/SL, SOIC-16.

## Channel plan

| MCP3008 | CH0 | CH1 | CH2 | CH3 | CH4–CH7 |
| --- | --- | --- | --- | --- | --- |
| Source | pot 1 | pot 2 | slider | spare on J3 (1×02, with GND) | grounded |

Each wiper passes **1 k + 10 nF** (fc ≈ 16 kHz) before its channel — scratch
filter plus SAR charge reservoir. CH4–CH7 are grounded so no SAR input ever
floats. VREF = VDD = 3V3: knob position maps linearly to the 10-bit scale.

Support parts per platform convention: 10 k `~CS` idle pull-up, 100 Ω on the
ADC-driven DOUT→MISO line, 100 nF on VDD and VREF + 1 µF bulk.

## PMOD pin map (Type 2 SPI)

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | CS_N | MOSI | MISO | SCK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (pots on the outer edge for finger clearance; slider travel axis along the board), DRC, fab outputs
- [ ] `hdl/`: reuse the axs-031 MCP3008 read core; 3-channel scan demo
- [ ] BOM export and availability check, design-review checklist
