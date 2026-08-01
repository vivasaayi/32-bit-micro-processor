# AXS-007 — SHT31 temperature/humidity PMOD module

Catalog #7 in the AruviX sensor line (`../README.md`), level **L3** (I2C
protocol FSM). First pilot module; also the proving ground for the shared
generator in `../common/sensor_module_lib.py`.

Status: **schematic ERC clean (0/0), netlist reviewed; PCB layout complete —
DRC 0 electrical / 0 unconnected / 0 parity (one waived `lib_footprint_mismatch`
from moving J1's overhanging silk to F.Fab, same precedent as
usb-c-5v-breakout U2). Renders in `reports/review/`. Not released.**

## What it teaches

Writing an I2C master in Verilog: start/stop conditions, clock stretching,
16-bit commands, CRC-8 checking of the sensor's measurement frames, and an
ALERT interrupt line for threshold-crossing events.

## Design

- **Sensor:** Sensirion SHT31-DIS-B (±0.2 °C, ±2 %RH), DFN-8.
- **Interface:** PMOD Type 6 (I2C) on the top row, bus repeated on the
  bottom row for daisy-chain experiments:

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ALERT | ~RESET | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

- **I2C address:** 0x44 with JP3 in the default 1-2 position (ADDR low);
  bridge 2-3 instead for 0x45 so two modules can share a bus.
- **Pull-ups:** 4.7 kΩ on SCL/SDA through solder jumpers JP1/JP2, fitted by
  default. Cut them when another module on the chain provides the pull-ups.
- **~RESET:** 10 kΩ pull-up so an unconfigured FPGA pin cannot hold the
  sensor in reset.
- **ALERT:** 100 Ω series resistor (sensor-driven line, per the line-wide
  miswire-tolerance rule).
- The 2×6 header zigzag numbering vs. PMOD row numbering is translated in
  the generator (`PMOD_TO_HEADER` in the common library); layout must place
  header pin 1 at the PMOD pin-1 position — verify against a host socket
  before release.

## Regenerate

```sh
python3 generate_design.py   # emits .kicad_sch and .kicad_pro
```

`reports/erc.rpt` is the last kicad-cli ERC run.

## Regenerate the PCB

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 generate_pcb.py
```

## Remaining for release

- [x] PMOD pin-1 orientation **verified against Digilent spec 1.2.0
      Figure 2** (pin 1 top-right, pins 1-6 upper row — matches this
      layout; see `../../pmod-common/PMOD-SPEC-NOTES.md`). Host-socket
      cross-check remains part of ECP5 rev-A review.
- [ ] Fab outputs (gerbers/drill/position) and a release-QA run
- [ ] `hdl/`: I2C master core, SHT31 controller, self-checking testbench,
      ECP5 demo top (Yosys → nextpnr-ecp5 → ecppack)
- [ ] BOM export and part-availability check
- [ ] Design-review checklist
