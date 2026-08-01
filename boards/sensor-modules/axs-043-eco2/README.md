# AXS-043 — CCS811 eCO2/TVOC gas-sensor PMOD module

Catalog #43 in the AruviX sensor line (`../README.md`), level **L3** (I2C).
Uses the **CCS811** instead of the catalog's original ENS160: no stock
KiCad assets exist for the ENS160, and the CCS811 teaches the same
eCO2/TVOC air-quality lesson (metal-oxide sensing, baseline management,
wake/interrupt handshaking) from stock symbols and footprints.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A stateful I2C driver well beyond raw register reads: application-mode
boot (APP_START), measurement-mode selection, the data-ready interrupt,
and baseline save/restore across power cycles — plus the ~WAKE handshake
when the host manages sensor power.

## Design

- ams (ScioSense) CCS811B-JOPD500, LGA-10
  (`Package_LGA:AMS_LGA-10-1EP_2.7x4mm_P0.6mm`).
- **Decoupling:** 100 nF + 10 µF 0805 bulk — the MOX heater is pulsed.
- **~WAKE (JP3, 3-way):** 1-2 GND (default) = always awake, simplest
  bring-up; move to 2-3 to hand ~WAKE to the host on PMOD pin 2
  (`ECO2_WAKE_N`).
- **~INT** is open-drain: 10 kΩ pull-up on-module (R3), then 100 Ω series
  (R4) to PMOD pin 1 as `ECO2_INT_N`.
- **~RESET:** 10 kΩ pull-up on-module only, *not* routed to the PMOD —
  use the I2C SW_RESET mailbox for resets.
- **Address (JP4):** 1-2 GND = 0x5A (default), 2-3 VDD = 0x5B.
- PWM/Sense (the optional external-NTC network) and AUX are left floating
  per the datasheet (no-connect markers).
- 4.7 kΩ bus pull-ups through JP1 (SDA) / JP2 (SCL), fitted by default;
  cut when another module on the chain provides the pull-ups.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ECO2_INT_N | ECO2_WAKE_N | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Remaining for release

- [ ] PCB layout (thermal relief: keep the MOX package away from other
      heat sources; opening over the sensor mesh), DRC, fab outputs
- [ ] `hdl/`: I2C master core, CCS811 controller (boot FSM + baseline),
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
