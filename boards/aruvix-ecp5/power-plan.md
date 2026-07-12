# LFE5UM5G-85F-8BG554I power baseline

Status: rev-A foundation. DCU0 channel 0 is enabled for one SFP+ cage; DCU0
channel 1 and all of DCU1 are unused.

## Frozen rails

| FPGA supply | Voltage | CABGA554 balls | Rev-A treatment |
| --- | ---: | ---: | --- |
| VCC | 1.2 V | 24 | Core rail; three 10 uF bulk capacitors plus one 100 nF capacitor per pin |
| VCCAUX | 2.5 V | 9 | Filtered auxiliary rail; 10 uF bulk plus one 100 nF capacitor per pin |
| VCCIO0-4, VCCIO6-8 | 3.3 V | 24 | One common 3.3 V rail; 10 uF per bank plus one 100 nF capacitor per pin |
| GND | 0 V | 162 | Connect every ball directly to the ground plane with short via paths |

The P0 schematic instantiates 57 Murata `GRM033Z71A104KE14D` 0201 100 nF,
10 V, X7R capacitors, one for every VCC, VCCAUX, and VCCIO ball. It also instantiates
12 Murata `GRM21BR71A106KE51L` 10 uF, 10 V, X7R capacitors: three for VCC,
one for VCCAUX, and one for each of the eight populated VCCIO banks. Each
capacitor includes its FPGA ball or supply-group association in the BOM.

Lattice hardware checklist `FPGA-TN-02038-2.1` lists 0201 as the preferred
package for 100 nF bypass capacitors and 0402 as the next-best package. P0
therefore freezes the per-ball bypass parts as 0201 while retaining 0402 for
less-constrained support circuits. The standard-through-via, plane-coupled
placement is a learning-board assumption; spreading inductance and assembler
capability remain explicit review gates. The count remains one 100 nF
capacitor per supply ball.

This is an ECP5-5G part. Its VCC rail is **1.2 V**, unlike the 1.1 V ECP5
rail on the ULX3S reference. VCCIO8 is monitored during power-up and must be
valid before configuration proceeds. The SPI flash voltage must match VCCIO8,
so rev A uses a 3.3 V flash.

All rails must rise monotonically. Bring VCCIO rails up before or together
with VCC and VCCAUX. Regulator accuracy, tolerance, distribution drop, and
noise must fit inside the device's +/-5% supply window; target regulators at
3% or better to retain layout/noise margin.

## Regulator baseline

Rev A uses three TI `TPS62A03ADRLR` forced-PWM synchronous buck converters
from the protected 5 V input. Each channel is rated for 3 A and uses a 1 uH
shielded `XGL4020-102MEC` inductor, one Murata `GRM21BR71A475KA73L` 4.7 uF
input capacitor, and two Murata `GRM21BZ71A226KE15L` 22 uF output capacitors.
These exact capacitor parts follow the TI reference BOM and prevent an
unspecified 0805 substitution with inadequate effective capacitance under DC
bias. Feedback dividers are:

| Rail | Upper resistor | Lower resistor | Nominal set point |
| --- | ---: | ---: | ---: |
| +1V2 | 100 kOhm | 100 kOhm | 1.200 V |
| +2V5 | 316 kOhm | 100 kOhm | 2.496 V |
| +3V3 | 453 kOhm | 100 kOhm | 3.318 V |

The 3.3 V converter enables directly from `+5V_PROTECTED`. Its open-drain
power-good output, pulled up by 100 kOhm, drives `SEQ_EN` for the 1.2 V and
2.5 V converters. This forces the common VCCIO rail to become valid before
the core and auxiliary rails start. The 3.3 V power-good sequencing node and
all three rail outputs remain accessible for bring-up measurement; the 1.2 V
and 2.5 V power-good pins are intentionally left unconnected in rev A.

This 3 A selection is a design-capacity ceiling, not a completed load budget.
The board-power policy is now USB-C PD 5 V / 3 A only, through a SafeMode
`TPS25751ADREFR` sink path ahead of `+5V_PROTECTED`; see `usb-power-plan.md`.
The final regulator, input connector, cable, and protection ratings still
require a worst-case Lattice Power Calculator result for the placed-and-routed
design. An arbitrary USB-C data host, USB-A adapter, or lower-current Type-C
source must not be treated as a supported board supply.

The digital regulator and U1 decoupling circuits are schematic-complete. A
generated three-channel placement and local-loop routing trial is available in
`routing/aruvix-ecp5-regulator-layout-trial.kicad_pcb`. It rotates each
converter so SW faces the inductor, uses short 0.20 mm SOT-563 pin necks before
widening the power copper, and keeps the feedback divider on the opposite side
of the IC. The trial passes its generated body-overlap and 0.10 mm different-net
copper audits. The same generated geometry is promoted into the canonical
working board by `tools/generate_working_layout.py`.

Canonical promotion, filled-zone review, thermal performance, and EMI behavior
remain open. KiCad DRC, regulator layout review, and worst-case thermal/load
testing are fabrication release gates.

A combined distribution trial reuses the filled local PPHV plane and six U9
handoff vias, routes a provisional 2.50 mm L4 trunk around the top/right board
perimeter, and uses obstacle-routed 1.00 mm branches to C1/C4/C7. Filled-copper
connectivity is continuous from U9 through C140/C141/C142 to all three
regulator inputs. It remains a trial pending current-density, thermal, and
fabricator review; output-plane necks remain open.
The generated DC-loss estimate predicts 40.1-42.2 mV drop at 85 C for the current
abstract per-channel loads and 109.6 mV for a conservative full-3 A far-branch
case. This is resistance evidence only and does not close trace heating.

A generated sequencing trial routes U2 power-good to U3/U4 enable, the R7
pull-up node, and TP5 with short front-copper stubs and a 0.20 mm In2.Cu spine.
Its clearance audit passes and it closes all four expected SEQ_EN ratsnest
edges plus the R7 pull-up feed edge. The route remains separate from the
canonical board pending visual review, DRC, startup simulation, and bench
testing. R7 pad 1 reaches an existing regulator-input +5V_PROTECTED via
through a separate low-current B.Cu feed in the same trial, leaving In3.Cu
available for output-rail handoff.

A generated output-handoff trial gives each post-inductor rail three dedicated
0.80/0.40 mm vias and a provisional 1.00 mm load-current route. +3V3 enters its
L4 region directly, +1V2 crosses the protected-input branch on In2.Cu before
returning to its L4 region, and +2V5 reaches the existing routed tree. All three
rails pass generated all-layer clearance and end-to-end connectivity checks.
Short 0.20 mm entries into the dense FPGA plane/tree geometry remain explicit
current-density and PDN review constraints; the trial does not prove 3 A rail
capacity.

The handoff-only DC estimate passes the provisional 2% route-drop allocation
for +3V3 (14.4 mV at 1 A, 85 C) and +2V5 (20.6 mV at 0.5 A, 85 C), but blocks
+1V2 at 102.8 mV for the 2 A abstract load against a 24 mV budget. The long
+1V2 detour must be replaced by a shorter/wider corridor or direct plane entry
before this trial can be promoted into the canonical board.

The U9 exposed-pad trial places nine 0.45/0.25 mm GND vias and six
0.45/0.25 mm `PD_INTERNAL_DRAIN` vias fully inside their respective pads.
Separate bottom copper regions preserve the required DRAIN/GND isolation.
Assembler approval of paste windows, tenting, and bottom thermal spreading is
required before this geometry can be promoted.

The filled local PPHV trial connects U9 pad 20 and C140/C141/C142 through
three bottom capacitor islands, six capacitor escape vias, a local L4 plane,
six U9 handoff vias, and a top handoff region. Connectivity passes while GND
and `PD_INTERNAL_DRAIN` remain separate. The geometry is more distributed than
TI's reference layout and still requires visual, thermal, and fabricator review.

## Frozen SERDES disposition

CABGA554 exposes two DCUs and 24 associated supply balls. Rev A uses this
treatment:

The populated DCU0 channel-0 supplies each use an independent Murata
`BLM21PG121SZ1D` ferrite bead (120 Ohm at 100 MHz, 3 A, 30 mOhm maximum DCR),
one `GRM21BR71A106KE51L` 10 uF capacitor, and one
`GRM155R71A104KA01D` 100 nF capacitor per FPGA supply ball. The VCCA0,
VCCAUXA0, VCCHTX0, and VCCHRX0 filtered nets remain separate through the
schematic and PCB layout.

- DCU0 VCCA0: filtered 1.2 V on all six balls.
- DCU0 VCCAUXA0: filtered 2.5 V on both balls.
- DCU0 channel 0 VCCHTX and VCCHRX: filtered 1.2 V.
- DCU0 channel 1 VCCHTX: populate R8 to +1V2; leave R9 DNP.
- DCU0 channel 1 VCCHRX: leave R10 and R11 DNP and the supply open.
- DCU0 channel 1 RX inputs and TX outputs: leave open.
- DCU1 VCCA1: populate R12 to +1V2; leave R13 DNP.
- DCU1 VCCAUXA1, both channels' VCCHTX/VCCHRX, REFCLK, RX inputs, and TX
  outputs: leave open; R14-R23 remain DNP.

Every unused-DCU supply group retains two mutually exclusive 0 Ohm assembly
straps, one to its nominal power rail and one to ground. The P0 schematic and
BOM populate R8 and R12; R9-R11 and R13-R23 are DNP. No assembly may populate
both straps for the same group.

This treatment follows the current Lattice Hardware Checklist
`FPGA-TN-02038-2.1`, dated 2025-11-05. For one used channel it requires VCCA
and VCCHTX on the unused channel in that DCU to be powered, with the remaining
SERDES supplies open. For a fully unused DCU it requires VCCA to be powered
and permits the remaining SERDES supplies to be open. This supersedes the
earlier conflicting-document hold. The P0 BOM and schematic must still receive
an independent review to confirm the R8/R12 population is present.

## Configuration baseline

Rev A uses master SPI (`CFG[2:0] = 010`) and retains direct JTAG access:

- TDI, TMS, and TDO: 4.7 kOhm pull-up to VCCIO8.
- TCK: 4.7 kOhm pull-down to ground.
- PROGRAMN and INITN: 4.7 kOhm pull-up to VCCIO8.
- MCLK: provision 22-80 Ohm source series resistance and the recommended
  510 Ohm-1 kOhm pull-up near the transmitting side.
- CSSPIN: 4.7-10 kOhm pull-up close to the SPI flash.
- Keep JTAG, VCCIO8, and ground accessible on a test header even though the
  board includes FT2232H.

## Primary references

- TI TPS62A03/TPS62A03A data sheet, SLUSFD4A:
  <https://www.ti.com/lit/ds/symlink/tps62a03a.pdf>
- Coilcraft XGL4020-102 1 uH shielded power inductor:
  <https://www.coilcraft.com/en-us/products/power/high-voltage-inductors/xgl/xgl4020/xgl4020-102/>
- Lattice ECP5/ECP5-5G Hardware Checklist, FPGA-TN-02038-2.1:
  <https://www.latticesemi.com/view_document?document_id=50482>
- Lattice package diagrams, FPGA-DS-02053-8.7:
  <https://www.latticesemi.com/view_document?document_id=213>
- Lattice PCB Layout Recommendations for BGA Packages, FPGA-TN-02024-5.6:
  <https://media.latticesemi.com/view_document?document_id=671>
- Lattice Electrical Recommendations for SERDES, FPGA-TN-02077-3.3:
  <https://www.latticesemi.com/view_document?document_id=20815>
