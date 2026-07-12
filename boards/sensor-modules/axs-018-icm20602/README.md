# AXS-018 — ICM-20602 high-rate 6-axis IMU PMOD module

Catalog #18 in the AruviX sensor line (`../README.md`), level **L4**
(high-rate SPI streaming). Uses the **ICM-20602** instead of the catalog's
original ICM-42688-P, which has no stock KiCad symbol/footprint; the
ICM-20602 is the same 32 kHz-gyro-class, FIFO-streaming TDK part, so the
streaming/DMA curriculum is unchanged.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Sustained high-rate SPI streaming: 32 kHz gyro sample class, the 1 kB FIFO,
watermark interrupts, and moving samples into fabric buffers faster than a
polled register loop can.

## Design

- ICM-20602, LGA-16 3×3 mm. VDD and VDDIO both on 3V3, 100 nF each, plus a
  2.2 µF bulk capacitor (Murata X5R 0603; exact orderable MPN marked
  TBD-confirm in the BOM fields).
- REGOUT (internal regulator) bypassed with 100 nF to GND per datasheet;
  FSYNC tied to GND (unused input); RESV pin left open (no-connect typed in
  the stock symbol, per datasheet).
- 10 kΩ pull-up on ~CS; sensor-driven MISO and INT1 pass through 100 Ω
  series resistors.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | MISO | SCK | GND | 3V3 | INT1 | NC | NC | NC | GND | 3V3 |

SPI mode 0 or 3, max 10 MHz.

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] Confirm the 2.2 µF bulk capacitor orderable part (GRM188R61A225KE34D)
- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: SPI master + FIFO streamer, watermark IRQ handler, testbench,
      ECP5 demo
- [ ] BOM export and availability check, design-review checklist
