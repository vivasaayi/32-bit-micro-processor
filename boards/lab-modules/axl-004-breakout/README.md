# AXL-004 — Protocol breakout / exerciser PMOD module

Catalog #4 in the AruviX lab line (`../README.md`), level **L1**.
The **sacrificial first-lab board** — every signal visible, every mistake
survivable. Cheapest board in the catalog; include one in every kit.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Nothing by itself — and that is the point. It sits between the host and any
module under test so students can clip the logic-analyzer pod (AXL-001) onto
J3 and *watch* their first I2C/SPI/UART transactions, and so the first
miswired lab burns a 100 Ω resistor instead of an FPGA pin.

## Design

- J1 PMOD plug → 100 Ω series on **all 8 signals** → J2 PMOD **socket**
  (female 2×06, `Conn_02x06_Odd_Even` +
  `PinSocket_2x06_P2.54mm_Vertical`, both stock-verified) where the module
  under test plugs in.
- Plug and socket pin maps mirror per the PMOD spec
  (`../../pmod-common/PMOD-SPEC-NOTES.md`): the host receptacle numbering is
  the mirror image of the plug, so module pin N meets host pin N and J2
  uses the identical PMOD-logical map as J1.
- Every DUT-side signal also lands on J3, a labeled 1×10 probe header
  (8 signals + GND + 3V3). Silkscreen labels = schematic net names.
- 3V3/GND pass straight through (no series). No ICs → no decoupling.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| J1 (host) | SIG1 | SIG2 | SIG3 | SIG4 | GND | 3V3 | SIG5 | SIG6 | SIG7 | SIG8 | GND | 3V3 |
| J2 (DUT) | DUT1 | DUT2 | DUT3 | DUT4 | GND | 3V3 | DUT5 | DUT6 | DUT7 | DUT8 | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (plug and socket on opposite edges), DRC, fab outputs
- [ ] Pin socket/header MPNs (right-angle socket for edge mount)
- [ ] BOM export and availability check, design-review checklist
