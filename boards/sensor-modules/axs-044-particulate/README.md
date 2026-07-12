# AXS-044 — PMS5003 particulate-matter carrier PMOD module

Catalog #44 in the AruviX sensor line (`../README.md`), level **L3**
(UART, fixed binary frames).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Air-quality sensing over a fixed-format binary UART: the PMS5003 streams
32-byte frames (start 0x42 0x4D, PM1.0/PM2.5/PM10 in two calibrations,
particle-count bins, 16-bit checksum) at 9600 baud. Plus power-mode control:
SET (sleep) and RESET are host GPIOs on this carrier.

## The 5 V requirement (read this first)

**The PMS5003 is 5 V-powered** — its internal fan needs 5 V and draws roughly
100 mA. Like AXS-024, this carrier takes **external 5 V on the J3 screw
terminal** (`EXT_5V` net) with its ground common to the PMOD ground plane.
The sensor's **UART/SET/RESET logic is 3.3 V** (internally regulated), so the
signal lines go to the PMOD directly. Never feed 5 V into any PMOD pin.

## J2 pin-numbering warning

The PMS5003 mates through a 1.27 mm 2×5 connector on its supplied cable. J2
is wired so that **KiCad pad N = PMS5003 connector pin N**:

| PMS pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Function | VCC 5V | VCC | GND | GND | RESET | NC | RX | NC | TX | SET |

The generic KiCad 2×5 header footprint numbers pads odd/even by row, which
happens to place pin 1/2 at the same end as the Plantower drawing — but the
mating orientation depends on the shrouded header and cable used.
**Flagged for verification before fab:** confirm pad-N-to-pin-N against the
physical connector, cable, and a purchased PMS5003.

## Design

- 100 Ω series (R1) on the sensor-driven TX line.
- SET and RESET pulled up to 3V3 with 10 k on-module (sensor runs and stays
  out of reset if the host leaves pins 1/7 unconfigured); both are optionally
  host-driven on PMOD pins 1 (`PM_SET`) and 7 (`PM_RESET_N`).
- 100 nF + 10 µF on the `EXT_5V` feed (fan start-up).
- PMOD Type 4 UART + control extras.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | PM_SET | TXD | RXD | NC | GND | 3V3 | PM_RESET_N | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab
- [ ] Pin the 1.27 mm 2×5 shrouded header and the Phoenix terminal orderable
      parts (MPNs are `TBD:`)
- [ ] Verify J2 pad-to-pin mapping against a physical PMS5003 + cable
- [ ] `hdl/`: UART RX, frame parser + checksum, sleep/wake sequencing,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
