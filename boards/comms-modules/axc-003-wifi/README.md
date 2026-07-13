# AXC-003 — ESP32-C3 WiFi/BLE co-processor PMOD module

Catalog #3 in the AruviX comms line (`../README.md`), level **L3** (UART AT
modem). The FPGA stays the brain; the ESP32-C3 is a modem speaking the
Espressif AT command set. The platform's path to MQTT/cloud demos.

**Part substitution (per line README):** the catalog's ESP32-C3-MINI-1 has
no stock KiCad symbol; this module uses the **ESP32-C3-WROOM-02** (stock
symbol + footprint, same C3 silicon, mature AT firmware).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

UART with a command/response modem protocol, AT-set flow parsing in fabric
or AruviOS, WiFi/BLE provisioning, MQTT publish pipelines — and a firmware
upgrade path: reflash with esp-hosted and move to SPI on the DNP J2 header
(README open decision resolved: **yes, the SPI pins are routed**, header DNP).

## Design

- PMOD Type 3: pin 1 carries ESP **EN** through solder jumper JP1 (bridged
  by default = host controls reset; cut to isolate), pin 2 TXD → ESP RX
  (IO20), pin 3 RXD ← ESP TX (IO21) via 100 Ω, pin 4 = **GPIO9/BOOT** with
  10 k pull-up — host drives it low + pulses EN for ROM download mode.
- Strap pull-ups (10 k): GPIO9 (BOOT), GPIO2 and GPIO8 (must be 1 for the
  boot modes); EN has 10 k + 1 µF delay/glitch cap.
- J2 (2×03, **DNP**) routes IO6/IO7/IO2/IO10 + IO3/IO4 for esp-hosted SPI +
  handshake/data-ready; pin roles are firmware-defined — confirm against the
  esp-hosted docs at bring-up.
- **Power (line current-spike rule):** WiFi TX bursts ≈ 350 mA vs the
  ~100 mA PMOD guidance (`pmod-common/PMOD-SPEC-NOTES.md`). The module
  stays 3V3-only by default with strong local bulk (3 × 10 µF 0805 +
  100 nF). JP2 selects the rail source: 1-2 (default) PMOD 3V3, 2-3
  external 3.3 V on the DNP screw terminal J3 — cutting the 1-2 side fully
  isolates the PMOD 3V3 pin. Verify the host budget before long TX
  sessions.
- RF keep-out: PCB antenna end of the WROOM faces away from the PMOD plug,
  no copper under it (line rule).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7–10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | EN (JP1) | TXD | RXD | GPIO9/BOOT | GND | 3V3 | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (antenna overhang/keep-out, bulk caps at the module pins),
      DRC, fab outputs
- [ ] Host 3.3 V budget measurement on the ECP5 rev-A PMOD rail
- [ ] `hdl/`: UART + AT-parser demo, AruviOS MQTT lesson
- [ ] BOM export and availability check, design-review checklist
