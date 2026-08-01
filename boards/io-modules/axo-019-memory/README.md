# AXO-019 — Memory sampler PMOD module (I2C EEPROM + SPI NOR flash)

Catalog #19 in the AruviX output line (`../README.md`), level **L3**. Two
non-volatile memories on one PMOD so the technologies can be contrasted
side by side, on both serial buses at once.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

**Byte-writable EEPROM vs page/sector NOR flash** — the core non-volatile
storage contrast:

- **24LC256 (I2C, 32 KB):** rewrite any single byte in place (~5 ms write
  cycle), 64-byte page writes, ~1 M erase/write cycles. Storage that behaves
  like slow RAM.
- **W25Q128JV (SPI, 16 MB):** programming only clears bits 1→0 in 256-byte
  pages; going back to 1 means erasing a whole 4 KB sector; ~100 k cycles.
  Big and cheap, but the program/erase asymmetry forces wear-levelling and
  log-structured thinking.

The flash is the **same W25Q family the ECP5 host boots from**, so the SPI
flash driver written here is literally the boot-flash driver for the
platform (and for AruviOS's `flashrom`-style tooling).

Catalog note: the catalog line said W25Q64; the stock KiCad symbol set
carries the W25Q128JVS, so the fitted part is the 128 Mbit **W25Q128JVSIQ**
(same command set, one more capacity bit).

## Design

- **Hybrid pin map like the axo-010 DAC board:** SPI (Type 2) on pins
  1/2/3/4 for the flash, I2C on pins 9/10 — the line's bus-repeat positions
  — for the EEPROM. Both memories usable simultaneously.
- **EEPROM (U1, 24LC256-I/SN, SOIC-8):**
  - A0 on solder jumper **JP3**: default bridged to GND = **0x50**; bridge
    2-3 to VDD for **0x51** (lets two of these boards chain on one bus).
    A1/A2 tied to GND.
  - WP on solder jumper **JP4**: default bridged to GND = **writable**;
    bridge 2-3 to VDD = write-protected.
  - Standard I2C pattern: 4.7 k pull-ups via **JP1/JP2** (cut when the
    chain already has pull-ups), nets `SDA_PU`/`SCL_PU`.
- **Flash (U2, W25Q128JVSIQ, SOIC-8 208 mil):** stock symbol
  `Memory_Flash:W25Q128JVS` with its default stock footprint
  `Package_SO:SOIC-8_5.3x5.3mm_P1.27mm` (the 208-mil wide body — verified).
  - ~CS / DI / DO / CLK on PMOD 1/2/3/4; flash-driven DO passes 100 R (R3).
  - **~WP and ~HOLD: 10 k pull-ups** (R4/R5) — plain SPI, status register
    writable, no accidental mid-transfer hold; quad mode not wired this rev.
  - ~CS 10 k pull-up (R6) keeps the flash deselected before FPGA config.
- 100 nF per IC + 10 µF bulk for program/erase current.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI (DI) | MISO (DO) | SCK | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: I2C EEPROM read/write demo, SPI flash JEDEC-ID + read/program/erase demo,
      side-by-side "write a byte" lesson bench
- [ ] BOM export and availability check, design-review checklist
