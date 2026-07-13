# AXC-007 — CP2102N USB-UART console PMOD module

Catalog #7 in the AruviX comms line (`../README.md`), level **L1** (UART +
RTS/CTS). Every AruviOS session needs a console; owning this board makes
kits self-contained instead of assuming a random USB dongle. Ships in
Phase A with every kit.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The kit's first blinky-to-shell moment: UART at up to 3 Mbaud with real
RTS/CTS flow control, and (as an L1 board) a clean example of USB-C UFP
wiring and bus-powered design.

## Design

- **CP2102N-A02-GQFN28** (stock symbol `CP2102N-Axx-xQFN28`).
- USB-C: exact stock pair proven on `boards/usb-c-5v-breakout` —
  `Connector:USB_C_Receptacle_USB2.0_16P` + GCT USB4105 footprint — with
  5.1 k CC pull-downs (UFP). USBLC6-2SC6 ESD array on D+/D− (stock,
  verified). SBU pins open, shield to GND.
- **Bus-powered per the CP2102N datasheet power-configuration section:**
  VREGIN and the VBUS-sense pin tie to USB VBUS; the internal regulator's
  3.3 V comes out on VDD (10 µF + 100 nF on both VREGIN and VDD).
  **Package deviation from the module spec, documented:** the QFN28 package
  has **no separate VIO pin** (VIO exists only on QFN32) — the datasheet's
  bus-powered config for this package runs the I/O at VDD = 3.3 V, which
  satisfies the "VIO must be 3.3 V" requirement by construction.
- **Why no 5 V (and no back-feed) reaches the PMOD:** VBUS stops at
  VREGIN/VBUS-sense and the ESD array; the UART pins swing at the internal
  3.3 V VDD; and VDD connects to nothing but U1's own decoupling — it is
  deliberately isolated from the PMOD 3V3 rail, so USB power can never
  drive the host rail and the host rail never powers U1.
- **Direction naming (host FPGA = DTE):** CP2102N TXD carries data toward
  the FPGA → PMOD pin 3 RXD via 100 Ω; FPGA TXD (PMOD pin 2) → CP2102N RXD.
  Flow control crossed the same way: CP ~RTS → 100 Ω → PMOD pin 1 CTS;
  FPGA RTS (PMOD pin 4) → CP ~CTS. Module-driven lines carry the 100 Ω.
- ~RST: 10 k pull-up to CP_VDD (over the internal pull-up). Status LEDs on
  GPIO: skipped for rev 1. Charger-detect (CHREN/CHR0/CHR1) unused.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7–10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | CTS | TXD | RXD | RTS | GND | 3V3 | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (USB-C at the far edge, matched D± pair), DRC, fab outputs
- [ ] Confirm default CP2102N OTP config (no reprogramming needed for
      115200-8N1 enumeration)
- [ ] `hdl/`: UART + flow-control loopback demo, AruviOS console bring-up
- [ ] BOM export and availability check, design-review checklist
