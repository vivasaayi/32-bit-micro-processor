# AXS-033 — Build-your-own sigma-delta ADC lab PMOD module

Catalog #33 in the AruviX sensor line (`../README.md`), level **L4**
(mixed-signal). A **TLV3501** 4.5 ns comparator and an RC integrator whose
first-order sigma-delta modulator loop closes *through the FPGA*.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

How an ADC actually works, by building one from three parts:

1. The comparator asks "is the input above the integrator average?" and its
   1-bit answer (`SD_CMP`) is registered by a flip-flop in fabric each clock.
2. The registered bit drives `SD_FB` back into the R2/C1 integrator, so the
   loop forces the integrator node to track the input — the *density of 1s*
   encodes the input voltage.
3. A CIC (or plain averaging) decimator in fabric turns the 1-bit stream
   into multi-bit samples; oversampling ratio directly trades rate for ENOB.

The comparator + fabric flip-flop + RC is exactly the front end inside every
commercial sigma-delta converter, just opened up for inspection.

## Design

- TLV3501AIDBVR (SOT-23-6), rail-to-rail push-pull, 3V3 supply, 100 nF
  decoupling. SHDN is an **active-high** shutdown (disabled within 0.9 V of
  V+), so it is tied to GND for normal operation.
- Analog input on J2 (AIN / GND / 3V3) through 10 kΩ into +in.
- Integrator: SD_FB → R2 10 kΩ → C1 10 nF C0G to GND, node into −in.
  R3 (4.7 kΩ) and C2 (22 nF C0G) sit on parallel **DNP** pads for
  experimenting with the loop time constant.
- Module-driven `SD_CMP` passes a 100 Ω series resistor.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | SD_CMP | SD_FB | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

`SD_CMP` is module-driven; `SD_FB` is host-driven (the registered feedback
bit). Clock the loop well above 1/(R2·C1) = 10 kHz — 1 MHz+ works nicely.

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (keep the R2/C1 node tight against U1), DRC, fab outputs
- [ ] `hdl/`: loop register + CIC decimator, ENOB-vs-OSR measurement demo
- [ ] BOM export and availability check, design-review checklist
