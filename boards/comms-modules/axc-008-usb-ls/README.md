# AXC-008 — USB low-speed soft-host lab PMOD module

Catalog #8 in the AruviX comms line (`../README.md`), level **L5** (2× GPIO).
The famous "USB in pure fabric" project: a bit-banged USB 1.1 **low-speed
host** (1.5 Mbit/s) built from nothing but a USB-A socket, resistors, and
an ESD array. Zero-cost hardware, maximum bragging rights.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The whole LS host SIE in fabric: NRZI encode/decode, bit stuffing,
CRC5/CRC16, SE0 keep-alives, SETUP/IN transactions, then HID report parsing
from a real keyboard or mouse. The PS/2 module (`axo-016`) is the warm-up;
`usb_ls_host` in `pmod-common/hdl` is the deliverable core.

## Design

- USB-A receptacle: stock `Connector:USB_A` symbol + verified THT footprint
  `Connector_USB:USB_A_Molex_67643_Horizontal` (Molex 67643-2910).
- D−/D+ to PMOD pins 1/2 through **68 Ω** series elements (bidirectional
  source impedance; FPGA drives 0/1 to transmit, tristates to receive).
- **15 k pull-downs on both D lines** on the connector side — the host-side
  idle state per USB LS; the device's own 1.5 k pull-up on D− overrides
  them to signal low-speed attach.
- USBLC6-2SC6 ESD array (stock, verified) across D+/D− and VBUS.
- **VBUS:** external 5 V screw terminal J3 → R5 **0 Ω link** → USB-A VBUS,
  with 100 nF + 10 µF at the socket. No polyfuse: no fuse/polyfuse footprint
  could be verified as the right stock part, so rev 1 uses the 0R link —
  replace with a 200 mA polyfuse at layout if one is qualified. GND is
  common with the PMOD. **Never feed VBUS from the PMOD** (3.3 V rail,
  ~100 mA budget).
- 3.3 V FPGA signaling on D± behind 68 Ω is the standard hobby-host
  arrangement for LS; noted in the schematic for the HDL lab text.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7–10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | D− (68R) | D+ (68R) | NC | NC | GND | 3V3 | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (USB-A at the far edge, short matched D± stubs), DRC, fab
- [ ] Qualify a 200 mA polyfuse to replace R5
- [ ] `hdl/`: `usb_ls_host` bit-banged SIE + HID demo, golden-model
      testbench per the line release bar
- [ ] BOM export and availability check, design-review checklist
