# AXA-010 — CAN bus node PMOD module

Catalog #10 in the AruviX actuator line (`../README.md`), level **L4**.
Microchip **MCP2542WFD** CAN FD transceiver — deliberately *only* a
transceiver. No MCP2515, no controller silicon.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The CAN controller lives in fabric — that is the lesson. Bit stuffing,
CRC-15, arbitration (dominant/recessive, lose-and-retry), ACK slots and
error frames are all implemented in the `can_ctrl` HDL core; the MCP2542WFD
only converts TXD/RXD to the differential pair. When two nodes arbitrate on
a scope, you see your own state machine win or yield.

## Design

- MCP2542WFD-E/MF (Microchip, DFN-8 3×3 mm). CAN FD up to 8 Mbps,
  wake-on-CAN standby.
  - The stock library only carries the DFN (xMF) symbol/footprint pair, so
    the /MF package is used rather than the SOIC /SN named in the catalog
    sketch — same die, same pinout function.
- **Supply split per the line rule:** VDD needs 4.5–5.5 V, so it enters on
  the J2 screw terminal (net `V5_CAN`, PWR_FLAGged). VIO ties the logic
  interface to the PMOD 3.3 V — RXD/TXD swing 3.3 V, no level shifting.
- **STBY polarity (checked against the datasheet): HIGH = standby.** R2
  10 k pull-down keeps the node in normal mode by default; the host drives
  PMOD 1 high to enter wake-on-bus standby.
- RXD is transceiver-driven and passes R1 100 Ω (line rule).
- Bus terminal J3: 1x03 screw terminal **CANH / CANL / GND**.
- **Split termination:** 2× 60.4 Ω 1% in series (120 Ω differential) with
  4.7 nF from the midpoint to GND (common-mode filter). Each leg sits
  behind a solder jumper (JP1/JP2), **bridged by default = terminated**.
  Cut both to make a stub node: only the two physical ends of a CAN bus
  terminate; a terminated mid-bus stub ruins the bit-level waveforms —
  scope it and see.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | STBY | TXD | RXD | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm actuator outline, keep H/L pair short and symmetric), DRC, fab outputs
- [ ] `hdl/`: `can_ctrl` core (Phase C of the shared HDL library), self-checking testbench, two-node ECP5 demo
- [ ] BOM export and availability check, design-review checklist
