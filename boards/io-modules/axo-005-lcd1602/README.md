# AXO-005 — LCD1602 character LCD PMOD module

Catalog #5 in the AruviX output line (`../README.md`), level **L3**
(HD44780 parallel 4-bit). A **WC1602A** 16×2 character LCD (stock symbol and
footprint `Display:WC1602A` verified) running at 5 V from an external screw
terminal, with all six host signals buffered up to 5 V.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

- The HD44780 init dance (3× function-set, then 4-bit mode) and E-strobed
  nibble writes as an HDL timing FSM.
- Worst-case-delay design: this board is write-only, so the busy flag is
  replaced by datasheet timings (>1.52 ms clear/home, >37 µs otherwise).

## Design

- **Level shift is mandatory, not optional**: HD44780 VIH = 0.7·VDD =
  **3.5 V** at 5 V — host 3.3 V signals are not legal inputs. RS/E/D4–D7 go
  through a **74AHCT541** (SN74AHCT541DW, SOIC-20W, stock symbol/footprint
  verified) — one octal buffer covers all 6 lines; the 74AHCT125 alternative
  would need two packages. A6/A7 grounded, Y6/Y7 open, enables grounded.
- **R/W tied to GND (write-only)**: a read would make the LCD drive 5 V back
  through D4–D7 — into the 541's outputs (contention) and with no return
  shifter toward the host. Grounding R/W removes the hazard entirely.
- D0–D3 grounded: unused in 4-bit mode, and with R/W = GND they are always
  inputs, so grounding is safe.
- Contrast: 10 kΩ trimmer (Bourns TC33X-2-103E, stock footprint verified)
  across 5 V/GND, wiper → VO.
- Backlight: typical WC1602A LED backlight is ~4.2 V @ 120 mA from 5 V:
  R = (5.0 − 4.2)/0.12 = 6.7 → **6.8 Ω**, P = 0.8 V·0.12 A ≈ 0.1 W → 1206
  (0.25 W). JP1 solder jumper (bridged) in series — cut to disable and save
  ~120 mA.
- 100 nF at the 541 and LCD, 10 µF bulk on the 5 V feed. Extra PWR_FLAG on
  BL_A (net feeding the backlight power-input pin through the ballast).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | RS | E | D4 | D5 | GND | 3V3 | D6 | D7 | NC | NC | GND | 3V3 |

External power: J2 pin 1 = +5 V, pin 2 = GND (common with PMOD ground).
MPN note: the exact stocked WC1602A variant (backlight color/temperature
range) is `TBD` in the BOM fields.

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (LCD mounts above the module, 4× M2.5 holes), DRC, fab outputs
- [ ] `hdl/`: hd44780 4-bit FSM core + text demo, testbench, ECP5 demo
- [ ] BOM export (pin the WC1602A variant), design-review checklist
