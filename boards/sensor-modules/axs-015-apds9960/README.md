# AXS-015 — APDS-9960 gesture/proximity/RGB PMOD module

Catalog #15 in the AruviX sensor line (`../README.md`), level **L3** (I2C).
Gesture, proximity, RGB color, and ambient light in one part with an
on-package IR LED.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The most stateful I2C peripheral in the line: the gesture engine streams
directional photodiode samples through a 32-deep FIFO, so the driver lesson
is FIFO draining under interrupt, engine state machines (proximity gates
gesture mode), and post-processing raw U/D/L/R samples into swipe events.

## Design

- Broadcom APDS-9960 (`Sensor:Avago_APDS-9960` footprint), fixed I2C
  address 0x39.
- **Single 3V3 rail** per the SparkFun/Adafruit reference design:
  VDD = 3V3, LEDA = 3V3, and LEDK ties to the LDR pin so the internal
  driver sinks the IR LED current. No separate LED boost supply.
- **Decoupling:** 100 nF plus a 10 µF 0805 bulk reservoir — gesture mode
  pulses the IR LED at up to ~100 mA; keep C2 close to U1 at layout.
- **INT** is open-drain: 10 kΩ pull-up on-module (R3), then 100 Ω series
  (R4) to PMOD pin 1 as `GESTURE_INT`.
- 4.7 kΩ bus pull-ups through JP1 (SDA) / JP2 (SCL), fitted by default;
  cut when another module on the chain provides the pull-ups.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | GESTURE_INT | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Remaining for release

- [ ] PCB layout (open window over the sensor/LED aperture, C2 adjacent to
      U1), DRC, fab outputs
- [ ] `hdl/`: I2C master core, APDS-9960 controller + gesture decode,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
