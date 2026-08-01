# AXS-021 — Ultrasonic ranger carrier PMOD module

Catalog #21 in the AruviX sensor line (`../README.md`), level **L2**
(trigger/echo pulse timing).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Pure counter/FSM timing: emit a 10 µs TRIG pulse, then measure the ECHO
high time (≈58 µs per cm) and convert to distance in fabric.

## Design

This is a **carrier**: the transducer pair stays a plug-in module. J2 is a
1×4 socket in HC-SR04 pin order (VCC / Trig / Echo / GND) sized for the
**Adafruit RCWL-1601**, the 3.3 V version of the HC-SR04.

> **Warning:** classic 5 V-only HC-SR04 modules must not be fitted. The
> carrier provides a 3.3 V rail only, and a 5 V ECHO would stress the host
> even through the series resistor.

- 100 Ω series on the ranger-driven ECHO line.
- 10 kΩ pull-down on TRIG so an unconfigured host pin can't false-trigger.
- 10 µF reservoir for the transmit-burst current draw.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | TRIG | ECHO | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm outline — socket + plug-in clearance), DRC, fab
- [ ] `hdl/`: trigger/echo timer core, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
