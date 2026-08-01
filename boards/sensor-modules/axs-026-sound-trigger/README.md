# AXS-026 — Sound trigger PMOD module

Catalog #26 in the AruviX sensor line (`../README.md`), level **L1** (GPIO).
Electret capsule → **MAX9814** microphone amplifier with AGC → **LMV7219**
comparator with a trimmer-set threshold. The FPGA sees a clean digital
`SOUND` pulse; the raw analog amplifier output is also brought out for
scope probing.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The simplest possible sensor contract: a GPIO edge. Debouncing/re-trigger
suppression in fabric, pulse stretching, and — via `SOUND_RAW` on a scope —
what the comparator actually thresholds. The AGC makes the trigger respond
to transients (claps, knocks) rather than absolute loudness.

## Design

- CUI CMC-4013-SMT electret capsule, biased from the MAX9814's low-noise
  MICBIAS output through 2.2 kΩ (datasheet typical application), AC-coupled
  100 nF into MICIN.
- MAX9814ETD+ (TDFN-14) per the datasheet typical application: 470 nF on
  MICBIAS, CT and BIAS, 2.2 µF on CG, 1 µF + 100 nF on VDD. SHDN and TH to
  3V3; A/R strapped to GND (attack:release 1:500 — fast release suits
  trigger use).
- Gain strap JP1 (3-pad solder jumper): 1-2 bridged = 50 dB (default),
  2-3 = 40 dB, both open = 60 dB.
- LMV7219M5 comparator: +in is the 1 µF AC-coupled amp output biased to
  half-rail by 2 × 100 kΩ; −in is the wiper of Bourns TC33X 10 kΩ trimmer
  RV1. Push-pull output, no pull-up needed.
- Module-driven `SOUND` and `SOUND_RAW` pass 100 Ω series resistors.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | SOUND | SOUND_RAW | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: edge detector + pulse stretcher, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
