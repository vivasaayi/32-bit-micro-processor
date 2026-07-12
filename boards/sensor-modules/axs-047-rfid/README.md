# AXS-047 — RC522 RFID carrier PMOD module

Catalog #47 in the AruviX sensor line (`../README.md`), level **L3** (SPI).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

A real SPI register map. The MFRC522 is not a "clock out a frame" device:
it has FIFOs, interrupt registers, a CRC coprocessor, and timeouts. On top of
that sits the ISO14443A protocol lesson — REQA, anticollision, SELECT — to
read MIFARE card UIDs. The IRQ line (PMOD pin 7) motivates interrupt-driven
design over polling.

## Design

This is a **carrier** for the ubiquitous **RC522 blue board** (3.3 V only) on
a 1×8 socket, J2, in the common blue-board order:

**1 SDA(SS), 2 SCK, 3 MOSI, 4 MISO, 5 IRQ, 6 GND, 7 RST, 8 3.3V**

Clone boards occasionally differ — **verify your breakout's silkscreen against
the J2 order before fitting.** (The blue board straps the MFRC522 into SPI
mode; the "SDA" pin is the SPI ~SS.)

- 100 Ω series on the module-driven MISO and IRQ lines.
- RST_N pulled up to 3V3 with 10 k on-module (reader out of reset by
  default); host-driven from PMOD pin 8.
- ~CS, MOSI, SCK host-driven, wired directly.
- 100 nF + 10 µF at the socket (RF transmit bursts).
- PMOD Type 2A (expanded SPI): IRQ on pin 7, reset on pin 8.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | CS_N | MOSI | MISO | SCK | GND | 3V3 | RFID_IRQ | RST_N | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (keep carrier copper clear of the breakout's antenna area),
      DRC, fab
- [ ] Verify RC522 breakout pin order against a purchased board
- [ ] `hdl/`: SPI master, MFRC522 register layer, ISO14443A UID read FSM,
      testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
