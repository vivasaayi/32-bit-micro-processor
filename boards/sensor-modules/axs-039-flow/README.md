# AXS-039 — Liquid flow meter carrier PMOD module

Catalog #39 in the AruviX sensor line (`../README.md`), level **L2** (GPIO,
pulse counting). Socketed carrier (same pattern as AXS-046) for a 3-wire
**hall-effect turbine flow meter** of the YF-S201 class.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Frequency as a measurand: the turbine's hall sensor pulses at a rate
proportional to flow. Count pulses per gate interval, apply the meter's
**K-factor** (YF-S201 class: roughly f ≈ 7.5 × Q with f in Hz and Q in
L/min, i.e. ~450 pulses per litre), and calibrate K yourself with a
measuring jug — calibration is part of the lesson.

## Design

- J2 is a 1×03 pin socket, pin order **VCC / SIGNAL / GND**, matching the
  usual red/yellow/black flow-meter pigtail.
- **Check your meter runs at 3.3 V.** The classic YF-S201 is specified
  5–18 V; use a 3.3 V-capable variant or a unit you have verified at 3V3.
  Never feed 5 V through the PMOD rail.
- The hall output is open-collector: 10 kΩ pull-up on-module, then a 100 Ω
  series resistor to PMOD pin 1 (FLOW). Idles high, pulses low.
- 100 nF + 10 µF at the socket (long cable + switching hall sensor).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | FLOW | NC | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: gated pulse counter + fixed-point K-factor scaler, testbench
- [ ] Pin a 3.3 V-capable meter part number; BOM export, design review
