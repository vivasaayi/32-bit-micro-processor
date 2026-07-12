# AXS-045 — MQ-series combustible-gas carrier PMOD module

Catalog #45 in the AruviX sensor line (`../README.md`), level **L3**
(SPI ADC + 5 V domain handling).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Reading a genuinely awkward legacy sensor safely. The MQ-2 breakout is a
5 V part with a 0–5 V analog output and a comparator digital output that
pulls to 5 V on cheap boards. The carrier demonstrates three standard
defenses: an external supply domain, a resistive divider into an ADC, and a
Schottky rail clamp — then digitizes with the same ADS7042 SPI pattern as
AXS-040.

## The 5 V requirement (read this first)

**The MQ heater requires external 5 V on the J3 screw terminal** (~150 mA
*continuous* — MQ sensors run hot by design and need minutes of warm-up
before readings settle). J3 ground is common with the PMOD ground plane.
Never feed 5 V into any PMOD pin.

## Design

- J2 = 1×4 pin socket for a common MQ-2 comparator breakout:
  **1 VCC (5 V), 2 GND, 3 DO, 4 AO**. Breakout pin orders vary —
  **verify against your board's silkscreen before fitting.**
- **AO path:** 10 k / 18 k divider (5 V × 18/28 = 3.21 V < 3.3 V full scale),
  then RC 1 k + 10 nF into the ADS7042 AINP; AINM to GND. Multiply the ADC
  reading by 28/18 in fabric to recover the 0–5 V breakout level.
- **DO path (danger handled):** DO pulls up to VCC = 5 V on cheap breakouts.
  It passes a **10 k series resistor (R4)** into a **BAT54S** series-Schottky
  pair (COM = `GAS_DO`, A→GND, K→3V3), clamping the PMOD-side net to the
  3.3 V rails. Net `GAS_DO` lands on PMOD pin 2. Do not bypass R4/D1.
- 100 Ω series on the ADC-driven SDO line.
- ADC decoupling 100 nF + 1 µF (3V3); socket decoupling 100 nF + 10 µF
  (`EXT_5V`).
- PMOD Type 2 SPI for the ADC, DO as a GPIO input in the MOSI position.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | GAS_DO | MISO | SCK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

Part substitutions vs. the module spec sketch: the spec explored a zener
clamp (BZT52 3V6 / 3V3 + large series R) before settling on
**10 k series + BAT54S to 3V3/GND**, which clamps harder with less leakage
spread; that is what is implemented. The KiCad `Diode:BAT54S` symbol's stock
footprint is **SOT-23** (BAT54S,215 is a SOT-23 part — a SOD-323 footprint
would not fit this 3-pin device).

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (heater current path, clamp next to the PMOD edge), DRC, fab
- [ ] Pin the Phoenix terminal orderable part (MPN is `TBD:`)
- [ ] Verify MQ-2 breakout pin order against a purchased board
- [ ] `hdl/`: SPI master + ADS7042 unpack, warm-up timer, threshold logic,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
