# AruviX ECP5 rev-A working-layout report

Status: **canonical generated working PCB; incomplete routing and not
approved for fabrication**.

- Footprints: 296
- Nets: 445
- Through vias: 448
- Routed copper segments: 698
- Assigned low-speed/configuration dogbones: 56
- Required power/ground dogbones: 229
- Controlled-pair dogbones: 10 across 5 pairs
- Controlled-pair local exit segments: 32 on L3
- Maximum uncompensated local pair mismatch: 0.833 mm
- Lane-ordered HDMI support components: 16
- Routed HDMI connector-side segments: 32 on L1
- HDMI FPGA-side transition vias: 8
- Routed HDMI FPGA-side segments: 54 on L3/L6
- HDMI L3/L6 layer-change vias: 8
- Maximum routed HDMI pair mismatch: 0.003 mm
- Routed SFP TX segments: 14 on L3/L1
- SFP TX transition vias: 2
- Routed SFP TX pair mismatch: 0.001 mm
- Controlled-pair via separation: 0.80 mm
- Shared via sites: 0
- Bottom-pad conflicts: 0
- Provisional plane regions: 6
- L2/L5 ground-plane coverage: 234 GND entries per layer
- L4 local plane coverage: 104 power entries
- L4 entries requiring routed feeds: 11
- FPGA decouplers meeting 2.0 mm via target: 57/69
- FPGA decouplers within 3.0 mm review limit: 0
- FPGA decouplers requiring replacement: 12
- +2V5/VCCAUX L4 routed-feed segments: 80
- Placed regulator local-loop components: 24
- Regulator local route groups: 43
- Regulator local copper segments: 64
- Regulator local vias: 21

## Current controlled-pair decision

HDMI D0/D1/D2/clock and SFP TX use adjacent paired through vias because
a symmetric straight F.Cu escape was not available for both members of
each pair. Validated HDMI routing reaches the support bank, and SFP TX
reaches J1 through a single paired transition near the connector.

## Plane feasibility decision

L2 and L5 remain uninterrupted GND reference planes. L4 extends the
+3V3 region north/east and the higher-priority +1V2 region south to
cover all 48 matching P0 cluster rail vias. Separate DCU0 VCCA and
VCCAUX islands remain local to the BGA. Board-level regulator feeds
and final plane neck widths remain outstanding.

The nine interleaved +2V5 entries use the generated L4 tree rather
than a misleading central plane island. The individual DCU0 TX/RX
1.2 V entries still need routed feeds from their filtered supplies.

## Controlled-pair corridor audit

HDMI D0, D2, and clock prefer westbound BGA exits. Each has zero
external via blockers; the one reported interaction is the other via
in the same horizontal pair and requires a short synchronized fanout.
HDMI D1 uses the north corridor after relocating the RESET_N dogbone
from its original 142.0,105.4 mm site.

SFP TX prefers a southbound exit. AE7 GND has only the two SFP via
sites and the two south-corridor sites as legal dogbones. Reserving
the P-side corridor therefore moves its required GND via to
145.2,123.8 mm. Both conductors use a coordinated left dogleg through
the 0.6 mm window between adjacent GND vias under the current
one-via-per-ground and through-via assumptions.

The local fans intentionally stop before length compensation. HDMI
D0/D2/clock each carry 0.833 mm local skew and SFP TX carries
0.248 mm; downstream pair routing must compensate these values.

## HDMI support-bank placement

C125/C124 through C119/C118 and D8/D7 through D2/D1 form eight
monotonic lanes ordered clock, D0, D1, and D2, using 1.55 mm
intra-pair and 2.00 mm inter-pair pitch. The ESD
devices occupy two staggered side-shunt rows nearest J4, with each
signal pad aligned to its lane and each GND pad offset laterally. The
AC-coupling row is nearest U1. F2 moved to the bottom side behind J4
so it no longer blocks the signal lanes or their transition vias.

J4 now fans into the eight connector-side lanes on F.Cu, passes
through each ESD signal pad without a test-point stub, and terminates
at capacitor pad 2. Each FPGA-side capacitor pad connects to a
dedicated 0.50/0.20 mm through via at y=100.0 mm. The transition
row has no conflicts with pads, existing vias, or routed copper.
Clock remains on L3. D0 and D1 change to L6; D2 uses a short L6
crossover west of the BGA and returns to L3 above the bottom-side
component field. Eight validated 0.50/0.20 mm layer-change vias keep
L2 and L5 as solid ground references. Conductor tuning leaves at most
0.003 mm routed mismatch.

## FPGA decoupling feasibility

P0 promotes all 57 per-ball bypass parts to Lattice's preferred 0201
package and materializes the standard-through-via plane-coupled profile
on B.Cu. Each capacitor has separate 0.55 mm rail and GND stubs into
0.45/0.20 mm ordinary through vias. The regulator input/output and
feed-forward capacitors now use the promoted local-loop placement.

This closes local pad-to-via geometry only. Assigned ball-dogbone to
rail-via spreading distances remain about 9-29 mm, so the profile is a
learning-board assumption rather than production PDN evidence. L4 covers
all 48 +1V2/+3V3 cluster rail vias. The nine +2V5 cluster vias connect
to all nine interleaved VCCAUX BGA vias through an 80-segment, 0.10 mm
L4 tree that leaves both GND planes untouched. Assembler acceptance of
0201 placement and 0.10/0.10 mm fabrication are required before release.

## Regulator local loops

All three TPS62A03A channels use the clearance-audited trial geometry.
SW faces the inductor, high-current copper widens to 0.80 mm after
0.20 mm SOT-563 pin necks, and the feedback networks remain opposite
the switching nodes. Fifteen new ground-return vias enter both solid
ground planes. Board-level +5V_PROTECTED distribution, output-plane
necks, and SEQ_EN/PG routing remain open.

## Next routing gates

- Fill and visually inspect the provisional zones in KiCad after each
  routing or placement change.
- Refill and visually audit +1V2/+2V5/+3V3 interaction on L4, then
  confirm the +2V5 tree remains connected and does not isolate zones.
- Run a spreading-inductance/PDN estimate and obtain assembler approval
  for 0201 placement before fabrication release.
- Route regulator input/output distribution and PG/SEQ_EN before
  board-level signal routing.

Per-ball paired-via geometry is recorded in `controlled-pair-egress.csv`.
Plane coverage is recorded in `plane-region-coverage.csv`.
Straight-ray pair evidence is recorded in
`controlled-pair-corridor-audit.csv`.
Per-segment local escape geometry is recorded in
`controlled-pair-local-routes.csv`.
Local conductor lengths and required compensation are recorded in
`controlled-pair-local-lengths.csv`.
The HDMI lane order is recorded in `hdmi-lane-bank.csv`.
Connector-side HDMI copper is recorded in `hdmi-connector-routes.csv`.
FPGA-side HDMI transition geometry is recorded in
`hdmi-transition-vias.csv`.
FPGA-side HDMI routing and tuning are recorded in
`hdmi-fpga-side-routes.csv` and `hdmi-fpga-side-lengths.csv`.
Combined routed HDMI skew is recorded in
`hdmi-route-length-budget.csv`.
SFP TX routing and combined skew are recorded in
`sfp-tx-route.csv` and `sfp-tx-lengths.csv`.
The FPGA decoupling local-via audit is recorded in
`fpga-decoupling-via-audit.csv`.
Regulator placement and local-loop evidence is recorded in
`../placement/regulator-layout-trial.csv` and
`../routing/regulator-layout-trial.csv`.
