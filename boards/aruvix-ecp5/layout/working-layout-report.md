# AruviX ECP5 rev-A working-layout report

Status: **canonical generated working PCB; incomplete routing and not
approved for fabrication**.

- Footprints: 296
- Nets: 445
- Through vias: 295
- Routed local segments: 332
- Assigned low-speed/configuration dogbones: 56
- Required power/ground dogbones: 229
- Controlled-pair dogbones: 10 across 5 pairs
- Controlled-pair local exit segments: 32 on L3
- Maximum uncompensated local pair mismatch: 0.833 mm
- Controlled-pair via separation: 0.80 mm
- Shared via sites: 0
- Bottom-pad conflicts: 0
- Provisional plane regions: 6
- L2/L5 ground-plane coverage: 162 GND entries per layer
- L4 local plane coverage: 56 power entries
- L4 entries requiring routed feeds: 11

## Current controlled-pair decision

HDMI D0/D1/D2/clock and SFP TX use adjacent paired through vias because
a symmetric straight F.Cu escape was not available for both members of
each pair. Validated L3 routes now leave the BGA field; routing from
those endpoints to the HDMI support bank and SFP connector remains
outstanding.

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

## Next routing gates

- Re-place the HDMI coupling/ESD bank into lane order, then route from
  the L3 exit endpoints to the support bank and connector.
- Extend SFP TX from its L3 endpoint to J1 and compensate the recorded
  0.248 mm local skew without adding a test-point stub.
- Fill and visually inspect the provisional zones in KiCad after each
  routing or placement change.
- Connect bottom-side decoupling capacitors to the assigned plane-entry vias.
- Route regulator switch loops before board-level signal routing.

Per-ball paired-via geometry is recorded in `controlled-pair-egress.csv`.
Plane coverage is recorded in `plane-region-coverage.csv`.
Straight-ray pair evidence is recorded in
`controlled-pair-corridor-audit.csv`.
Per-segment local escape geometry is recorded in
`controlled-pair-local-routes.csv`.
Local conductor lengths and required compensation are recorded in
`controlled-pair-local-lengths.csv`.
