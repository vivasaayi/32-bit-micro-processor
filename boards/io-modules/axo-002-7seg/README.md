# AXO-002 — 4-digit 7-segment direct-scan dual-PMOD module

Catalog #2 in the AruviX output line (`../README.md`), level **L2**
(GPIO ×12, multiplexed). A Kingbright **CA56-12SEKWA** 4-digit common-anode
display with **no controller chip on purpose** — the FPGA scans the digits
itself. Needs **both** adjacent host PMOD sockets, like the camera module
(`../../sensor-modules/axs-050-camera/`).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Display multiplexing with nothing between the FPGA and the segments: the
`seg7_scan` core drives one digit at a time at ~1 kHz refresh, and per-digit
duty cycle gives dimming. Persistence of vision, refresh timing, and ghosting
are all directly observable — that is the curriculum, not a nuisance.

## Design

- CA56-12SEKWA (stock symbol `Display_Character:CA56-12SEKWA`, stock
  footprint `Display_7Segment:CA56-12SEKWA`): 12 pins — 8 segment cathodes
  (A–G, DP) shared across digits, 4 per-digit common anodes.
- **Everything is active-low.** Common anode means a segment lights when its
  cathode is pulled LOW: the FPGA sinks segment current through the 220 Ω
  ballast resistors (J1). A digit lights while its P-FET gate is driven LOW
  (J3).
- Digit anodes switch through 4× **AO3401A** P-FET high-side switches
  (SOT-23): source → 3V3, drain → digit anode, gate ← 1 kΩ from PMOD B, plus
  10 kΩ gate pull-ups to 3V3 so **all digits stay off until the host drives
  them** — an unconfigured FPGA shows a blank display, not garbage.
- Worst case ~8 segments × ~10 mA through one digit FET; the pins only ever
  sink one segment each (~10 mA peak, 1/4 duty), within ECP5 I/O limits.
- 100 nF rail decoupling at the switches; PWR_FLAGs on 3V3/GND.

| J1 (PMOD A) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | SEG_A | SEG_B | SEG_C | SEG_D | GND | 3V3 | SEG_E | SEG_F | SEG_G | SEG_DP | GND | 3V3 |

| J3 (PMOD B) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | DIG1 | DIG2 | DIG3 | DIG4 | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

Scan recipe: drive one `DIGn` low, present that digit's segment pattern on
`SEG_*` (low = lit), rotate every ~250 µs (~1 kHz per digit).

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (dual-plug spacing must match the host PMOD pitch — same
      constraint as axs-050), DRC, fab outputs
- [ ] `hdl/`: `seg7_scan` core (N-digit multiplexer + hex decoder),
      testbench, counter/clock demos
- [ ] BOM export and availability check, design-review checklist
