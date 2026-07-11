# USB-C multi-rail power module

## Status

Rev 0.1 schematic capture is complete and KiCad ERC passes with zero errors
and zero warnings. Independent netlist/footprint validation and PCB layout are
in progress. It is not yet a fabrication release.

## Purpose

This board converts a USB-C Power Delivery input into four simultaneous,
independently controlled hobby/FPGA supply rails:

| Rail | Rated output | Primary use |
| --- | ---: | --- |
| 1.1 V | 3 A | FPGA/ASIC core experiments |
| 1.8 V | 3 A | auxiliary and low-voltage I/O |
| 3.3 V | 3 A | digital I/O and peripherals |
| 5.0 V | 3 A | modules, sensors, and downstream conversion |

The 3 A rating is per channel. The normal input contract is 15 V at 3 A
(45 W), which supports all four rails at their full 33.6 W combined output
only when conversion, connector, and thermal losses remain inside the verified
budget.

## Frozen rev-0.1 architecture

```text
USB-C receptacle
    -> TPS25730AD protected PD3.2 sink path
       (hardware-strapped for exactly 15 V / 3 A;
        sink path disabled on capability mismatch)
    -> PD_15V protected intermediate bus
       |-> TPSM63603 -> 1.1 V / 3 A
       |-> TPSM63603 -> 1.8 V / 3 A
       |-> TPSM63603 -> 3.3 V / 3 A
       `-> TPSM63603 -> 5.0 V / 3 A
```

- The TPS25730ADREFR includes the high-voltage sink switch, reverse-current
  protection, overvoltage supervision, and resistor-strapped PD policy. It
  does not require an MCU, EEPROM, or production firmware image.
- Each TPSM63603RDHR contains its inductor and power switches, accepts up to
  36 V during normal operation, and exposes enable and power-good signals.
- A charger that cannot provide a 15 V / 3 A contract must not power the
  converter tree. There is deliberately no reduced-power 5 V fallback.
- All four rails default to enabled after a valid PD contract. Each rail enable
  and power-good signal is exposed for external sequencing.

## Interfaces

- One 5.08 mm two-pin terminal block per output for full-load wiring.
- One duplicate 2.54 mm four-pin header per output (two rail pins and two GND
  pins) for light-load breadboard work only.
- A 2x6 control header exposes each rail enable and power-good signal, the PD
  capability-mismatch output, master fault input, 3.3 V logic reference, and
  GND.
- A separate four-pin diagnostic header exposes the PD controller I2C target
  interface. I2C is optional and is not required for normal operation.
- Test points cover raw VBUS, protected 15 V, all outputs, CC1/CC2, control
  signals, and GND.

Do not route 2-3 A through a solderless breadboard or Dupont jumper. Use the
terminal blocks and appropriately sized wire for load and thermal testing.

## Design authorities

- [TI TPS25730A data sheet](https://www.ti.com/lit/ds/symlink/tps25730a.pdf)
- [TI TPSM63603 data sheet](https://www.ti.com/lit/ds/symlink/tpsm63603.pdf)
- [GCT USB4105 mechanical drawing](https://gct.co/files/drawings/usb4105.pdf)
- [GCT USB4105 product specification](https://gct.co/files/specs/usb4105-spec.pdf)

## Release gates

- [x] Freeze 15 V / 3 A input contract and four 3 A output targets.
- [x] Select a firmware-free PD3.2 controller with protected sink path.
- [x] Select a 36 V-tolerant integrated-inductor regulator family.
- [x] Calculate feedback, frequency, minimum effective capacitance, and input
  power budget.
- [x] Complete schematic capture and pass ERC with zero errors and warnings.
- [ ] Independently verify the custom TPSM63603 RDH0030A land pattern against
  the TI package drawing.
- [ ] Complete four-layer placement, routing, copper/thermal review, and DRC.
- [ ] Simulate/analytically validate startup, load steps, rail shorts, source
  mismatch, reverse injection, and combined full-load behavior.
- [ ] Assemble prototypes and complete the documented bench matrix.
- [ ] Generate and inspect Gerbers, drills, BOM, and pick-and-place outputs.

## Local commands

The commands below become authoritative as their scripts are added during the
design:

```sh
python3 boards/usb-c-multi-rail-power/generate_design.py
python3 boards/usb-c-multi-rail-power/qa/run_preflight.py
```
