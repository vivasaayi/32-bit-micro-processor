# AXA-006 — TMC2209 stepper driver PMOD module

Catalog #6 in the AruviX actuator line (`../README.md`), level **L3**.
**TMC2209** (Analog Devices/Trinamic), soldered — deliberately not a
socketed step-stick: the schematic *is* part of the curriculum.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Step/dir motion profiles (trapezoid/S-curve acceleration ramps generated in
hardware by `step_profile`) plus the serial-config lesson on top: the
Trinamic **single-wire UART** for IRUN/IHOLD current scaling, microstep
resolution, stealthChop/spreadCycle selection, and StallGuard4 sensorless
load measurement via DIAG.

## Design

- TMC2209-LA-T, VQFN-28. Datasheet: rev 1.09 standard application.
- **Motor power (VS, 4.75–29 V) enters on the J2 screw terminal only.**
  Bulk 2× 22 µF 35 V 1210 (MPN TBD — confirm GRM32ER7YA226KA12L
  availability) + 100 nF 50 V. Grounds join on the module.
- Charge pump: 22 nF flying cap CPO–CPI, 100 nF VCP→VS (per datasheet).
- 5VOUT: 4.7 µF to GND (datasheet range 2.2–4.7 µF). VCC_IO = PMOD 3V3
  with 100 nF.
- **Current setting:** 2× 0.11 Ω 1% 1206 sense resistors (MPN TBD, e.g.
  Bourns CRL1206-FW-R110ELF). VREF is strapped to 2.5 V (10k/10k divider
  from 5VOUT + 100 nF filter) = full analog scale. With vsense = 0 that is
  I_rms(max) = (325 mV / 0.13 Ω) / √2 ≈ **1.77 A rms** — scale down with
  UART `IRUN` before running small motors (that *is* the UART exercise).
- **ENN** has a 10 k pull-up: driver disabled until the host drives it low.
- **STDBY** (checked against the datasheet: active-high standby, internal
  100 k pull-down) is tied to GND — always awake. SPREAD tied to GND
  (stealthChop default; UART can override). CLK tied to GND (internal
  oscillator).
- **MS1/MS2 (UART address / standalone microstep straps):** solder jumpers
  JP1/JP2, bridged to GND by default → UART address 0, 1/8 microstep in
  standalone. Cut and bodge to 3V3 to change.
- **Single-wire UART (Trinamic convention):** host TX → R4 1 k →
  PDN_UART; host RX senses the wire through R5 100 Ω. During the TMC2209's
  reply the 1 k isolates the (idle-high) host TX driver so the driver wins
  the wire; the host reads back its own transmit as an echo — the fabric
  UART must discard the echo before parsing the reply datagram.
- DIAG and INDEX are driver-driven and pass 100 Ω (line rule); DIAG doubles
  as the StallGuard output — the fault/sense line the actuator line requires.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | STEP | DIR | ENN | DIAG | GND | 3V3 | UART_TX | INDEX | UART_RX | NC | GND | 3V3 |

(Deviation from the catalog sketch: pin 9 carries UART_RX so the host can
sense the single-wire bus — TX-through-1k alone cannot read replies.)

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm actuator outline, EP thermal vias, sense-resistor Kelvin routing), DRC, fab outputs
- [ ] `hdl/`: `step_profile` + TMC UART master (echo discard, CRC8), self-checking testbenches, ECP5 demo
- [ ] Confirm bulk-cap and sense-resistor MPNs, BOM export, design-review checklist
