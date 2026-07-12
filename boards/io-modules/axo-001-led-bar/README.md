# AXO-001 — LED bar + traffic light PMOD module

Catalog #1 in the AruviX output line (`../README.md`), level **L1** (GPIO).
The first-blinky board: the module a student plugs in before anything else.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Driving outputs at all: first blinky, binary up/down counters on the 8-bit
bar, PWM dimming, Knight Rider chasers — and a traffic-light state machine,
all on one Type 1 PMOD.

## Design decision: 8 pins, 11 LEDs, two lessons

- The bar is **8 discrete 0603 green LEDs** (Kingbright APT1608SGC), not a
  10-segment bar-graph package: discrete 0603s use a stock KiCad footprint,
  are cheaper, and an 8-bit bar matches an 8-pin PMOD byte exactly.
- The 3 traffic LEDs — red APT1608SURCK, yellow APT1608SYCK, green
  APT1608SGC — are wired **in parallel with bar segments 0-2**, each through
  its **own** 330 Ω ballast resistor. PMOD pins 1-3 therefore drive the
  traffic head AND the bar LSBs at the same time. That sharing is
  documented on the schematic and is itself the lesson: one net, two loads,
  independent ballast so brightness stays per-LED.
- Every line is host-driven: `pin → 330 Ω → LED → GND` (~3–5 mA per LED at
  3.3 V; ≤ 2 LEDs per pin, well within an ECP5 I/O). No module-driven lines,
  so the sensor line's 100 Ω series-resistor rule does not apply beyond the
  ballast resistors.
- 11 LEDs + 11 resistors total; no ICs, so no decoupling required.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | BAR0 +TRAF_R | BAR1 +TRAF_Y | BAR2 +TRAF_G | BAR3 | GND | 3V3 | BAR4 | BAR5 | BAR6 | BAR7 | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (traffic head grouped and silkscreened R/Y/G), DRC, fab outputs
- [ ] `hdl/`: blinky, counter, PWM dimmer, chaser, traffic-light FSM demos
- [ ] BOM export and availability check, design-review checklist
