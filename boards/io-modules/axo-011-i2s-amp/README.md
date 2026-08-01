# AXO-011 — MAX98357A I2S class-D amplifier PMOD module

Catalog #11 in the AruviX output line (`../README.md`), level **L4** (I2S).
Completes the audio path the I2S mics (axs-028/029) started: record → filter
in fabric → play back. A **MAX98357A** PCM-input class-D mono amplifier
drives a speaker terminal directly — no analog signal chain to build.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The transmit side of I2S (`i2s_tx` core): LRCLK/BCLK generation, 16/32-bit
frames, and closing the record→DSP→playback loop against axs-028. The amp
auto-detects the BCLK/LRCLK ratio (8–96 kHz sample rates, BCLK ≤ 12.288 MHz).

## Design

- MAX98357AETE+T, TQFN-16 (stock symbol `Audio:MAX98357A`, stock footprint
  `Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm` — verified).
- PMOD **Type 7 exactly per `../../pmod-common/PMOD-SPEC-NOTES.md`**: the
  host drives the DAC-data slot on pin 2; the ADC slot (pin 3) is NC.
- **Runs from PMOD 3V3 — no external rail.** A bridged class-D gives ~1.4 W
  into 4 Ω at 3.3 V (the ~3.2 W headline needs 5 V, per the datasheet output
  power curves) — plenty for the lesson. Sustained full-scale sine into 4 Ω
  would exceed the ~100 mA PMOD guidance; music/speech duty cycles are fine.
- **SD_MODE strap (JP1 + R1):** the pin has an internal 100 kΩ pull-down and
  selects mode by voltage: <0.16 V shutdown, 0.16–0.77 V **(L+R)/2**,
  0.77–1.4 V right, >1.4 V left. Default JP1 1-2 routes SD_MODE through
  R1 = 1 MΩ to 3V3 → 0.30 V = **(L+R)/2 mono** (send a normal stereo frame,
  the amp mixes). JP1 2-3 = GND = hard shutdown. Fit R1 = 220 k for RIGHT
  (1.03 V) or 100 k for LEFT (1.65 V).
- **GAIN strap (JP2, open 3-way):** datasheet table — 100 k→GND 15 dB, GND
  12 dB, **open 9 dB (default)**, VDD 6 dB, 100 k→VDD 3 dB. Bridge 1-2 for
  12 dB, 2-3 for 6 dB; the 15/3 dB corners need a hand-fitted 100 k.
- Speaker: J2 screw terminal, **bridge-tied load — never ground either
  terminal, never share speaker returns**.
- 100 nF + 10 µF on VDD (datasheet pair). Exposed pad to GND.
- Library note: the stock symbol types the exposed pad `unspecified`, which
  trips a pin-type ERC warning against power-input GND; the generator
  retypes that one pin `passive` in the embedded copy (electrically true —
  it is a passive ground/thermal connection). Geometry is untouched.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | LRCLK | DIN (host out) | NC | BCLK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (short/wide speaker traces, EP thermal vias), DRC, fab outputs
- [ ] `hdl/`: i2s_tx core + WAV/sine playback demo, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
