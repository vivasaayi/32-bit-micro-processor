# AXC-004 — RFM95W LoRa radio PMOD module

Catalog #4 in the AruviX comms line (`../README.md`), level **L3** (SPI +
DIO IRQs). HopeRF RFM95W (Semtech SX1276) for 915 MHz LoRa links; fit the
RFM95W-868S2 variant for the EU band (same footprint).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

SPI register control of a real radio, LoRa spreading-factor/bandwidth
trade-offs, and interrupt-driven RX/TX state machines: DIO0 (TX-done /
RX-done) and DIO1 (RX-timeout) both reach PMOD pins per the platform
interrupt rule. Flagship project: months-on-a-charge field sensor with
SCD40/BME280 + a battery board.

## Design

- **Footprint note (per line README):** the stock RFM95W symbol ships with
  no default footprint — `RF_Module:HOPERF_RFM9XW_SMD` is assigned
  explicitly at capture.
- PMOD Type 2A: 1 ~CS(NSS), 2 MOSI, 3 MISO via 100 Ω, 4 SCK, 7 DIO0 via
  100 Ω, 8 ~RST with 10 k pull-up, 9 DIO1 via 100 Ω. SPI mode 0, ≤ 10 MHz.
- DIO2–DIO5 left open (unused in the LoRa lessons).
- Antenna: JP1 solder jumper — 1-2 (default) routes ANT to the **u.FL**
  receptacle (Hirose U.FL-R-SMT-1, stock footprint verified); 2-3 routes to
  a wire solder pad (J3) for a ~78 mm quarter-wave whip.
- 100 nF + 10 µF local decoupling (PA bursts ~120 mA at +20 dBm).
- RF keep-out (line rule): no pour under the module's antenna pin or the
  50 Ω feed; antenna edge faces away from the PMOD plug.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | MISO | SCK | GND | 3V3 | DIO0 | ~RST | DIO1 | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (50 Ω feed to J2/J3, RF keep-out, module castellations),
      DRC, fab outputs
- [ ] Regulatory note: TX duty-cycle limits per band in the lesson text
- [ ] `hdl/`: `lora_phy` driver core, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
