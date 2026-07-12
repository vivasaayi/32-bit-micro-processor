# AXS-046 — GPS/GNSS carrier PMOD module

Catalog #46 in the AruviX sensor line (`../README.md`), level **L3**
(UART, NMEA parsing, PPS timing).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A UART receiver in fabric, streaming NMEA sentence parsing (a nice
character-FSM exercise), and using the 1 Hz PPS edge as a precision time
reference — e.g. disciplining a fabric counter against it.

## Design

This is a **carrier** for a 3.3 V GPS breakout (ATGM336H-class) on a 1×5
socket: **3V3 / RX / TX / PPS / GND**. Breakout pin orders vary — check
against the J2 silkscreen before plugging in. A fully SMT carrier with the
castellated ATGM336H footprint is deferred until that footprint is verified
against the vendor drawing.

- 100 Ω series on the module-driven TX and PPS lines.
- 10 µF reservoir for acquisition current at the socket.
- TXD/RXD are named from the host FPGA's viewpoint; PPS rides in the PMOD
  Type 3 CTS position (pin 1).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | PPS | TXD | RXD | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm outline — socket + antenna clearance), DRC, fab
- [ ] `hdl/`: UART RX core, NMEA parser, PPS-disciplined counter, testbench,
      ECP5 demo
- [ ] BOM export and availability check, design-review checklist
