# AXS-006 — DS18B20 1-Wire temperature PMOD module

Catalog #6 in the AruviX sensor line (`../README.md`), level **L2**
(microsecond pulse timing on a single open-drain wire).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The 1-Wire protocol is pure timing: 480 µs reset pulses, presence detection,
60 µs bit slots, and 64-bit ROM addressing — an ideal FPGA counter/FSM
exercise with no protocol hardware to lean on. With a second sensor on J2
the lesson extends to multi-drop ROM search.

## Design

- Onboard DS18B20U (µSOP-8), VDD wired (parasite power not used).
- 4.7 kΩ pull-up on the bus; **no series resistor on DQ** — the line is
  open-drain and the pull-up already limits fault current, so a series
  element would only degrade the shared bus edges.
- J2 (DNP, 1×3: 3V3 / OW / GND) accepts a second DS18B20 or a waterproof
  probe on the same bus.
- The host must drive OW only as open-drain: output 0 or release to input.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | OW | NC | NC | NC | GND | 3V3 | OW | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: 1-Wire master core, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
