# AXS-019 — LIS3MDL 3-axis magnetometer PMOD module

Catalog #19 in the AruviX sensor line (`../README.md`), level **L3** (I2C).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

I2C against a field sensor with real-world calibration content: compass
heading, hard/soft-iron calibration, and interrupt/data-ready handshaking
(INT and DRDY are wired to the two spare PMOD pins).

## Design

- LIS3MDLTR, LGA-12 2×2 mm. Vdd and Vdd_IO both on 3V3.
- I2C mode is hard-wired: ~CS tied to 3V3, so SPI is not reachable on this
  board.
- JP3 straps SDO/SA1: 1-2 (default) = GND = address **0x1C**, 2-3 = VDD =
  **0x1E**.
- 4.7 kΩ bus pull-ups behind JP1 (SDA) / JP2 (SCL), bridged by default —
  cut when another module on the chain provides the pull-ups.
- Sensor-driven INT and DRDY pass through 100 Ω series resistors.
- Capacitors: 100 nF on the C1 pin (the LIS3MDL internal-regulator
  capacitor required by the datasheet — not decoupling), 100 nF Vdd
  decoupling, 1 µF module bulk (GRM188R71A105KA61D).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | MAG_INT | MAG_DRDY | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline, keep the sensor away from the header
      current loop), DRC, fab outputs
- [ ] `hdl/`: I2C master, LIS3MDL controller, heading/atan2 demo, testbench
- [ ] BOM export and availability check, design-review checklist
