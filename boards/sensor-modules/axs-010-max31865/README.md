# AXS-010 — MAX31865 PT100 RTD front-end PMOD module

Catalog #10 in the AruviX sensor line (`../README.md`), level **L3** (SPI).
A PT100 resistance-temperature-detector front end: the MAX31865 converts
the RTD/RREF resistance ratio to a 15-bit result, supporting 2/3/4-wire
sensor hookups.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

An SPI master (modes 1/3, ≤5 MHz) with read *and* write register access
(configuration, fault thresholds), ~DRDY-paced conversions, and ratiometric
fixed-point math: temperature comes from `R_RTD = ADC/32768 × R_REF` plus a
Callendar–Van Dusen linearization — the heaviest arithmetic lesson in the
SPI group.

## Design

- MAX31865AAP+ (SSOP-20). VDD and DVDD on 3V3, 100 nF each.
- **Reference:** R1 400 Ω 0.1 % 0805 between REFIN+ and REFIN− per the
  datasheet PT100 topology (BIAS→REFIN+, ISENSOR→REFIN−). MPN
  `TBD: confirm ERA-6AEB4000V` (Panasonic precision chip R).
- **RTD terminal:** J2 Phoenix MKDS 1,5/4-5,08 (footprint
  `TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal` — the
  spec'd `..._1x04_P5.08mm_...` name without the `-5.08` infix does not
  exist in the stock library; this is the same block at 5.08 mm pitch).
  Terminals: 1 FORCE+, 2 SENSE+ (RTDIN+), 3 SENSE− (RTDIN−), 4 FORCE−.
- **Wire-count jumpers** (default as shipped = 2-wire):
  - JP3 (bridged): FORCE+ ↔ RTDIN+ — keep for 2/3-wire, cut for 4-wire.
  - JP4 (bridged): RTDIN− ↔ FORCE− — keep for 2-wire, cut for 3/4-wire.
  - JP5 (3-way): FORCE2 → 1-2 GND for 2/4-wire (default, per datasheet),
    2-3 FORCE+ for 3-wire.
- **Filters:** 100 nF across RTDIN+/RTDIN−, 10 nF across FORCE+/FORCE−.
- Sensor-driven SDO and ~DRDY (push-pull) pass 100 Ω series resistors;
  10 kΩ pull-up on ~CS.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | MISO | SCK | GND | 3V3 | ~DRDY | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Remaining for release

- [ ] Confirm the RREF orderable part (400 Ω 0.1 % 25 ppm 0805)
- [ ] PCB layout (keep the analog front end away from the PMOD bus), DRC,
      fab outputs
- [ ] `hdl/`: SPI master core, MAX31865 controller, CVD linearization,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
