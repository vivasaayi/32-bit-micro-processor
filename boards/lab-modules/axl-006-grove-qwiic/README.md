# AXL-006 — Grove + Qwiic adapter PMOD module

Catalog #6 in the AruviX lab line (`../README.md`), level **L1**. Opens the
Seeed (Grove) and SparkFun/Adafruit (Qwiic/STEMMA QT) ecosystems — resolves
the open ecosystem decision in the sensor-line README.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## Design

- **2× Qwiic**: JST `SM04B-SRSS-TB` horizontal —
  `JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal` is **stock, verified**.
  Standard Qwiic pinout: 1 GND, 2 3V3, 3 SDA, 4 SCL.
- **2× Grove**: the Grove/HY-2.0 socket is **confirmed not in the stock
  libraries** (line review finding). The stand-in is a generic
  `PinHeader_1x04_P2.00mm_Vertical` footprint, which is pin-compatible with
  HY-2.0 sockets. **Caveat:** the footprint has no shroud outline — add a
  courtyard/silk rectangle for the socket body manually at layout, before
  DRC.
  - Grove 1 = I2C, Seeed pin order: 1 SCL, 2 SDA, 3 VCC, 4 GND.
  - Grove 2 = GPIO: 1 D0, 2 D1, 3 VCC, 4 GND; D0/D1 go to PMOD 7/8
    through 100 Ω series resistors (either side may drive).
- One shared I2C bus: both Qwiic sockets + Grove 1 + PMOD 3/4 (repeated on
  9/10). **One** set of 4.7 kΩ pull-ups behind JP1/JP2 — cut when a plugged
  device already has pull-ups (most Qwiic boards do).
- 3.3 V only; 5 V Grove modules belong on AXL-005.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | NC | SCL | SDA | GND | 3V3 | D0 | D1 | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout + **manual Grove shroud courtyard/silk**, DRC, fab outputs
- [ ] Pin the HY-2.0 socket MPN (or promote a verified custom footprint)
- [ ] BOM export and availability check, design-review checklist
