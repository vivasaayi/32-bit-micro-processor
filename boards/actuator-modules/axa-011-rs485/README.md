# AXA-011 — RS-485 node PMOD module

Catalog #11 in the AruviX actuator line (`../README.md`), level **L3**.
**MAX3485** 3.3 V half-duplex RS-485 transceiver — the pragmatic multi-drop
bus for robots that just need to work.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

UART framing in fabric plus the half-duplex skill: driver-enable turnaround.
The fabric asserts DE for exactly the frame it transmits, releases the bus
before the reply, and the whole class shares one cable pair. Scope the
turnaround dead time; count bit times.

## Design

- MAX3485ESA+ (Analog Devices/Maxim, SOIC-8). 3.3 V supply from the PMOD —
  this module has no external power terminal (a transceiver is a logic-class
  load, well under the PMOD's ~100 mA budget).
- Bus terminal J2: 1x03 screw terminal **A / B / GND** (carry the GND
  reference in the cable on long runs).
- **Receiver-enable scheme:** ~RE is jumpered.
  - **JP1 (bridged, default): DE drives ~RE** — transmitting mutes the
    receiver, no local echo. One host pin (PMOD 1) does the turnaround.
  - **JP2 (open):** cut JP1 and bridge JP2 to drive ~RE from PMOD 4
    independently (leave the receiver on while transmitting for a
    local-echo self-test, or force-listen).
- DE has a 10 k pull-down: an unconfigured host means the node listens.
- RO (transceiver-driven) passes R1 100 Ω to PMOD 3 (line rule).
- **Termination JP3 (open, default):** 120 Ω across A/B. Bridge at the two
  physical ends of the bus only.
- **Failsafe bias JP4/JP5 (open, default):** 560 Ω A→3V3 and B→GND. Bridge
  both at exactly one node per bus. The MAX3485 receiver failsafe covers
  *open* inputs only — an idle *terminated* bus floats to 0 V differential
  and chatters without this bias (that is the failsafe lesson).
- PMOD map uses spec-1.2.0 **Type 3 UART** positions: pin 2 TXD, pin 3 RXD,
  with DE in the pin-1 CTS slot and the ~RE override in the pin-4 RTS slot.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | DE | TXD | RXD | ~RE override | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

Note: `generate_design.py` locally patches the shared emitter's derived-
symbol flattening (empty child Footprint must inherit the parent's, matching
KiCad's `Flatten()` rule) so the embedded MAX3485 matches the library copy.

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm actuator outline), DRC, fab outputs
- [ ] `hdl/`: UART + DE turnaround controller, self-checking testbench, two-node ECP5 demo
- [ ] BOM export and availability check, design-review checklist
