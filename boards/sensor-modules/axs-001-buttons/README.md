# AXS-001 — Button & switch pack PMOD module

Catalog #1 in the AruviX sensor line (`../README.md`), level **L1** (GPIO).
The intended first board: read inputs, debounce in fabric, detect edges.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## Design

- Four Alps SKQGABE010 tactile buttons, **active low** (10 kΩ pull-up to
  3V3, button shorts to GND). No hardware debouncing on purpose — RC
  debouncing would defeat the lesson.
- One C&K JS102011SAQN SPDT slide switch between 3V3 and GND, so SLIDE
  always carries a defined level.
- Every module-driven line leaves through a 100 Ω series resistor
  (line-wide miswire-tolerance rule).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | BTN1 | BTN2 | BTN3 | BTN4 | GND | 3V3 | SLIDE | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: debouncer + edge detector cores, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
