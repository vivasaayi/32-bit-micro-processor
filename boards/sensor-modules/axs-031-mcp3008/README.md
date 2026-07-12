# AXS-031 — MCP3008 8-channel ADC PMOD module

Catalog #31 in the AruviX sensor line (`../README.md`), level **L3** (SPI).
The classic **MCP3008** 8-channel 10-bit SAR ADC, with two onboard teaching
loads and six channels on a breadboard header.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The canonical first SPI ADC transaction: start bit, single-ended/differential
select, 3-bit channel address, null bit, then the 10-bit result — all in one
~17-clock ~CS frame. Channel multiplexing, throughput vs SCLK, and comparing
10-bit SAR results against the precision AXS-032 (ADS1115).

## Design

- MCP3008-I/SL (SOIC-16). VDD = VREF = 3V3 (full scale is the rail), AGND
  and DGND both to GND. 100 nF on VDD and VREF plus 1 µF bulk.
- Onboard loads: CH0 ← wiper of Bourns TC33X 10 kΩ thumb pot across
  3V3/GND; CH1 ← LDR divider (GL5528 upper, MPN TBD, 10 kΩ lower leg) —
  turn the pot / shade the LDR and watch codes move.
- CH2–CH7 on J2 (1×8 header) followed by GND and 3V3 for breadboard use.
- ~CS has a 10 k idle pull-up; ADC-driven DOUT passes a 100 Ω series
  resistor to MISO.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | MISO | SCK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: SPI master + channel-scan FSM, ECP5 demo
- [ ] Pin the LDR MPN (GL5528 is a generic type, quality varies)
- [ ] BOM export and availability check, design-review checklist
