# AXS-030 — Piezo contact mic PMOD module

Catalog #30 in the AruviX sensor line (`../README.md`), level **L4**
(streaming acquisition). A piezo disc (contact mic) on a 2-pin header,
conditioned into an **ADS7042** 12-bit 1 MSPS SPI ADC.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Streaming acquisition: the ADS7042 has no registers at all — every
~CS-framed 16-clock burst returns one 12-bit sample, so the fabric side is a
free-running sampler FSM feeding a FIFO. Then DSP-in-fabric: envelope
detection (rectify + leaky integrator), knock detection, and trigger
thresholds on the sample stream.

## Design

- Piezo disc attaches via J2 (1×2 header, value "PIEZO DISC", MPN TBD —
  any 20–35 mm brass piezo disc works).
- The disc is a charge source: 1 MΩ (R1) references it to a 2 × 1 MΩ
  mid-rail divider (R2/R3) so both swing polarities digitize around
  mid-scale.
- BAT54S series pair clamps the node to GND/3V3 — a hard knock can
  generate tens of volts open-circuit.
- ADS7042IDCUR (VSSOP-8), AVDD = DVDD = 3V3 (AVDD is also the reference),
  100 nF + 1 µF decoupling. AINM to GND (single-ended).
- cs-framed read-only interface: no MOSI, PMOD pin 2 left NC. SDO passes a
  100 Ω series resistor; ~CS has a 10 k pull-up so the output stays
  released until the host drives it.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | ~CS | NC | MISO | SCK | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: ADS7042 sampler FSM, FIFO, envelope detector, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
