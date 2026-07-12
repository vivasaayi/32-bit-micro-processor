# AXS-005 — Rotary encoder PMOD module

Catalog #5 in the AruviX sensor line (`../README.md`), level **L2** (GPIO,
quadrature decode + debounce). An **Alps EC11E15244G1** rotary encoder
(30 detents, 15 pulses/rev) with integral push switch.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Quadrature: A leads B clockwise, B leads A counter-clockwise — build the
decoder state machine, count detents, and handle the hard-bouncing shaft
switch. **The main debouncing is the fabric lesson**: the on-board 10 nF
caps on A/B are only a light snub taking the RF edge off the contacts;
synchronizers plus a debounce state machine (or counters) belong in HDL.

## Design

- EC11E common pin C and switch pin S2 tie to GND; A, B, and S1 idle high
  through 10 kΩ pull-ups and go low as the contacts close.
- All three module-driven lines pass 100 Ω series resistors.
- 10 nF (GRM188R71H103KA01D) from A and B to GND as contact snubbers; with
  the 10 k pull-up that is ~0.1 ms — deliberately not a full RC debounce.
- No decoupling cap: the module carries no IC.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ENC_A | ENC_B | ENC_SW | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline, knob clearance), DRC, fab outputs
- [ ] `hdl/`: synchronizer + debouncer + quadrature decoder, testbench, demo
- [ ] BOM export and availability check, design-review checklist
