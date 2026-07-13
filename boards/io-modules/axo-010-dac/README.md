# AXO-010 — Dual waveform DAC (MCP4725 I2C + MCP4822 SPI) PMOD module

Catalog #10 in the AruviX output line (`../README.md`), level **L3**. BOTH
catalog DACs on one board: **MCP4725** (12-bit, I2C, EEPROM power-up value)
and **MCP4822** (dual 12-bit, SPI, internal 2.048 V reference). The
DDS/waveform lab — sine tables and phase accumulators in fabric — and the
output-side counterpart to the sensor line's ADC modules.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Two DAC idioms side by side: the I2C "set a voltage" register model vs the
SPI streaming model (20 MHz bus, `dds_core` phase accumulator + sine ROM).
Plus a real datasheet-reading lesson in the ~LDAC latch semantics.

## Design

- MCP4725A0T-E/CH (SOT-23-6, stock symbol `Analog_DAC:MCP4725xxx-xCH`);
  address strap JP3: 1-2 A0→GND = **0x60** (default), 2-3 = 0x61. Standard
  4.7 k pull-up jumpers JP1/JP2 on SDA/SCL.
- MCP4822-E/SN (SOIC-8, stock symbol `Analog_DAC:MCP4822`). Internal
  2.048 V reference; note gain=2× aims at 4.096 V full scale but VDD=3.3 V
  clips near ~3.2 V — use gain=1× for clean waveforms.
- **~LDAC is pulled DOWN (10 k), not up — deliberate.** Per the MCP4822
  datasheet, ~LDAC low makes the output latches transparent, so every SPI
  write takes effect at the ~CS rising edge. That is the right default for
  streaming one channel and for hosts that never configure PMOD pin 7. For
  synchronized A+B updates the host drives pin 7 high, writes both
  channels, then pulses it low. (A pull-up default would silently freeze
  the outputs for any host that ignores pin 7.)
- Outputs: MCP4725 VOUT and MCP4822 VOUTA/VOUTB each through 100 Ω to J2
  (1×4 header): **1 OUT_I2C, 2 OUT_A, 3 OUT_B, 4 GND**.
- 100 nF per DAC + 10 µF bulk, all on PMOD 3V3.

## Hybrid PMOD map (documented deviation)

This board is both SPI and I2C. Instead of squeezing I2C onto top-row pin 3,
the I2C bus sits on **pins 9/10 — the same bus-repeat positions every AruviX
I2C module uses** — so the top row stays a clean Type 2 SPI port and I2C
chaining conventions are preserved.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | MOSI | NC | SCK | GND | 3V3 | ~LDAC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (analog outputs away from SPI clock), DRC, fab outputs
- [ ] `hdl/`: dds_core (phase accumulator + sine ROM), SPI/I2C drivers, demo
- [ ] BOM export and availability check, design-review checklist
