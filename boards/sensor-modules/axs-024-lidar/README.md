# AXS-024 — TFmini-S lidar carrier PMOD module

Catalog #24 in the AruviX sensor line (`../README.md`), level **L3**
(UART, binary frame parsing).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A UART receiver in fabric on a fast (115200 baud) binary stream: sync on the
0x59 0x59 header, extract 16-bit distance and signal strength, verify the
checksum — a compact frame-sync + checksum FSM lesson, plus a first honest
encounter with mixed 5 V / 3.3 V system design.

## The 5 V requirement (read this first)

**The TFmini-S is a 5 V-powered sensor.** It draws ~140 mA average with ~200 mA
peaks — far beyond what the PMOD 3V3 rail should supply, and at the wrong
voltage anyway. This carrier handles it honestly:

- **J3 (screw terminal) takes external 5 V** on the `EXT_5V` net; its ground
  terminal is common with the PMOD ground plane. Feed it from a bench supply
  or USB 5 V.
- The TFmini-S **UART logic is 3.3 V** (the datasheet I/O is 3.3 V LVTTL), so
  its TX goes to the PMOD directly through the standard 100 Ω series resistor
  and the host TXD drives the lidar RX directly.
- **Never feed 5 V into any PMOD pin.** The only 5 V on this board is between
  J3 and the J2 supply pin.

## Design

- J2 = JST GH 4-pin horizontal (SM04B-GHS-TB), matching the TFmini-S pigtail:
  **1 +5V, 2 RXD (into lidar), 3 TXD (out of lidar), 4 GND**. Verify the
  pigtail wire order against the Benewake manual before first power-up.
- 100 Ω series (R1) on the lidar-driven TX line.
- 100 nF + 10 µF decoupling on the `EXT_5V` feed at the connector.
- PMOD Type 3 UART; TXD/RXD named from the host FPGA's viewpoint.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | TXD | RXD | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (screw terminal + GH connector placement, 5 V keep-out from
      PMOD edge), DRC, fab
- [ ] Pin the exact Phoenix MKDS 1,5/2-5,08 orderable part (MPN is `TBD:`)
- [ ] Verify TFmini-S pigtail pin order against a physical unit
- [ ] `hdl/`: UART RX core, frame parser, checksum, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
