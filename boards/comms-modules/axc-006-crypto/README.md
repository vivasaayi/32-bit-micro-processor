# AXC-006 — ATECC608B crypto element PMOD module

Catalog #6 in the AruviX comms line (`../README.md`), level **L3** (I2C).
Microchip ATECC608B secure element: hardware ECC P-256 keys that never
leave the die. Anchors the security mini-curriculum with AXC-001..004 (and
the deferred fingerprint carrier in the sensor-line backlog).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Secure boot (verify AruviOS images), signing (sign telemetry before AXC-003
publishes it over MQTT), peer authentication for the radio modules, and a
non-trivial I2C driver: the **wake-pulse protocol quirk** — the part sleeps
hard, and a plain START does not wake it. The driver must hold SDA low for
>60 µs (tWLO), release, wait 1.5 ms (tWHI), then poll for the 0x11 wake
response. The `atecc_i2c` HDL core owns this sequence.

## Design

- Standard AXS I2C pattern: 4.7 k pull-ups behind JP1 (SDA) / JP2 (SCL)
  solder jumpers, bridged by default — cut when another chained module
  provides the pull-ups. Bus repeated on PMOD pins 9/10 for daisy-chaining.
- **Address convention, stated clearly:** the datasheet's 0xC0 is the 8-bit
  *write* address; in 7-bit terms (what AruviOS drivers use) the device is
  at **0x60**. Fixed — no address jumper exists for this part.
- SOIC-8 (`ATECC608B-SSHDA-T`); pins 1–3 and 7 are true no-connects.
- 100 nF decoupling; 3.3 V only.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: `atecc_i2c` core with wake-pulse handling, testbench
- [ ] Provisioning lesson: slot configuration is one-time-lockable — write
      the config walkthrough before anyone locks a dev board by accident
- [ ] BOM export and availability check, design-review checklist
