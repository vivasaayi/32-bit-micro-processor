# AruviX lab-instrument & classroom-adapter line

The fifth module line, with two jobs:

1. **Instruments** — the FPGA *becomes* the test equipment. Students build
   the logic analyzer and oscilloscope they then use to debug every other
   module. Nothing teaches "why an FPGA" better than capturing your own
   I2C transaction with a tool you wrote.
2. **Adapters** — cheap boards that connect the AruviX PMOD ecosystem to
   hardware classrooms already own (Arduino 37-in-1 kits, Grove, Qwiic,
   breadboards). Highest return-on-investment boards in the whole catalog
   for adoption.

Status: **schematic capture complete — all 9 modules ERC 0/0 (--severity-all),
netlist-membership verified; review findings applied (dual-PMOD scope,
fixed-direction Arduino adapter, Grove header stand-in).** Directory naming: `axl-<catalog##>-<function>`
(AXL = AruviX Lab). Part picks verified against stock KiCad 9 libraries.

## Catalog — 9 modules in 2 categories

### 1. Instruments (L3–L5)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 1 | Logic analyzer pod | 74LVC245 buffer + series R + ESD, 8 probe inputs | 8× GPIO in | L3 |
| 2 | Oscilloscope front end | AD9280 (8-bit, 32 MSPS parallel) + attenuator/AC-coupling | 8-bit parallel + clk | L5 |
| 3 | Fast waveform generator | R-2R ladder DAC (0603 network) + buffer op-amp | 8-bit parallel out | L4 |
| 4 | Protocol breakout / exerciser | pass-through PMOD with test points, series-R isolation, probe header | pass-through | L1 |

- **#1**: capture to BRAM, trigger FSM, UART dump in sigrok/PulseView
  format. The companion HDL (`la_capture`) is the platform's debug
  workhorse forever after.
- **#2**: triggering, decimation, pre-trigger ring buffers — then plot on
  the VGA module (`axo-007`) for a fully standalone scope.
- **#3**: pairs with #2 as its own test source; DDS at tens of MHz where
  the MCP4725 lab (`axo-010`) tops out at audio rates.
- **#4**: the "sacrificial" first-lab board — every signal visible, every
  mistake survivable. Cheapest board in the catalog; include one in every
  kit.

### 2. Classroom adapters (L1)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 5 | 5 V Arduino-module adapter | TXS0108E + 5 V rail, Arduino-kit-style 3-pin (S/V/G) sockets ×4 | bidirectional GPIO | L1 |
| 6 | Grove + Qwiic adapter | 2× Grove (I2C/GPIO) + 2× JST-SH Qwiic | I2C / GPIO | L1 |
| 7 | I2C hub | TCA9548A mux, 4 downstream PMOD/Qwiic sockets | I2C | L3 |
| 8 | Breadboard adapter | PMOD → labeled 2.54 mm DIP pins | pass-through | L1 |
| 9 | GPIO expander lab | MCP23017, 16 channels + LEDs/buttons | I2C + INT | L3 |

- **#5 is the strategic one:** it makes every Arduino "37-in-1" sensor kit
  a classroom already owns usable on AruviX day one. 5 V rail comes from
  an external input or the host's VU option — never back-fed to PMOD 3.3 V.
- **#6** opens the Seeed/SparkFun/Adafruit ecosystems (resolves the open
  decision in the sensor-line README).
- **#7** solves I2C address clashes when a class chains many modules; also
  a good "why muxes exist" lesson.
- **#9** doubles as pin multiplication for big projects and as an I2C
  register-map lesson with instantly visible results.

## Rollout phases

- **Phase A — adoption:** #5, #6, #8, #4. Trivial hardware, panelize with
  any other order; unblocks classrooms immediately.
- **Phase B — instruments:** #1, #7, #9.
- **Phase C — analog flagships:** #2, #3, sequenced with the VGA module so
  the standalone-scope demo lands whole.

## HDL library additions

`la_capture` (trigger FSM + ring buffer + RLE), `sump_uart` (sigrok/SUMP
protocol so PulseView connects directly), `scope_capture` (decimation,
pre-trigger), `dds_fast` (parallel-DAC phase accumulator). Instruments get
golden-model testbenches; adapters need only pass-through checks.

## Deferred / substitution notes

| Item | Blocker | Path |
| --- | --- | --- |
| Differential/isolated probe front end | Scope-grade AFE design out of scope for rev 1 | #2 is DC-coupled low-voltage only; document limits loudly on silkscreen |
| TLC5540 / faster ADCs | No stock assets | AD9280 (stock) is fast enough for the curriculum |
| Current probe | Hall/shunt AFE needs care | INA-based boards (sensor #34, robot-power-dist) cover slow current; defer fast current |

## Review findings (2026-07-12)

- **#2 (scope) is a dual-PMOD module** — 8 data bits + ADC clock exceeds one
  socket's 8 IO; same host constraint as camera axs-050 / VGA axo-007, and
  the ADC clock needs the clock-capable pin tracked in `../BACKLOG.md`.
- **#5: prefer fixed-direction buffers over TXS0108E.** Auto-direction
  shifters are edge-rate sensitive and drive LEDs/long kit wires poorly;
  with 3-pin S/V/G sockets the direction is known per socket — use
  74AHCT125 (3.3->5) / 74LVC-class (5->3.3) per bank, or add a direction
  solder-jumper if TXS0108E is kept.
- **#6 Grove socket: CONFIRMED not in stock libraries.** Options: a
  generic `PinHeader_1x04_P2.00mm` footprint is pin-compatible with HY-2.0
  sockets (no shroud outline — add a courtyard/silk rectangle manually), or
  make a verified custom footprint. Qwiic side is stock
  (`JST_SH_SM04B-SRSS-TB` horizontal).
- **Footprint sweep results:** AD9280ARS has no default footprint on its
  symbol — assign stock `Package_SO:SSOP-28_5.3x10.2mm_P0.65mm`. All other
  parts verified to footprint level (74LVC245, TXS0108E, TCA9548A,
  MCP23017, USB/pin-socket connectors).
- **#1 part choice validated:** 74LVC245 inputs are 5 V-tolerant at
  VCC=3.3 V — the right family for a probe pod that must survive 5 V DUTs.
- **#3 buffer op-amp:** OPA356 (200 MHz CMOS RRIO, stock symbol+footprint)
  is the recommended R-2R buffer; name it in the schematic spec.

## Open decisions

- Whether #1 and #4 merge (breakout with a buffered analyzer tap) or stay
  separate at their very different price points.
- #5 socket format: three-pin S/V/G headers (matches the cheap kits) vs.
  four-pin Grove-style — or both on one board.
- Whether kits ship PulseView configs + a prebuilt bitstream so #1 works
  out of the box before students write their own capture core.
