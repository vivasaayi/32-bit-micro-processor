# AXS-036 — HX711 load cell ADC PMOD module

Catalog #36 in the AruviX sensor line (`../README.md`), level **L2**
(bit-bang timing). The ubiquitous **HX711** 24-bit sigma-delta bridge ADC,
with a Phoenix terminal block for a 4-wire load cell.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A protocol that is neither SPI nor I2C — just two wires and timing rules:

- Data-ready is signalled by DOUT falling while PD_SCK is low (poll it).
- The host then bit-bangs 25, 26 or 27 PD_SCK pulses: 24 data bits MSB
  first, and the *total clock count* selects the next conversion's input
  and gain (25 = ch A ×128, 26 = ch B ×32, 27 = ch A ×64).
- PD_SCK held high longer than 60 µs powers the chip down — a great
  "your pulse widths matter" lesson for an FSM with a cycle counter.

## Design

- HX711 (Avia, SOIC-16) in the datasheet **3.3 V no-external-regulator**
  configuration: VSUP = AVDD = DVDD = 3V3, VFB to GND, BASE open, so the
  load-cell excitation is the 3V3 rail (ratiometric — the bridge and the
  reference track).
- VBG bypassed with 100 nF; AVDD gets 100 nF + 10 µF bulk, DVDD 100 nF.
- XI to GND selects the internal oscillator; XO open.
- RATE strap JP1: 1-2 = GND = 10 Hz (default), 2-3 = DVDD = 80 Hz.
- Channel A only; unused INB+/INB− grounded.
- J2 = Phoenix MKDS 1,5/4-5,08 terminal: E+ (red), E− (black), A+ (green),
  A− (white) — standard 4-wire load-cell colors.
- Sensor-driven DOUT passes 100 Ω; PD_SCK has a 10 k pull-down so an
  unconfigured host cannot float the part into power-down.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | DOUT | PD_SCK | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (keep INA± routing short/symmetric, analog pour), DRC, fab
- [ ] `hdl/`: HX711 bit-bang FSM with tare + scale, ECP5 demo
- [ ] BOM export and availability check (HX711 sourcing), design review
