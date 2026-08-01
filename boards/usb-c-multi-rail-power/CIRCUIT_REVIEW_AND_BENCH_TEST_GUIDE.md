# USB-C multi-rail power board: circuit review and bench-test guide

## Document purpose

This guide explains the `usb-c-multi-rail-power` prototype and provides a
repeatable manual-review, first-power-up, and bench-validation procedure. It is
derived from the implemented schematic/PCB, frozen BOM, design values,
architecture contract, simulation, and QA evidence in this directory.

The repository records **28 PASS, 5 CONDITIONAL, 7 OPEN, and 0 FAIL** preflight
results. No assembled-board evidence closes the electrical, thermal,
interoperability, fault, sequencing, or certification gates. Treat all
calculated values as hypotheses to measure.

## 1. What the board does

The board negotiates exactly **15 V at 3 A** from a suitable USB-C PD source.
A TPS25730AD PD controller contains the protected sink switch and deliberately
keeps its `PD_15V` output off if the source cannot satisfy the configured
voltage/current capability. Four independent TPSM63603 synchronous buck power
modules then generate simultaneous 3 A rails:

- 1.1 V at 3 A;
- 1.8 V at 3 A;
- 3.3 V at 3 A; and
- 5.0 V at 3 A.

There is no reduced-power 5 V/9 V/12 V fallback. All four buck channels default
on once the protected 15 V bus is available. Their EN and PG signals are
exposed, but the board does not implement a sequencer, per-rail crowbar, or
secondary output overvoltage protection.

### Functional block diagram

```text
                           CC1 / CC2
USB-C J1 ──────────────────────┐
                              v
VBUS_RAW ───────────────> TPS25730AD U1
   │                      PD negotiation + protected sink path
   ├── D1 TVS2200                 │
   ├── D2 negative clamp          │ only for valid 15 V / 3 A contract
   ├── C1 + C32-C35               v
   └── CC filters C2/C3        PD_15V bus
                                  │
             ┌────────────────────┼────────────────────┐
             v                    v                    v
       TPSM63603 U2         TPSM63603 U3          TPSM63603 U4/U5
        1.1 V / 3 A          1.8 V / 3 A          3.3 V and 5 V / 3 A
             │                    │                    │
        J4 / J5              J6 / J7              J8-J11 outputs
```

## 2. Safety and operating boundaries

- Use only a certified isolated USB-PD source or a current-limited PD emulator.
- Simultaneous full load is 33.6 W output and about 40 W estimated input. Use
  the Phoenix terminals, appropriate wire, fusing/test fixtures, and electronic
  loads. Keep each breadboard header at or below 0.5 A.
- Connect earth-referenced scope ground only to board GND. Use spring-ground or
  coax/differential probing for ripple; long probe leads produce false spikes.
- Never externally drive an output above nominal. Prebiased startup is
  supported by the modules, but system-level reverse-energy behavior remains
  an open test.
- The four rails start together by default. A downstream FPGA or ASIC may need
  rail sequencing, supervisor, and independent OVP that this generic board
  does not provide.
- Do not substitute a generic 5.5 V clamp on CC1/CC2. The correct protection
  must tolerate the USB-C CC short-to-VBUS fault environment.
- IEC ESD/surge and EMC work require controlled laboratory equipment. This
  board has not earned USB-IF, EMC, safety, or environmental certification.

## 3. Startup and power flow

1. Before attachment, U1 is in its VBUS-powered/dead-battery configuration.
   `VIN_3V3` is grounded as prescribed for this standalone mode.
2. A source detects the sink through CC1 or CC2 and applies initial VBUS.
3. U1's internal VBUS LDO generates `PD_LDO_3V3`; C5 and C6 stabilize its 3.3 V
   and 1.5 V internal rails.
4. U1 samples ADCIN1–ADCIN4. The dividers encode minimum 15 V, maximum 15 V,
   operating 3 A, maximum 3 A. PD5VMAX is strapped low.
5. If the source does not offer 15 V/3 A, U1 asserts capability mismatch and
   keeps the sink path off. There is intentionally no converter input.
6. After a valid explicit contract, U1's integrated protected high-voltage
   path slews `PD_15V` up while providing overvoltage and reverse-current
   protection.
7. C7 and all eight converter input MLCCs charge. The four EN pull-ups then
   allow U2–U5 to start.
8. Each module switches at its programmed frequency, regulates from a 1.0 V
   feedback reference, and releases its open-drain PG output when valid.

### Contract strap truth

| Input | Divider from `PD_LDO_3V3` | Decode | Meaning |
| --- | ---: | ---: | --- |
| ADCIN1, R1/R2 | 162 kΩ / 38.3 kΩ | 3 | Minimum voltage 15 V |
| ADCIN2, R3/R4 | 140 kΩ / 60.4 kΩ | 4 | Maximum 15 V; disable on capability mismatch |
| ADCIN3, R5/R6 | 162 kΩ / 38.3 kΩ | 3 | Operating current 3 A |
| ADCIN4, R7/R8 | 191 kΩ / 9.53 kΩ | 1 | Maximum current 3 A |
| Reserved pin 26, R9 | 10 kΩ to GND | required | Standalone configuration |
| PD5VMAX, R10 | 10 kΩ to GND | 0 | PD operation above 5 V enabled |

All values are 1% E96. An incorrect divider can change the requested contract
or mismatch policy, so verify installed values before applying expensive loads.

## 4. External interfaces and test points

### Connectors

| Reference | Signals | Use / limit |
| --- | --- | --- |
| J1 | USB-C VBUS, GND, CC1, CC2 | PD input; USB data and SBU are unused |
| J2 | 3V3, GND, FAULT_N, CAP_MIS_N, four EN/PG pairs | DNP control/sequencing header |
| J3 | 3V3, GND, I2C SDA, I2C SCL | DNP PD diagnostic header |
| J4 / J6 / J8 / J10 | rail, GND | DNP Phoenix 1715721 terminals; intended full-load outputs |
| J5 / J7 / J9 / J11 | rail, rail, GND, GND | DNP light-load headers; ≤0.5 A |

Core SMT manufacture leaves J2–J11 unpopulated. Manual/secondary assembly is
therefore required before ordinary output testing.

### Test points

| TP | Net | Purpose |
| --- | --- | --- |
| TP1 | `VBUS_RAW` | Raw source VBUS, narrow instrumentation branch only |
| TP2 | `PD_15V` | Protected bus after U1 |
| TP3 / TP4 | CC1 / CC2 | High-impedance PD observation |
| TP5 | GND | Measurement reference |
| TP6 / TP7 / TP8 / TP9 | 1.1 V / 1.8 V / 3.3 V / 5.0 V | Rail output measurement |
| TP10 / TP12 / TP14 / TP16 | corresponding EN | Active-high enable control/observation |
| TP11 / TP13 / TP15 / TP17 | corresponding PG | Open-drain power-good observation |
| TP18 | `PD_SINK_EN_N` | PD protected-path enable/status observation |

J2 pinout is: 1=3V3, 2=GND, 3=PD_FAULT_N, 4=CAP_MIS_N,
5/6=EN/PG 1.1 V, 7/8=EN/PG 1.8 V, 9/10=EN/PG 3.3 V, and
11/12=EN/PG 5.0 V. EN may be pulled low externally; never drive it above the
local 3.3 V logic rail. PG is open-drain with a 47 kΩ local pull-up.

## 5. Component-by-component circuit review

### 5.1 USB-C and PD protected input

| Ref. | Part / datasheet summary | Function and why needed | If absent/open | If shorted, wrong, or misassembled |
| --- | --- | --- | --- | --- |
| J1 | GCT USB4105-GF-A-120 USB-C receptacle | Reversible power/CC input | No input; open CC can make one orientation fail; partial VBUS/GND solder can pass light load but heat later | VBUS–GND trips source; CC–VBUS may damage U1; shell-stake defects reduce retention |
| U1 | [TI TPS25730ADREFR](https://www.ti.com/product/TPS25730A), autonomous USB-C/PD sink controller with integrated protected high-voltage sink path | Negotiates exactly 15 V/3 A, rejects mismatch, controls inrush, OVP, and reverse current | No explicit contract or protected bus; all rails stay off | Wrong suffix/strap can change power-path architecture or request policy; exposed-pad/QFN solder is electrically and thermally critical |
| D1 | [TI TVS2200DRVR](https://www.ti.com/product/TVS2200), 22 V standoff flat-clamp TVS | Shunts positive VBUS surge/ESD events | U1 sees higher positive transient stress | Short is VBUS-to-GND; long inductive routing ruins clamping effectiveness |
| D2 | Vishay SS34-E3/57T, 3 A/40 V Schottky | Cathode to VBUS, anode to GND; handles negative disconnect/transient events | Negative VBUS can go farther below GND | Short kills input; reversed polarity does not perform the intended clamp |
| C1 | Murata GRM31CR71H475KA12L, 4.7 µF X7R | Raw-port local bypass | More VBUS bounce and controller susceptibility | Short trips source. Value field says 25 V while frozen `...H...` MPN is a higher-rated family; normalize documentation |
| C2/C3 | 330 pF, 50 V C0G | CC1/CC2 filtering without a low-voltage shunt | More CC noise/EMI susceptibility | Short prevents attachment; excessive capacitance can disturb PD signaling |
| C32–C35 | GRM188R71H103KA01D, 10 nF X7R | Local bypass at U1 VBUS/VBUS_IN pin group | Higher local transient impedance | Short grounds VBUS; exact placement matters more than bulk capacitance |

U1 tolerates/monitors higher CC fault voltages, but no dedicated external IEC
ESD/short-to-VBUS protector is fitted. That remains an explicit pre-compliance
decision, not an oversight to fix with an arbitrary low-voltage TVS.

### 5.2 PD controller support and diagnostics

| Refs. | Value / part | Function | If omitted or wrong |
| --- | --- | --- | --- |
| C5 / C6 | GRM31CR71E106KA12L, 10 µF, 25 V X7R | Stabilize U1 LDO_3V3 and LDO_1V5 | U1 may reset or become unstable. Exact DC-bias retention must satisfy 65.4% and 58.8% gates respectively |
| R11 / R12 | 3.3 kΩ | I2C pull-ups to PD_LDO_3V3 | Diagnostics fail open; too small overloads U1/open-drain drivers |
| R13 | 10 kΩ | Required `PD_FAULT_N` pull-up | Fault line floats and is unreadable |
| R39 / R40 | 47 kΩ | Pull up `CAP_MIS_N` and `PD_SINK_EN_N` | Capability/enable status can float or take the wrong default |
| C7 | Panasonic 25SVPF47M, 47 µF/25 V conductive-polymer | Guaranteed bulk energy on protected 15 V bus and part of the inrush/capacitance budget | Bus relies only on bias-derated MLCCs; load steps worsen | Reverse polarity or short is severe; inspect polarity and solder |
| R14 + C9 | 1 MΩ + 4.7 nF C0G | DC bleed/AC bond between USB shell and circuit ground | Shell floats if both absent; EMI/ESD behavior changes | A short/hard bond changes chassis current and must be an explicit enclosure decision |

### 5.3 Four TPSM63603 converter channels

U2–U5 are [TI TPSM63603RDHR](https://www.ti.com/product/TPSM63603) modules.
Each integrates controller, MOSFETs, and inductor, operates from 3–36 V, and
delivers up to 3 A. The module needs external input/output capacitors, feedback,
frequency programming, EN/PG bias, and correct thermal land/vias.

| Rail | Module | RT / frequency | Feedback top / bottom | Output capacitors | Effective minimum |
| --- | --- | ---: | ---: | --- | ---: |
| 1.1 V | U2 | R15 33.2 kΩ / 400 kHz | R18 1.00 kΩ / R19 10.0 kΩ | C13–C16, 4×100 µF | 250 µF |
| 1.8 V | U3 | R21 22.1 kΩ / 600 kHz | R24 8.06 kΩ / R25 10.0 kΩ | C20–C21, 2×100 µF | 120 µF |
| 3.3 V | U4 | R27 16.5 kΩ / 800 kHz | R30 23.2 kΩ / R31 10.0 kΩ | C25–C26, 2×47 µF | 40 µF |
| 5.0 V | U5 | R33 13.0 kΩ / 1 MHz | R36 40.2 kΩ / R37 10.0 kΩ | C30–C31, 2×47 µF | 25 µF |

| Refs. per channel | Purpose | If absent or wrong |
| --- | --- | --- |
| C10/C11, C17/C18, C22/C23, C27/C28 | Two 4.7 µF/50 V X7R input capacitors local to each module | Input ripple/ringing and conducted EMI rise; one short collapses the shared bus |
| C12, C19, C24, C29 | 1 µF VCC bypass capacitors | Internal bias can become noisy/unstable. Frozen MPN is GRM188R71C105KA12D; value text is conservatively “6.3 V” |
| R16, R22, R28, R34 | 100 kΩ EN pull-ups to PD_LDO_3V3 | Omission leaves default enable uncertain; short to GND keeps that channel off |
| R17, R23, R29, R35 | 47 kΩ PG pull-ups | PG unreadable if omitted; PG is status, not a load supply |
| R20, R26, R32, R38 | 0 Ω RBOOT–CBOOT links | Populated efficiency option; DNP slows switch edge/helps EMI per design option. Wrong assembly changes switching behavior |
| Feedback pairs | Set output from the module's 1.0 V reference | Top open tends toward minimum/incorrect output; bottom open can command dangerous high output. Verify before connecting loads |
| RT resistors | Set four intentionally different switching frequencies | Open/incorrect RT changes frequency, loss, ripple, EMI, and possibly thermal margin |

The custom 4×6 mm RDH0030A footprint follows TI's assembled EVM geometry.
Four thermal vias under each module must be filled/planarized from the component
side. Missing fill can wick solder, create voids, tilt the module, and increase
thermal resistance. X-ray inspection is strongly recommended.

### 5.4 Output capacitors and connectors

| Refs. | Exact MPN / role | What happens if missing or wrong |
| --- | --- | --- |
| C13–C16, C20–C21 | Murata GRM32ER60J107ME20L, 100 µF/6.3 V X5R | 1.1/1.8 V loop stability and transient reservoir. Bias retention gates are tight: 91.9% and 88.2% after tolerance/temperature assumptions |
| C25/C26, C30/C31 | Murata GRM32ER71A476ME15L, 47 µF/10 V X7R | 3.3/5 V stability and transient reservoir; calculated gates are 62.6% and comfortably above 25 µF respectively |
| J4/J6/J8/J10 | Phoenix 1715721 terminal option | Intended 3 A connection. Missing terminal means no safe ordinary full-load interface; poor solder/wire torque heats |
| J5/J7/J9/J11 | Duplicated pin headers | Convenient only for light load. At 3 A, Dupont leads/breadboards create drop, heat, and unsafe contacts |

MLCC nameplate capacitance is not effective capacitance. DC bias, tolerance,
temperature, aging, and lot/part substitution must be included. Do not replace
these capacitors merely by matching the printed µF value.

## 6. Datasheet summary and design interpretation

| Device | Key official facts | Interpretation on this board |
| --- | --- | --- |
| TPS25730A | Autonomous USB-C/PD sink controller; TPS25730AD has integrated high-voltage sink path with slew control, OVP and reverse-current protection; VBUS/VBUS_IN recommended to 22 V and 28 V absolute max; internal VBUS LDO supports dead-battery startup | ADC straps must be sampled correctly and protected PPHV must remain off on mismatch. Capture the source contract and TP2 rather than assuming a 15 V label proves behavior |
| TPSM63603 | 3–36 V input, 1–16 V output, 3 A synchronous buck module; integrated inductor/MOSFETs; 200 kHz–2.2 MHz programmable frequency; EN, PG, protection, and spread-spectrum/EMI-oriented package | 15 V input is suitable. Four channels can each supply 3 A, but simultaneous thermal and input-power margin are system questions, not guaranteed by the per-channel rating |
| TVS2200 | 22 V standoff, maximum 28.4 V clamp at 40 A 8/20 µs, 40 A surge capability, 105 pF typical | Compatible with legal 20 V VBUS faults and placed on raw VBUS; actual board surge performance depends heavily on loop inductance/layout and lab validation |
| GRM31CR71H475KA12L | Murata 4.7 µF X7R 1206 family with 50 V encoded rating | Eight parts serve both local converter bypass and protected-bus capacitance budget. Archive exact DC-bias curves with the purchase lot |
| 25SVPF47M | Panasonic 47 µF, 25 V conductive-polymer capacitor | Supplies reliable bulk capacitance with −20% corner used in the analysis; observe polarity and ripple/temperature limits |

Official references: [TPS25730A datasheet/product](https://www.ti.com/product/TPS25730A),
[TPSM63603 datasheet/product](https://www.ti.com/product/TPSM63603),
[TVS2200 datasheet/product](https://www.ti.com/product/TVS2200),
[Murata GRM31CR71H475KA12L sheet](https://www.murata.com/en-eu/api/pdfdownloadapi?cate=luCeramicCapacitorsSMD&partno=GRM31CR71H475KA12L),
and [Panasonic 25SVPF47M](https://industrial.panasonic.com/ww/products/pt/os-con/models/25SVPF47M).
Use the current revision and exact orderable suffix at purchase time.

## 7. Calculated targets and margins

### Output and input power

| Item | Calculated target | Bench significance |
| --- | ---: | --- |
| Maximum total output | 33.6 W | 1.1×3 + 1.8×3 + 3.3×3 + 5×3 |
| Conservative input | 39.84 W | Uses preliminary efficiencies 75%, 80%, 85%, 88% |
| 15 V input current | 2.656 A | Leaves about 0.344 A / 5.16 W below a 45 W contract before transient uncertainty |
| Protected-bus spine | 6.55 mΩ, 17.4 mV, 46.2 mW | Full-length copper estimate at 2.656 A; validate local necks and vias |
| Behavioral inrush | 0.295 A | 3.3 V/ms into 84.6 µF nominal; simplified averaged model |
| Behavioral full-load bus | 14.602 V | Model with 149 mΩ source/hot switch and 2.673 A stimulus |

### Capacitance evidence gates

| Bank | Nominal | Required effective result / retention |
| --- | ---: | --- |
| Protected 15 V bus | C7 47 µF + 8×4.7 µF = 84.6 µF | Positive worst 97.76 µF <100 µF; MLCCs need ≥32.7% retention at negative corner to stay ≥47 µF |
| U1 LDO_3V3 / LDO_1V5 | 10 µF each | Vendor curve retention ≥65.4% / ≥58.8%; positive tolerance 11 µF below 25 µF maximum |
| 1.1 V output | 400 µF | ≥250 µF; calculated retention requirement 91.9% |
| 1.8 V output | 200 µF | ≥120 µF; calculated retention requirement 88.2% |
| 3.3 V output | 94 µF | ≥40 µF; calculated retention requirement 62.6% |
| 5.0 V output | 94 µF | modeled exact bank about 48 µF effective; 32.6 µF after stated corners >25 µF |

### Regulation and thermal screening

| Rail | Resistor-only expected range | Preliminary module loss / temperature rise |
| --- | ---: | ---: |
| 1.1 V | 1.098–1.102 V | 1.10 W / +37 °C |
| 1.8 V | 1.790–1.822 V | 1.35 W / +45 °C |
| 3.3 V | 3.274–3.367 V | 1.75 W / +59 °C |
| 5.0 V | 4.940–5.101 V | 2.05 W / +69 °C |

The temperature estimates use 33.5 °C/W and exclude mutual heating, enclosure,
airflow, copper/process variation, and ambient rise. The 5 V channel is the
first thermal focus. Resistor-only voltage ranges also exclude module reference,
load regulation, ripple, DMM error, and PCB drop.

## 8. Manual review checklist

- Confirm J1 CC1/CC2 separation and every VBUS/GND contact. Inspect shell
  stakes and connector coplanarity/retention.
- Verify exact U1 and U2–U5 suffixes, orientation, exposed-pad solder, and
  thermal-via fill/planarity. X-ray all five power QFNs/modules if possible.
- Verify D1/D2 and polarized C7 orientation.
- Measure R1–R10 strap values in-circuit or before U1 population; compare
  divider ratios with the table.
- Confirm C7 plus all eight module input MLCCs are the exact approved MPNs.
- Normalize conservative value-field voltage labels versus frozen Murata MPN
  ratings so schematic, BOM, incoming inspection, and purchase order agree.
- Verify each feedback pair, RT resistor, and output capacitor bank by channel;
  swapping the 1.1 V and 5 V feedback networks can destroy a load.
- Confirm J2–J11 DNP/population state matches the planned assembly variant.
- Check continuity and isolation between all four outputs. No output should be
  shorted to another rail or to the 15 V bus.
- Inspect the 5 mm In2 bus spine, branch vias, output planes, and terminal
  solder for voids, neck-down damage, and unintended copper exposure.

## 9. Ordered bench-test procedure

Stop on the first unexpected result. Record board serial/revision, assembly
variant, source/cable, equipment and calibration, ambient, raw waveform files,
photos, operator, and disposition.

### A. Unpowered checks

1. With USB and loads disconnected, inspect and complete the checklist above.
2. Measure VBUS_RAW-to-GND, PD_15V-to-GND, and every output-to-GND resistance in
   both meter polarities. Investigate a hard short.
3. Check rail-to-rail isolation and terminal polarity.
4. Verify ADC divider values and that EN defaults high through 100 kΩ while PG
   has 47 kΩ pull-up paths.

### B. PD contract and protected path, no converter loads

1. Use a PD analyzer/emulator capable of controlled advertised PDOs. Start with
   a 15 V/3 A-capable source and no external rail load.
2. Attach in both cable orientations. Confirm the explicit 15 V/3 A contract,
   TP1 raw VBUS, TP2 protected-bus slew, CAP_MIS_N, PD_FAULT_N, and SINK_EN_N.
3. Repeat with sources offering only 5 V, 9 V, 12 V, 15 V below 3 A, and an
   adequate 15 V/3 A source. In every mismatch case, TP2 must remain off.
4. Repeat across at least three independent ≥45 W adapters and representative
   cables. Record attach time, retries, resets, and bus overshoot.

### C. First rail power-up

1. Power from a valid source with no external load. Observe all four rails,
   EN, and PG simultaneously if possible.
2. Confirm monotonic startup, no output exceeding its limit, and no unexpected
   rail-to-rail ordering claim. Record actual timing.
3. Measure rail DC voltage at both the test point and populated terminal. Use
   the resistor-only ranges as a review aid, not final acceptance limits.
4. Pull each EN low individually through J2/test fixture; confirm only the
   corresponding rail turns off and its PG deasserts. Never drive EN high from
   an external 5 V source.

### D. Individual load sweeps and dynamics

1. For each rail use its full-load terminal, short heavy leads, remote DMM
   sense at the terminal, and a suitable electronic load.
2. Sweep 0, 0.1, 0.5, 1, 2, and 3 A while other rails are unloaded. Record DC
   voltage, input current, module/terminal/capacitor temperature, and PG.
3. Apply 10%↔100% load steps. Capture undershoot, overshoot, settling, PG, and
   input-bus movement with probe bandwidth explicitly recorded.
4. Measure ripple using a spring ground or coax at the terminal/capacitor.

### E. Combined load and thermal soak

1. Increase all rails in stages while monitoring total input. Confirm the PD
   contract remains stable and TP2 does not collapse.
2. Run each channel at 3 A, then all four together at 3 A for 60 minutes at
   room and worst intended ambient.
3. Log U1, U2–U5, J1, C7, output capacitors, terminals, and bus/plane hot spots.
   Compare especially U5 against the preliminary +69 °C rise estimate.
4. Stop before exceeding component junction/case, PCB, connector, wire, or
   enclosure limits. Case temperature is not junction temperature.

### F. Fault, prebias, and reverse-energy tests

1. Using a protected fixture, current-limit/short each rail individually and
   then test planned simultaneous-fault cases. Capture current, VOUT, PG,
   module temperature, PD bus, and recovery mode.
2. Test hot-plug with zero load and maximum permitted preload.
3. With USB absent, apply a controlled prebias below nominal to one output and
   then attach USB. Verify monotonic startup and reverse current.
4. Perform current-limited reverse injection only under a written limit plan.
   Confirm other rails and PD_15V do not rise dangerously.
5. A module surviving one short does not validate repeated fault energy or
   enclosure safety; cool and inspect between tests.

### G. Release-only testing

Complete USB interoperability, CC short-to-VBUS/IEC protection decision, ESD,
surge, conducted/radiated EMC, product safety, FPGA-specific sequencing/OVP,
and production environmental compliance in suitable labs. The bare module's
successful bench test is not a compliance certificate.

## 10. Troubleshooting map

| Symptom | First measurements | Likely areas |
| --- | --- | --- |
| No attach either orientation | CC1/CC2, TP1, source log | J1, C2/C3 short, U1 solder/power |
| One orientation fails | compare CC1/CC2 continuity | one J1 CC contact/trace/U1 pin |
| Contract exists but TP2 is zero | CAP_MIS_N, SINK_EN_N, FAULT_N, source PDO | ADC straps, U1 protected path, mismatch policy |
| TP2 is 5/9/12 V | analyzer contract and ADC ratios | wrong R1–R10 value, U1 variant, source/analyzer interpretation; stop immediately |
| All rails zero with TP2 valid | PD_LDO_3V3, all EN pins | LDO caps, EN pull-ups, common assembly problem |
| One rail zero | EN, PG, VCC, feedback, local input | module solder, channel passives, output short |
| One rail too high | feedback node and divider values | open bottom resistor, wrong top value, solder bridge; disconnect loads |
| Ripple/oscillation | effective COUT, probing, input ripple | wrong/substituted MLCCs, solder, layout, false long-ground measurement |
| PD resets at combined load | TP1/TP2 droop, input current, temperatures | source/cable margin, U1 path, inrush, total efficiency |
| Hot 5 V module | VOUT current, switch frequency, airflow | expected worst channel, poor thermal-pad/vias, wrong RT, overload |

## 11. Bench record template

| Field | Record |
| --- | --- |
| Board revision / serial / assembly variant | |
| DNP and exact-MPN audit | |
| PD sources, cables, analyzer IDs | |
| DMM/scope/load/thermal equipment and calibration | |
| Ambient, airflow, enclosure state | |
| Contract/mismatch results, both orientations | |
| Startup/EN/PG timing | |
| Per-rail 0–3 A regulation/ripple/load-step results | |
| Combined-load input power and stability | |
| 60-minute temperature table / thermal images | |
| Fault/prebias/reverse-injection results | |
| Deviations and raw evidence paths | |
| Reviewer / date / disposition | |

## 12. Review conclusion

The board has a clear fail-closed input policy: its converter tree should see
power only after an explicit 15 V/3 A contract. The four-module topology is
straightforward and independently controllable, but the simultaneous 33.6 W
load leaves limited source and thermal margin. The highest-priority closures
are actual PD source/cable rejection behavior, exact capacitance retention,
full-load regulation/dynamics, module and connector thermal soak, fault and
reverse-energy behavior, CC protection strategy, and any downstream system's
sequencing/OVP requirements.
