# AXS-004 — Vibration sensor PMOD module

Catalog #4 in the AruviX sensor line (`../README.md`), level **L1** (GPIO).
An **SW-420 spring vibration element** biased by a 1 MΩ pull-up, RC-filtered,
and sliced by an **LMV7219** comparator against a **Bourns TC33X** trimmer
threshold, so the host sees clean push-pull pulses per shake.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Turning a noisy mechanical contact into countable events: pulse counting,
integration over a time window to grade shake intensity, and (with RV1)
what an analog threshold does to event rate.

## Design

- The bare SW-420 spring element solders across a generic 1×02 THT pad pair
  (J2, `PinHeader_1x02` footprint used as plain pads; element is
  non-polarized, MPN TBD).
- 1 MΩ pull-up biases the element node high; the spring contact pulls it
  toward GND while vibrating. A 10 kΩ / 100 nF RC (~1 ms) smooths chatter.
- LMV7219M5 (SOT-23-5, push-pull): +in = filtered node, −in = RV1 wiper
  (TC33X-2-103E, 10 k trimmer across 3V3–GND). Output pulses **low** on
  vibration and passes a 100 Ω series resistor to PMOD pin 1 (VIB).
  - The spec's alternative LM393 was skipped: the stock symbol is
    multi-unit (the shared generator emits unit 1 only) and its open-drain
    output would need another pull-up. The single, push-pull LMV7219 was
    the spec's preferred option.
- 100 nF comparator decoupling.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | VIB | NC | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 25 mm outline), DRC, fab outputs
- [ ] `hdl/`: pulse counter + leaky integrator, testbench, ECP5 demo
- [ ] BOM export, pin the SW-420 element source, design-review checklist
