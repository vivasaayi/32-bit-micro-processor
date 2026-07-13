# AXL-007 — I2C hub PMOD module (TCA9548A)

Catalog #7 in the AruviX lab line (`../README.md`), level **L3**. Solves I2C
address clashes when a class chains many identical modules — and is the
"why muxes exist" lesson.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Write one control byte to 0x70 to select a channel, then address the device
behind it as if it were alone on the bus. Two same-address sensors on two
channels is the classic demo.

## Design

- **TCA9548APWR** (TSSOP-24, stock symbol + footprint verified).
- Upstream: PMOD Type 6 extended (SCL/SDA on 3/4, repeated on 9/10) with
  the standard jumpered 4.7 kΩ pull-ups (JP1/JP2). ~RESET is host-driven
  directly on **PMOD 2** with a 10 kΩ default-run pull-up.
- Downstream: mux channels 0–3 feed 4× Qwiic sockets (JST
  `SM04B-SRSS-TB`, stock footprint verified; pinout 1 GND, 2 3V3, 3 SDA,
  4 SCL). **Each channel carries its own fixed 4.7 kΩ pull-up pair** —
  a deselected mux segment is electrically floating and cannot borrow the
  upstream pull-ups; without per-segment pull-ups the bus glitches on
  every channel switch (documented on the schematic as the lesson).
- A0–A2 strapped to GND → address **0x70**.
- Channels 4–7: `no_connect`, unused in rev 1 (four Qwiic sockets are what
  fits the 20 mm module outline); a rev-2 could bring them to pads.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | ~RESET | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: I2C master + mux-select lab, testbench
- [ ] BOM export and availability check, design-review checklist
