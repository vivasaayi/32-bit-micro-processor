# AruviX ECP5 rev-A working-layout report

Status: **canonical generated working PCB; incomplete routing and not
approved for fabrication**.

- Footprints: 296
- Nets: 445
- Through vias: 313
- Routed copper segments: 440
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
- L2/L5 ground-plane coverage: 162 GND entries per layer
- L4 local plane coverage: 56 power entries
- L4 entries requiring routed feeds: 11
- FPGA decouplers meeting 2.0 mm via target: 0/69
- FPGA decouplers within 3.0 mm review limit: 0
- FPGA decouplers requiring replacement: 69

## Current controlled-pair decision

HDMI D0/D1/D2/clock and SFP TX use adjacent paired through vias because
a symmetric straight F.Cu escape was not available for both members of
each pair. Validated HDMI routing reaches the support bank, and SFP TX
reaches J1 through a single paired transition near the connector.

## Plane feasibility decision

L2 and L5 remain uninterrupted GND reference planes. L4 uses a
higher-priority +1V2 core island nested inside the +3V3 region, plus
separate DCU0 VCCA and VCCAUX islands. These are local BGA regions;
their regulator feeds and final neck widths remain outstanding.

The nine +2V5 entries and the individual DCU0 TX/RX 1.2 V entries
need routed feeds because their vias are interleaved with +3V3. They
are deliberately excluded from L4 zones instead of creating isolated
or misleading copper islands.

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

The provisional block placer arranged C13-C81 geometrically rather
than by their associated U1 rail balls. None of the 69 capacitors has
both pads within the 2.0 mm routing target of matching plane-entry
vias, and none is within the 3.0 mm review limit. Long perimeter
traces would add loop inductance and are intentionally not generated.

The next placement revision must associate every 100 nF capacitor
with its schematic U1 ball, consolidate selected GND dogbones to make
bottom-side placement windows, and preserve the no-via-in-pad process
unless filled/capped via-in-pad is explicitly approved and priced.

The separate 0402/no-via-in-pad placement trial found individual
candidates for all 57 bypass capacitors after relaxing the direct
connection limit to 2.5 mm, but no global placement after 500,023
forward-checked search nodes; the deepest partial placement contained
24 capacitors. The canonical board therefore remains unchanged.

The follow-on option study uses Lattice's preferred 0201 package with
ordinary vias and compares it with 0402 filled/capped via-in-pad. Both
options improve individual feasibility, but the bounded direct-per-ball
global search still exhausts its node budget. This identifies the unique
direct trace from every capacitor to one assigned ball dogbone as the
limiting assumption. The next trial must preserve the 57-capacitor count
while evaluating short local plane-coupled clusters and their spreading
inductance.

The separate plane-coupled cluster trial places all 57 preferred 0201
capacitors without filled/capped vias and preserves the 12 provisional bulk
capacitors as collision obstacles. Its local pad-to-via stubs are 0.55 mm,
but assigned ball-dogbone to rail-via spreading distances range from about
9 mm to 29 mm. This is a geometric fallback, not an electrically approved
bypass layout. A localized 0201 filled/capped or stacked-microvia comparison
is required before deciding whether to extend the L4 regions to the
perimeter clusters.

The localized advanced-via study compares a filled/capped assigned rail
through-via plus blind GND microvia against a fully stacked B.Cu-L5-L4
power microvia. Direct geometry is individually available for 55/57
capacitors, while stacked geometry is individually available for all 57.
The combined global search nevertheless reaches only 27/57 before its
250,000-node bound, with the current +1V2/+3V3 L4 partition limiting clean
slot capacity. No HDI topology is promoted to the canonical board.

## Next routing gates

- Fill and visually inspect the provisional zones in KiCad after each
  routing or placement change.
- Redesign the local L4 +1V2/+3V3 region partition, then repeat the
  localized 0201 advanced-via packing search.
- Do not promote the perimeter cluster or an advanced-via process before
  PDN, assembly, and fabricator review.
- Route regulator switch loops before board-level signal routing.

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
The blocking FPGA decoupling distance audit is recorded in
`fpga-decoupling-via-audit.csv`.
