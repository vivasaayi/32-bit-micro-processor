# AXS-028 — ICS-43434 I2S microphone PMOD module

Catalog #28 (`../README.md`), level **L4** (streaming audio).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The first streaming board: the host generates SCK/WS and deserializes
24-bit two's-complement samples in real time. Natural fabric follow-ups:
level meter, FIR filtering, FFT spectrum display. Two modules — one
strapped left, one right — form a stereo pair on a shared bus.

## Design

- TDK InvenSense ICS-43434, 24-bit I2S, SCK 0.5–3.6 MHz, WS = SCK/64.
- SD through 100 Ω series to PMOD 3 (Type 7 ADC-data slot), with a 100 kΩ pull-down so the
  tri-stated bus reads 0 outside this mic's slot.
- L/R slot select on JP1 (default 1-2: left / WS-low).
- PMOD map (Type 7 I2S): 1 WS/LRCLK, 3 SD/ADC-data, 4 SCK/BCLK (host is controller).
- Layout notes: bottom-port microphone — port hole in the PCB, keep it
  clear of paste, pour, and soldermask web.

## Regenerate / remaining

`python3 generate_design.py` — then PCB layout (acoustic port), HDL
(`i2s_rx` core), BOM check, checklist.
