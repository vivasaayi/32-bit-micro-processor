# AXA-005 8-channel RC servo bank: circuit review and bench-test guide

## Document purpose

This document explains the `axa-005-servo-bank` prototype at component level
and turns the design evidence into a practical manual-review and bench-test
plan. It is based on the generated schematic (`generate_design.py`, rev
0.1-schematic), the module README, and the actuator-line overview in
`../README.md`.

**This board has never been fabricated.** Repository status is: schematic
generated, ERC clean (0/0), netlist reviewed, PCB laid out, DRC clean (0
violations, 0 unconnected), fab package exported — but **not released**. There
is no physical board and no bench evidence of any kind. Every voltage, current, and timing value below is a
design target derived from the schematic and manufacturer datasheets, to be
verified on a first article that does not yet exist. Trace widths, copper
ratings, and thermal behavior are unknowable until layout is done; where this
guide refers to them it states assumptions that layout review must replace
with facts.

## 1. What the board does

The board is an 8-channel RC servo fan-out PMOD module. A host FPGA (or any
3.3 V PMOD source) drives eight independent PWM lines into a single SN74HCT541
octal buffer. The buffer is deliberately powered from 5 V, not from the PMOD
3.3 V: its TTL-threshold inputs (VIH = 2.0 V) accept the host's 3.3 V CMOS
levels while its outputs swing to 5 V. That is the intended 3.3 V-to-5 V
level-shift lesson. That 5 V rail (**V5BUF**) comes from U2, an AP2204K-5.0
LDO fed from VSERVO — the buffer is *not* wired straight to the servo pack,
because the '541's recommended supply tops out at 5.5 V (Section 3.3). Each buffered output passes
through a 100 Ω series resistor to one of eight standard SIG/V+/GND servo
headers. Servo power enters only on the J3 screw terminal — never through the
PMOD. A solder jumper (JP1) grounds the buffer's active-low output enables;
cutting it forces all eight signal outputs high-impedance (R17 pulls the
enables to V5BUF so the cut state is defined).

There is no PWM generator, no microcontroller, and no PCA9685 on the board —
generating eight phase-aligned 50 Hz channels in FPGA fabric is the curriculum
point. There is also, in the current revision, **no fuse, no polyfuse, no
reverse-polarity protection, and no per-channel current limit** on VSERVO
(an explicitly deferred line decision). The module is a buffer and a power
distribution point, nothing more; all rail protection is the bench supply's
job until that decision lands.

### Functional block diagram

```text
PMOD host (3.3 V logic)                    external servo supply 5-6 V
        |                                            |
        v                                            v
J1 PMOD plug (Type 1 GPIO)                 J3 screw terminal (VSERVO, GND)
 pins 1-4,7-10 = PWM1..PWM8                          |
 pins 5,11 = GND   pins 6,12 = 3V3 (unused)          +--> C2,C3,C4 3x10uF bulk
        |                                            +--> J4..J11 servo V+
        |                                            |
        |                                            v
        |                                   U2 AP2204K-5.0 LDO
        |                                   (C5 in, C6 out, EN tied to VIN)
        |                                            |
        |                                            v
        |                                     V5BUF (regulated 5 V)
        v                                            +--> C1 100nF at U1
   A1..A8 inputs                                 VCC (V5BUF)
        |                                            |
        +---------------> U1 SN74HCT541 <------------+
                          octal 3-state buffer
   ~OE1/~OE2 <--- OE_N net <--- JP1 (bridged: OE_N=GND, outputs ON)
                              <--- R17 10k to V5BUF (JP1 cut: hi-Z)
                          |
                 Y1..Y8 outputs (swing to V5BUF = 5 V)
                          |
                 R1..R8 100R series, one per channel
                          |
                          v
        J4..J11 servo headers, each: 1 SIG, 2 VSERVO, 3 GND
                          |
                          v
                up to eight RC servos (grounds join on this module)
```

## 2. Safety and scope boundaries — actuators move

This module drives geared actuators. A hobby servo horn develops enough torque
to pinch fingers, strike nearby objects, snap its own gears against a hard
stop, and drag wiring into itself. The following rules are not optional:

- **Hands clear before the first commanded movement.** At power-up, or at the
  instant a valid pulse train first appears, a servo can slam at full speed to
  the commanded position from wherever its horn happens to be. Treat every
  first power-up and every firmware load as a potential full-travel slew.
  Remove horns, or leave the mechanism unloaded and clear, for all bring-up.
- **Current-limited first power, always.** Set the bench supply current limit
  low for the first tests (see the ordered procedure) and raise it only as the
  test plan requires. There is no fuse on this board.
- **Stall currents are large.** Typical estimates (marked as such — verify
  against the actual servos used): an SG90-class micro servo stalls at roughly
  0.7–1 A; an MG996R-class standard servo stalls at roughly 2–3 A at 6 V.
  These are typical hobby figures, not datasheet guarantees.
- **Servos draw large transients even unloaded.** A step command produces a
  hard acceleration; the motor draws near-stall current for tens of
  milliseconds. Eight servos given a simultaneous step command transient
  together. This is why C2–C4 exist and why the supply and wiring matter.
- **Never hot-plug or hot-unplug a servo connector while VSERVO is powered.**
  The three pins do not make or break in a controlled order; a momentary
  SIG-to-V+ or V+-to-GND scrape is possible, and the inductive motor load
  arcs the contacts. Power down VSERVO, change connectors, power up.
- **Rail sequencing:** bring the logic side (host 3.3 V / PWM idle-low) up
  first, then VSERVO; remove VSERVO before the logic side. Reasons and the
  one datasheet nuance that complicates this are in section 3.
- **ONE SERVO FIRST.** Bring the board up with a single servo, on one channel,
  commanded to mid-range (1.5 ms), before ever populating the full bank.
- A working single-servo demo is not a qualification of the 8-channel current
  path, connector heating, or brown-out behavior. Those are separate tests.
- This is a low-voltage board; the hazards here are mechanical (motion) and
  thermal (stall heating, undersized contacts), not electrical shock.

## 3. Power and control sequence

1. VSERVO from J3 powers U2 (the LDO), the bulk capacitors, and every servo
   header V+ pin directly. Nothing on the board is powered from the PMOD 3V3
   pins; they land only on a schematic power flag.
2. With JP1 bridged (the as-designed default), OE_N is grounded, so U1's
   ~OE1/~OE2 are both low and all eight buffers drive. With JP1 cut, R17
   (10 kΩ to V5BUF) pulls OE_N high and all eight Y outputs are
   high-impedance — the datasheet function table confirms either enable high
   forces Z on all outputs.
3. Host PWM (3.3 V CMOS) arrives on A1–A8. HCT input thresholds are
   VIH ≥ 2.0 V, VIL ≤ 0.8 V, so 3.3 V logic clears the high threshold with
   1.3 V of margin.
4. Y1–Y8 reproduce the input logic, swinging to V5BUF (5 V) levels
   (VOH ≥ 3.84 V at VCC = 4.5 V, −6 mA; near rail at the microamp loads a
   servo signal input presents), through R1–R8 to the SIG pins.
5. The servo interprets a 50 Hz pulse train, nominally 1.0–2.0 ms pulse width,
   1.5 ms = mid-range, and drives its horn accordingly.

### Why logic must be up before VSERVO (and one caveat)

If VSERVO rises while the A inputs are floating (PMOD unplugged, or host pins
tri-stated), the buffer inputs are undefined. TI's own layout guideline for
this device says unused inputs "must not ever be left floating" because the
result is undefined operational states. Undefined states on Y1–Y8 mean
arbitrary pulse-like edges on eight servo signal lines: servos can twitch,
jump, or slew with no command ever having been issued. Therefore: host
connected and driving all eight lines to a defined level (idle low) **before**
VSERVO is applied, and VSERVO removed **before** the host is detached.

The caveat: with VSERVO absent and the host driving 3.3 V highs, the input
voltage exceeds VCC (= 0 V), which is an input-clamp condition — the datasheet
limits input clamp current to ±20 mA when VI > VCC and warns that
absolute-maximum exposure "for extended periods may affect device
reliability." Current through the clamp also back-feeds the unpowered VSERVO
net. The clean resolution is a software one: hold all eight PWM outputs
**logic low** (not high, not floating) until VSERVO is confirmed present,
then start the pulse trains. Idle-low is also the correct servo-signal idle
state, so this costs nothing. How much clamp current actually flows through
R-less inputs from a 3.3 V FPGA pin must be checked on the bench; do not
leave PWM lines held high into an unpowered board as a habit.

### 3.3 The 6 V question — resolved by the U2 LDO

**Original finding (now fixed):** the design allowed VSERVO up to 6 V while
wiring it straight to the '541's VCC. The SN74HCT541 **recommended operating
VCC maximum is 5.5 V** (absolute maximum 7 V). At 6 V the buffer sat between
recommended and absolute maximum: not damaged, but TI does not guarantee
datasheet parametrics there — "functional operation of the device at these or
any other conditions beyond those indicated under Recommended Operating
Conditions is not implied." A second, subtler consequence: R17 pulled the
enable inputs up to the *same* 6 V rail, and the '541's input absolute maximum
is VCC + 0.5 V, so the cut-JP1 state was itself marginal.

**The fix:** U2 (AP2204K-5.0) regulates VSERVO down to a dedicated 5 V logic
rail, **V5BUF**, which powers U1's VCC, its decoupling C1, and the R17 enable
pull-up. The servo headers keep the full 5–6 V VSERVO rail, so 6 V
high-torque servos remain supported — only the logic is regulated. Because
both the supply and the enable pull-up now reference V5BUF, the '541 is inside
its recommended range and its input abs-max is respected at any legal VSERVO.

Why an LDO and not simply "restrict the module to 5 V": the servo bank is part
of the robot line, where 6 V packs are a legitimate torque choice. The
AP2204K accepts up to **24 V** in, so it introduces no new marginal spec of
its own (a 6.0 V-max regulator would merely have relocated the problem). It
drops out gracefully too: at VSERVO = 5.0 V the buffer load is only a few mA,
so V5BUF sits within tens of mV of the input — still far above the 4.5 V
recommended minimum.

Bench consequence: **V5BUF should read ≈5.0 V regardless of whether you feed
5 V or 6 V into J3.** That is the one-line proof the fix works (Phase B).

## 4. External interfaces

| Reference | Pins/signals | Intended use |
| --- | --- | --- |
| J1 | 12-pin PMOD plug, Type 1 GPIO | Host connection: pins 1–4 = PWM1–PWM4, 7–10 = PWM5–PWM8, 5/11 = GND, 6/12 = 3V3 (present, unused by this board) |
| J3 | 2-pos 5.08 mm screw terminal | VSERVO input: pin 1 VSERVO (5–6 V), pin 2 GND. The only permitted servo-power entry |
| J4–J11 | 1x3 2.54 mm vertical headers | Servo channels 1–8, pin order 1 SIG / 2 VSERVO / 3 GND (standard servo lead order) |
| JP1 | 2-pad solder jumper, bridged | Output enable: bridged = outputs on; cut = all outputs hi-Z (safe default for bring-up, see 5.2) |

There are no test points defined in the schematic. Until layout adds them,
probe at component pads: U1 pin 20 (VCC), pin 10 (GND), pins 2–9 (A1–A8),
pins 11–18 (Y8–Y1), pins 1/19 (~OE1/~OE2 = OE_N), the J3 terminals, and each
header SIG pin downstream of its series resistor. Adding proper test points
for VSERVO, GND, OE_N, and at least one A/Y pair is a layout-review
recommendation from this document.

## 5. Component-by-component review

### 5.1 Buffer and connectors

| Ref. | Part / datasheet summary | Function and why needed | If absent/open | If shorted, wrong, or misassembled |
| --- | --- | --- | --- | --- |
| U1 | [TI SN74HCT541DW](https://www.ti.com/product/SN74HCT541), octal 3-state buffer, SOIC-20W ([datasheet SCLS306E](https://www.ti.com/lit/ds/symlink/sn74hct541.pdf)) | The level shifter: TTL inputs (VIH 2.0 V) accept 3.3 V; outputs swing to V5BUF (5 V); also isolates FPGA pins from the servo cable environment | No servo signals at all; FPGA pins must never be wired to servos directly as a workaround | Rotated package swaps A/Y and enables — outputs fight the host and enables see signal levels; solder bridge between adjacent Y pins ties two servo channels together; VCC–GND short drags down V5BUF (and loads U2, not the servo pack directly) |
| J1 | 12-pin PMOD plug (shared line template) | Carries eight host PWM lines and ground reference; the 3V3 pins are intentionally unused | No host control; floating A inputs if VSERVO applied anyway (servo twitch risk, section 3) | Pin-shifted mating drives PWM into GND/3V3 pins; verify the plug's pin-1 orientation against the host before first attach |
| J3 | Phoenix MKDS 1,5/2-5,08 class screw terminal (exact MPN marked TBD in the design) | Sole servo-power entry; grounds join here; 5.08 mm screw terminal accepts wire suitable for the bank current | No servo power | Reversed wiring applies −VSERVO to U1 and all servos with **no reverse protection fitted** — expect damage; loose screws under 8-servo load heat and drop voltage. Terminal ampacity (typically in the 13.5–17.5 A class for this family) must be confirmed against the final MPN's datasheet |
| J4–J11 | Generic 1x3 2.54 mm vertical headers (MPN TBD) | One servo per header, SIG/V+/GND matching the standard servo lead | That channel is unusable | An off-by-one plug (servo shifted one pin) puts V+ on SIG and GND on V+ — commonly fatal to the servo electronics; 2.54 mm header contacts are typically rated only ~3 A, which an MG996R-class stall approaches or exceeds (section 6) |
| JP1 | Solder jumper, bridged by default (not in BOM/POS) | Grounds ~OE1/~OE2 so outputs drive; cutting it is the hardware kill for all eight signals | OE_N floats **only if R17 is also missing**; with R17 fitted, an open JP1 = outputs hi-Z (defined, safe) | Re-bridging with a solder blob to an adjacent net could tie OE_N elsewhere; inspect after any rework |

### 5.2 The output-enable network: the bring-up safety default

JP1 bridged grounds both active-low enables; the datasheet function table is
unambiguous: **either** enable high forces all eight outputs to Z. With
outputs hi-Z, a connected servo sees a floating SIG line and (in typical
hobby servos) stops driving — it "releases," holding no position and making
no commanded movement. R17 (10 kΩ to V5BUF) exists so that a cut JP1 leaves
OE_N defined-high rather than floating.

For first bring-up this document recommends **starting with JP1 cut** (or
never bridged, if the fab default can be ordered open): power sequencing,
rail measurements, and PWM verification at the A inputs can all be done with
every output guaranteed hi-Z, then the jumper is bridged for the one-servo
test. Two things must be explicitly verified on the first article, not
assumed:

1. With JP1 cut and the board powered, OE_N reads ≈ V5BUF (5 V) and **every** Y pin
   is hi-Z (no PWM leaks through; a servo plugged in does not move).
2. The chosen servos actually release on a floating signal line. Most do;
   some digital servos hold last position. Check with the servos on hand
   before relying on hi-Z as a safety state.

Datasheet disable time (tdis, ~OE to Y) is ≤ 38–50 ns depending on VCC and
load — electrically instant. But hi-Z stops the *command*, not the motion
already in progress and not the servo's internal power: JP1/OE is a signal
kill, **not** an e-stop for a stalled or runaway mechanism. The VSERVO supply
switch is the actual power kill.

### 5.3 Series resistors and enable pull-up

| Refs. | Value / part | Function | If omitted or wrong |
| --- | --- | --- | --- |
| R1–R8 | 100 Ω, 0603, Yageo RC0603FR-07100RL | Per-channel series damping/protection between Y1–Y8 and the SIG pins: limits current into a miswired or shorted servo lead, damps ringing on long servo cables, and decouples cable capacitance from the buffer output | Omitted: a SIG-to-GND or SIG-to-V+ fault dumps the full buffer output current into the fault — the '541 absolute maximum is ±35 mA per output and ±70 mA total through VCC/GND, so one hard fault can exceed the package limit. Wrong high value (e.g. 100 kΩ by reel mix-up) forms a divider with cable/servo input capacitance and slows edges; servo input current is small (µA–tens of µA) so 100 Ω itself drops microvolts to millivolts — negligible |
| R17 | 10 kΩ, 0603, Yageo RC0603FR-0710KL | Defines OE_N high (outputs hi-Z) when JP1 is cut. Pulls to **V5BUF, not VSERVO**, so the enable input never exceeds the '541's VCC+0.5 V input abs-max | Omitted with JP1 cut: OE_N floats and output enable is undefined — exactly the floating-input state TI forbids. Shorted: OE_N stuck at V5BUF, outputs permanently hi-Z even with JP1 bridged (JP1 would then short V5BUF to GND through the jumper — check for this before suspecting U1). With JP1 bridged and R17 correct, R17 just burns 5²/10 kΩ ≈ 2.5 mW |

Note on numbering: the schematic uses R1–R8 and then R17; R9–R16 do not exist
in this revision. This is an observed generator artifact, not eight missing
parts — the assembly review must not go hunting for R9–R16.

### 5.4 Decoupling and bulk capacitance

| Refs. | Value / part | Function | If omitted or wrong |
| --- | --- | --- | --- |
| C1 | 100 nF 16 V X7R, 0603, Murata GRM188R71C104KA01D | U1 VCC decoupling on V5BUF, matching TI's explicit 0.1 µF recommendation placed close to the supply pin | Buffer supply bounce during simultaneous output switching; the 16 V rating is ample on a 5 V rail; the risk of omission is logic glitching, not damage |
| C2, C3, C4 | 10 µF 25 V X5R, 0805, Murata GRM21BR61E106KA73L (×3, ~30 µF nominal) | VSERVO bulk reservoir against servo step/stall transients; the 25 V rating is chosen so DC-bias derating at 5–6 V leaves most of the capacitance intact | Omitted or cracked: every servo transient rides on the supply lead inductance; eight servos stepping together can dip VSERVO enough to brown out U1 and the servos themselves and corrupt every signal on the board. Wrong low-voltage substitute (e.g. 6.3 V X5R) can lose half or more of its capacitance to DC bias at 6 V. The actual effective capacitance at 5–6 V bias must be checked against Murata's characteristic data ([product page](https://www.murata.com/en-us/products/productdetail?partno=GRM21BR61E106KA73%23) — the page is script-rendered and could not be machine-fetched for this review; verify manually) |
| U2 | [Diodes AP2204K-5.0](https://www.diodes.com/assets/Datasheets/AP2204.pdf), 150 mA LDO, SOT-23-5, EN tied to VIN | Generates **V5BUF**, the 5 V logic rail for U1. Exists so the '541 never sits on a 6 V servo pack (Section 3.3). Input range to 24 V means the servo rail can never over-volt it | The buffer would have to run directly from VSERVO — the original design-review finding: out of recommended spec at 6 V, and R17 would pull the enables above the input abs-max | Reversed/rotated part: no V5BUF, whole board dark but servos still get power (so servos hold position while signals are dead — a confusing symptom; measure V5BUF first). EN left floating: LDO may never start. Substituting a 6.0 V-max LDO reintroduces the exact marginal-spec problem this part was chosen to avoid |
| C5 | 1 µF 25 V X7R, 0603, Murata GRM188R71E105KA12D | AP2204K **input** capacitor, datasheet minimum 1 µF | Regulator input impedance is the supply lead inductance; servo transients on VSERVO couple straight into the LDO input | 25 V rating chosen so DC-bias derating at 6 V leaves the 1 µF minimum genuinely intact — a 6.3 V part here could fall below the datasheet minimum under bias |
| C6 | 1 µF 25 V X7R, 0603, Murata GRM188R71E105KA12D | AP2204K **output** capacitor, datasheet minimum 1 µF — a stability requirement, not just decoupling | **The LDO can oscillate or fail to regulate.** This is not an optional bypass; omitting it is a functional fault. Symptom would be a noisy or wrong V5BUF | Must sit close to U2's VOUT pin (it does, in the layout). Same DC-bias reasoning as C5 |

Honest sizing note: ~30 µF of ceramic is decoupling, not an energy reservoir
for 8-servo stall events. It handles the microsecond-to-millisecond edge; the
millisecond-to-hundreds-of-millisecond stall transient is carried by the bench
supply and its leads. A bulk electrolytic (hundreds of µF) at J3 or on the
supply end of the leads is a reasonable bench addition and a layout-review
question for the next revision.

### 5.5 Schematic-only items

| Refs. | What they are |
| --- | --- |
| #FLG01, #FLG02, #FLG03 | ERC power flags on 3V3, GND, VSERVO. Schematic artifacts only; nothing to assemble or probe |

That is the complete reference-designator set: U1, J1, J3, J4–J11, JP1,
R1–R8, R17, C1–C6, U2, and the three power flags.

## 6. The 8-servo current budget — do this arithmetic before choosing a supply

All per-servo numbers below are **typical hobby estimates**, not guaranteed
datasheet values; measure the actual servos before trusting any margin.

| Condition | Per SG90-class servo (est.) | ×8 | Per MG996R-class servo (est., 6 V) | ×8 |
| --- | ---: | ---: | ---: | ---: |
| Idle / holding, unloaded | 5–10 mA | 0.04–0.08 A | 10–50 mA | 0.08–0.4 A |
| Moving, light load | 100–250 mA | 0.8–2 A | 300–900 mA | 2.4–7.2 A |
| Stall (worst case) | 0.7–1 A | **5.6–8 A** | 2–3 A | **16–24 A** |

Compare against the design's own current path:

- **J3 screw terminal:** Phoenix MKDS 1,5-class terminals are typically rated
  in the 13.5–17.5 A range per pole — the exact MPN is still TBD in the
  design, so this must be confirmed from the Phoenix datasheet. Eight SG90s
  at stall (≤ 8 A) fit; eight MG996R-class at stall (16–24 A) **exceed the
  typical rating of this terminal class.**
- **Servo header V+ pins:** generic 2.54 mm square-pin contacts are typically
  rated ~3 A each. Each header carries only its own servo, so an SG90 is
  comfortable and an MG996R-class stall (2–3 A) sits at the contact's rating
  with no margin.
- **PCB traces:** layout has not started; there are no trace ratings to
  compare. The layout must route VSERVO from J3 to the eight headers as a
  pour or very wide trace sized for the full bank current, and this guide's
  numbers should be an input to that layout review.
- **The bench supply** is the only current limiter on the rail in this
  revision (polyfuse/per-channel limiting is an open decision). Size and
  limit it deliberately.

Practical conclusion: the module as designed is an 8× micro-servo bank, or a
partially-populated standard-servo bank. Running eight MG996R-class servos to
stall simultaneously is outside the credible connector budget and must not be
attempted; if the application needs it, that is a redesign (XT30-class input,
per-channel or bank protection), not a bench configuration.

## 7. Datasheet summary and design interpretation

| Device | Key manufacturer facts used here | Board-specific interpretation |
| --- | --- | --- |
| SN74HCT541 ([product page](https://www.ti.com/product/SN74HCT541), [datasheet SCLS306E rev. May 2022](https://www.ti.com/lit/ds/symlink/sn74hct541.pdf)) | Recommended VCC 4.5–5.5 V, absolute max 7 V; VIH 2.0 V / VIL 0.8 V independent of VCC in range; VOH ≥ 3.84 V at 4.5 V/−6 mA (SN74, full temp); VOL ≤ 0.33 V at 6 mA; continuous output current ±35 mA abs max, ±70 mA total through VCC or GND; input clamp current ±20 mA for VI < 0 or VI > VCC; ICC ≤ 80 µA static, plus ΔICC up to 2.9 mA per input held at a TTL level rather than a rail; tpd ≤ 29 ns at 4.5 V/50 pF; tdis ≤ 38 ns; either ~OE high forces all outputs Z; unused inputs must never float | 3.3 V host highs clear VIH by 1.3 V — the level shift works as intended. A 3.3 V high is not "at VCC," so up to eight ΔICC contributions (worst ~23 mA total) apply during PWM highs: negligible against servo current but visible in a quiet-board ICC measurement, so do not misdiagnose it as a fault. The 6 V-over-recommended-VCC issue is resolved by the U2 LDO (section 3.3): VCC is now V5BUF ≈ 5.0 V at any legal VSERVO. Driving inputs with the board unpowered invokes the ±20 mA clamp limit — idle PWM low until V5BUF is up. Servo signal loading is far below the ±6 mA parametric point, so outputs will sit near the rails |
| Yageo RC0603 series ([series page](https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc)) | General-purpose thick-film 0603, 1%, 0.1 W class | 100 Ω at fault current (~50 mA into a shorted SIG) dissipates ~0.25 W — above the 0603 rating, so a sustained SIG short can open the resistor: a sacrificial but acceptable failure mode; note it in troubleshooting. Exact power/pulse ratings must be checked against the Yageo datasheet for the ordered MPN |
| Murata GRM21BR61E106KA73L ([product page](https://www.murata.com/en-us/products/productdetail?partno=GRM21BR61E106KA73%23)) | 10 µF 25 V X5R 0805 per the design's selection rationale | The product page is script-rendered and its DC-bias curve could not be fetched for this review; effective capacitance at 5–6 V bias must be checked against Murata's published characteristic data before trusting any ripple calculation |
| Murata GRM188R71C104KA01D | 100 nF 16 V X7R 0603 per the design | Matches TI's 0.1 µF bypass recommendation; no open question |
| AP2204K-5.0 ([datasheet](https://www.diodes.com/assets/Datasheets/AP2204.pdf)) | 150 mA LDO, input up to **24 V**, fixed 5.0 V out, ~55 µA quiescent, needs ≥1 µF on input and output (C5/C6), EN must be driven high — tied to VIN here so it is always on | The wide input range is why this part was chosen: it clears the 6 V servo rail with enormous margin instead of introducing a new 6.0 V-max limit. Buffer load is only a few mA, so dropout is tens of mV — V5BUF holds up even at VSERVO = 5.0 V |

Servo electrical behavior (pulse format, stall current, brown-out threshold)
is **not** covered by any datasheet on this board — it depends entirely on
the servos the user plugs in, and the bench record must identify them by
exact model.

## 8. Expected values before bench testing

| Quantity | Design target / estimate | What to measure |
| --- | --- | --- |
| VSERVO (bring-up) | 5.0 V, or up to 6.0 V — both are now legal (Section 3.3) | J3 pin 1 to GND |
| **V5BUF** | **≈5.0 V at either VSERVO setting** — the proof the LDO fix works | U1 pin 20 / C6 to GND |
| U1 VCC | = VSERVO | U1 pin 20 |
| OE_N, JP1 bridged | ≈ 0 V | U1 pins 1/19 |
| OE_N, JP1 cut | ≈ V5BUF ≈ 5.0 V (via R17) | U1 pins 1/19 |
| Y outputs, JP1 cut | hi-Z; SIG pins show no PWM | scope on each SIG pin |
| A-input high from host | ≈ 3.3 V (≥ 2.0 V required) | U1 pins 2–9 |
| Y-output high, JP1 bridged | near VSERVO; ≥ 3.84 V guaranteed at 4.5 V/−6 mA, expect ≈ rail at servo-signal loads | U1 pins 11–18 and SIG pins |
| Y-output low | ≤ 0.33 V at 6 mA; expect ≈ 0 V | same |
| PWM frame | 50 Hz (20 ms); pulse 1.0–2.0 ms, 1.5 ms mid-range | scope on SIG |
| Board-only ICC (no servos, PWM running) | ≤ 80 µA static + up to ~23 mA worst-case ΔICC while inputs sit at 3.3 V; expect low-mA | supply current, no servos fitted |
| One SG90-class servo, holding mid-range | tens of mA (typical estimate) | supply current |
| One SG90-class servo, step transient | brief 0.5–1 A-class spike (typical estimate) | supply current, scope on shunt if available |
| VSERVO dip during 8-channel step | must stay above servo/U1 brown-out; magnitude depends on supply, leads, and the unbuilt layout — record it, no prior target exists | scope on J3 and at a far header V+ |
| PMOD 3V3 draw by this module | ≈ 0 (nothing on the board uses 3V3) | host rail current delta |

## 9. Manual schematic and assembly review checklist

- Confirm U1 orientation (pin 1 at ~OE1) and that the ordered part is
  SN74HCT541DW — an HC541 (non-T) substitute has CMOS thresholds
  (VIH ≈ 3.5 V at 5 V) and **breaks the 3.3 V level shift entirely**; this is
  the single most damaging plausible substitution.
- Verify J1 pin-1 orientation against the host PMOD socket before first
  mating; a flipped plug rearranges PWM/GND/3V3.
- Verify J3 polarity marking on silk (layout to-do) and on the harness. There
  is no reverse protection.
- Confirm each J4–J11 is SIG/VSERVO/GND in pin 1/2/3 order, and that silk
  marks SIG (layout to-do).
- Measure R1–R8 = 100 Ω and R17 = 10 kΩ before power; a reel swap between the
  two values disables outputs (100 Ω pull-up is irrelevant, but 10 kΩ series
  resistors still work into a servo's high-Z input — the truly silent failure
  is 100 Ω where 10 kΩ belongs at R17, which is harmless with JP1 bridged and
  only matters when cut, so check it now, not later).
- Confirm JP1 state matches the intended bring-up plan (this guide: start cut).
- Confirm C2–C4 are the 25 V parts, not a lower-voltage lookalike.
- Confirm R9–R16 absence is expected (numbering gap, section 5.3).
- At layout review: VSERVO pour sizing per section 6, test points per
  section 4, silkscreen polarity/SIG marks, and the polyfuse decision.

## 10. Ordered bench-test procedure

Stop at the first abnormal result. Record every step with board serial,
supply and servo identities, equipment IDs, ambient, and operator. Two bench
contexts are covered; run A–C identically in both, then continue in whichever
context the module will actually live.

**Context (a) — PMOD host FPGA:** host board (e.g. AruviX ECP5) generates the
eight PWM channels. Grounds: host GND reaches the module through J1 pins 5/11;
the servo supply return lands on J3 pin 2; they join on the module. Keep the
servo supply leads short and do not let the servo return find a second path
through the host's USB/programmer ground — if the servo supply and the host
supply share a bench earth, verify with a clamp meter or shunt that servo
return current flows in the J3 lead, not through the PMOD.

**Context (b) — standalone:** a bench 3.3 V-logic PWM source (function
generator or logic board) drives J1's PWM pins, with its ground tied to a J1
GND pin; a **separate** current-limited 5–6 V supply feeds J3. Tie the two
supplies' grounds together at the module (they meet there anyway through the
board); never drive A inputs from a source whose ground is not connected.
Any A input not driven in this context must be strapped to GND — TI forbids
floating inputs, and a floating channel can twitch its servo.

### A. Unpowered inspection and resistance tests

1. No supplies, no host, no servos connected. Complete the section 9
   checklist under magnification.
2. Measure VSERVO-to-GND resistance at J3, both meter polarities. Expect
   high/charging (capacitors); investigate any hard short before power.
3. Measure OE_N: JP1 bridged → ≈ 0 Ω to GND; JP1 cut → ≈ 10 kΩ to VSERVO and
   open to GND.
4. Buzz each SIG pin to its U1 Y pin: ≈ 100 Ω. Buzz adjacent SIG pins to each
   other: open (catches Y-pin solder bridges).
5. Buzz each header pin 2 to J3 VSERVO and pin 3 to GND.
6. Buzz each J1 PWM pin to its U1 A pin (direct connection, ≈ 0 Ω).

### B. First power, no servos, outputs disabled

1. JP1 cut (or confirmed open). No servos fitted. Bench supply set to
   **5.0 V, current limit 100 mA**, connected to J3 with correct polarity.
2. Context (a): host attached first, all eight PWM outputs configured and
   idling low. Context (b): PWM source attached, outputs low, grounds tied.
3. Apply VSERVO. Supply current should be far below the limit (µA–low mA).
   A supply hitting 100 mA with no servos is abnormal — stop.
4. Verify U1 VCC = 5.0 V, OE_N ≈ 5.0 V, and every Y/SIG pin hi-Z/quiet.
5. Start the PWM trains (1.5 ms at 50 Hz on all channels). Verify clean
   3.3 V waveforms at the A pins and **no** PWM at any SIG pin (outputs
   disabled). This proves the OE safety state.
6. Power down VSERVO (before touching anything else).

### C. Outputs enabled, still no servos

1. Bridge JP1. Repeat B.2–B.3.
2. With PWM running, verify each of the eight SIG pins shows the 50 Hz,
   1.5 ms pulse swinging ≈ 0 V to ≈ 5 V. Check channel mapping: toggle one
   channel at a time from the host and confirm PWMn appears at J(3+n) and
   nowhere else.
3. Verify OE_N ≈ 0 V. Power down.

### D. ONE SERVO FIRST

1. VSERVO off. Fit **one** known servo (identify the exact model; prefer an
   SG90-class micro for first power) on J4, horn removed or mechanism clear.
   Hands clear from here on.
2. Supply still 5.0 V; raise the current limit to ~1.2 A (above one micro
   servo's stall, below anything destructive).
3. Host commands channel 1 to a **constant 1.5 ms mid-range** before power.
4. Apply VSERVO. Expect one settling movement to mid-range, then a holding
   current in the tens of mA. Sustained near-limit current means a stalled or
   faulty servo — power down and investigate.
5. Command slow sweeps (1.0 → 2.0 ms). Watch supply current and VSERVO on the
   scope; note the step-transient peaks.
6. Deliberately gently load the horn by hand-adjacent means only if the
   mechanism design makes that safe; otherwise measure stall current with a
   proper fixture. Record the measured stall — this number recalibrates the
   section 6 budget for the actual fleet.
7. Power down. Move the servo across J5…J11, repeating steps 3–5 briefly on
   each header, to prove all eight channels drive a real load.

### E. Bank population and transient behavior

1. VSERVO off between every connector change (never hot-plug). Populate two,
   then four, then eight servos, raising the current limit at each step to
   cover measured moving current with margin but **staying below the J3
   terminal's confirmed rating and below 8× measured stall.**
2. At each population level: all channels to mid-range, then a simultaneous
   step command to all channels. Capture VSERVO at J3 and at the farthest
   header during the step; record the dip. A dip that resets servos or
   glitches U1 (SIG corruption) is the brown-out failure the bulk caps and
   supply leads must be fixed to prevent — stop and improve the supply path
   before proceeding.
3. Thermal: run a continuous motion pattern for 30–60 minutes at full
   population; check J3 screws, header pins, and the VSERVO copper (once a
   real layout exists) by touch-safe IR or thermocouple. Warm is expected;
   too-hot-to-touch contacts are a stop.
4. OE under load: JP1 is a solder jumper, not a switch — never rework it on
   a powered board. If a runtime-disable test is wanted, perform it by
   pulling OE_N high through a clip lead to VSERVO **with hands clear**, and
   verify all servos release. Note for the
   next revision: a proper OE header/MOSFET would make this test (and the
   safety state) switchable.

### F. 6 V operation (now a supported mode — verify the LDO holds)

Only after A–E pass at 5.0 V: raise VSERVO to 6.0 V with servos fitted.

1. **Confirm V5BUF stays ≈5.0 V** at U1 pin 20 / C6. This is the whole point of
   U2 — the buffer rail must not follow the servo rail. Log both numbers.
2. Re-run the channel checks (C) and a step test (D) at 6.0 V; servo torque and
   step current will be higher, V5BUF should be unchanged.
3. Watch U2's package temperature. It only carries the buffer's few mA, so it
   should stay near ambient; a warm SOT-23-5 means something is loading V5BUF.
4. Drop VSERVO to 4.8 V (a discharged 4-cell NiMH case) and confirm V5BUF is
   still ≥4.5 V — the '541's recommended minimum. This is the dropout edge.

## 11. Troubleshooting map

| Symptom | First measurements | Likely areas |
| --- | --- | --- |
| No output on any channel | **V5BUF at U1 pin 20 first**, then OE_N, JP1 state | U2 dead/backwards or C6 missing (V5BUF absent = whole buffer dark), JP1 cut/never bridged, R17/JP1 swap, U1 orientation |
| V5BUF absent or low with VSERVO present | U2 VIN, EN, VOUT; C6 fitted | U2 orientation, EN not tied to VIN, missing/shorted C6 (the LDO needs >=1 uF out to be stable), VSERVO below dropout |
| No output on one channel | A pin vs Y pin vs SIG pin for that channel | That R1–R8 open (possibly sacrificed by a prior SIG short), Y-pin solder, header solder |
| Two servos move together | adjacent Y/SIG continuity | solder bridge at U1 outputs or headers |
| Output present but servo ignores it | SIG amplitude and pulse width on scope | HC541 substituted for HCT? (then A-side would still read fine — check VOH vs input high levels), wrong pulse timing from host, servo GND open |
| Servo twitches with no command | A-pin waveforms, host connection | floating A inputs (PMOD detached with VSERVO on, or undriven channels in standalone context) — violates the sequencing rule |
| Servos jump violently at power-up | order of operations | VSERVO applied before host PWM defined; or first commanded position far from horn position (mechanical, expected — hands clear) |
| Supply hits current limit at idle | remove servos one at a time; J3 polarity history | stalled/faulty servo, reversed VSERVO event (suspect U1 and all servos), VSERVO short |
| VSERVO dips / servos reset on steps | scope VSERVO at J3 and far header during a bank step | supply current limit too low, long thin supply leads, insufficient bulk capacitance, (post-layout) thin VSERVO copper |
| U1 hot | ICC with servos removed, Y-pin fault currents | SIG short driving outputs past ±35 mA, VCC above intended, damaged device |
| Board back-powers VSERVO with supply off | voltage on VSERVO net with only host attached, PWM high | input-clamp path from A inputs (section 3) — hold PWM low when VSERVO is off |

## 12. Bench record template

| Field | Record |
| --- | --- |
| Board revision / serial | |
| JP1 state at start / changes | |
| Bench context (PMOD host / standalone) and host or PWM-source identity | |
| VSERVO supply model, voltage setting, current-limit setting per phase | |
| Servo models fitted, per channel | |
| DMM/scope/thermal equipment and calibration | |
| Unpowered resistance results (A.2–A.6) | |
| Disabled-output verification (B.5) | |
| Per-channel mapping check (C.2) | |
| One-servo results: holding current, step peak, measured stall | |
| Population steps, per-step current and VSERVO-dip captures | |
| Thermal soak result (J3 / headers / U1) | |
| 6 V operation: VSERVO setting vs measured V5BUF | |
| Dropout check: VSERVO 4.8 V -> V5BUF (must be >=4.5 V) | |
| Deviations, photos, raw-file paths | |
| Reviewer / date / disposition | |

## 13. Review conclusion

The architecture is sound and appropriately minimal for its teaching purpose:
one HCT-threshold buffer performs the 3.3 V-to-5 V level shift, the servo rail
is kept off the PMOD, the buffer has its own regulated rail so the servo pack
voltage never reaches the logic, the enable network has a defined safe (hi-Z)
state, and the bulk capacitors acknowledge servo transient behavior. The
schematic is ERC-clean, the layout is DRC-clean, and every reference
designator has a coherent role.

The principal open risks, in order: (1) nothing exists yet beyond a schematic
— no layout, no board, no bench evidence, so every number here is a target;
(2) the former 6 V-over-recommended-VCC finding is **resolved**: U2 gives the
buffer its own regulated 5 V rail (V5BUF), so 5–6 V servo packs are all legal
and the enable pull-up no longer sits above the '541's input abs-max — this
now needs bench confirmation (Phase F) rather than a design decision;
(3) the current path is unprotected — no fuse, no reverse protection, a
deferred polyfuse decision — and the 8× stall budget shows standard-size
servos can exceed the credible connector ratings, so the module's supported
servo class must be stated in the release documentation; (4) the
input-clamp/back-power path when logic drives an unpowered board makes the
"PWM idle-low until VSERVO present" rule load-bearing and it should be
promoted into the host HDL deliverable; (5) JP1 as a solder jumper makes the
safe hi-Z state non-switchable at runtime — adequate for bring-up, worth
revisiting for the classroom use case. None of these blocks fabrication; all
of them must be closed or consciously accepted before the board is called
released.
