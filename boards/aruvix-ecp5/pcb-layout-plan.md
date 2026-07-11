# PCB layout plan

Status: **layout-readiness baseline; not fabrication release**.

The production PCB is a 100 x 70 mm placement shell with only U1 placed.
Rev A may proceed through iterative placement and trial routing using the
named provisional profile. Fabrication release still requires the stackup,
BGA escape rules, connector mechanicals, and power-current assumptions to be
reviewed together.

`placement/placement-manifest.csv` is generated from the root KiCad XML
netlist and is the pre-placement inventory for every schematic component. Run
`python3 tools/generate_placement_manifest.py` after schematic changes; its
footprint audit must pass before updating the PCB from the schematic.

`placement/aruvix-ecp5-placement-staging.kicad_pcb` is a generated review
board containing the full schematic footprint and net inventory. U1 stays at
the provisional datum; all other parts are tiled outside the outline. Use it
to review footprint loading, ratsnest connectivity, and placement grouping.
Do not route it or replace the production PCB until the stackup and connector
mechanicals are accepted.

`placement/aruvix-ecp5-provisional-placement.kicad_pcb` advances the staging
board by locking the major components listed in
`placement/provisional-anchors.csv` to explicit, revisable coordinates. It is
the active board for mechanical and placement iteration. All 296 footprints
are now placed and locked using the local regions in
`placement/provisional-blocks.csv`; the generated
`placement/provisional-placement-report.md` records the current allocation and
remaining review gates.

`routing/aruvix-ecp5-bga-escape-trial.kicad_pcb` is the generated assigned-ball
fanout experiment. It uses conventional dogbones for low-speed/configuration
signals while preserving controlled pairs and clock egress on F.Cu. Its
per-ball geometry is recorded in `routing/bga-escape-trial.csv`; it is not a
destination-routed or fabrication-ready PCB.

`routing/aruvix-ecp5-power-escape-trial.kicad_pcb` adds a unique dogbone and
through-via candidate for every required ground, core, bank, and used-DCU0
supply ball. It proves local plane-entry capacity only; actual plane zones and
PDN validation remain outstanding.

`layout/aruvix-ecp5-reva-working.kicad_pcb` is the single canonical working
PCB for review. It combines placement, assigned-signal fanout, required
power/ground plane entry, and paired-via HDMI/SFP-TX egress. Trial boards remain
as reproducible evidence; new routing work advances the canonical working PCB.

## Stackup target

Use a six-layer controlled-impedance board unless the selected fabricator
proposes a clearly better equivalent stack. The working target is:

| Layer | Use | Notes |
| --- | --- | --- |
| L1 F.Cu | Components and short signal breakout | USB2, clocks, local passives, short fanout |
| L2 In1.Cu | Solid ground reference | Primary return plane for L1 and L3 |
| L3 In2.Cu | Signal | BGA escape and slower board-level routing |
| L4 In3.Cu | Power | 5 V protected, 3.3 V, 1.2 V, 2.5 V, filtered DCU islands |
| L5 In4.Cu | Solid ground reference | Return plane for L4/L6 and stitching shield regions |
| L6 B.Cu | Signal and secondary passives | BGA escape, low-speed routing, optional bottom decoupling |

Do not finalize trace widths from generic calculators. Ask the fabricator for
the real dielectric thickness, copper weight, soldermask model, minimum laser
or mechanical drill, annular ring, BGA pad-stack limits, and controlled
impedance coupon options. Set KiCad netclass geometry only after that response.
The current RFQ order is Sierra Circuits first and JLCPCB second; see
`fabrication/fabricator-selection.md` and send both candidates the same
`fabrication/stackup-request.md` requirements.

Until a response arrives, placement and trial routing use the explicitly
revisable JLC3313 assumptions in
`fabrication/provisional-layout-profile.md`. These values are sufficient for
fanout/topology experiments but are not fabrication-release impedance data.

Initial impedance goals:

- USB 2.0 D+/D-: 90 ohm differential.
- HDMI pseudo-differential and SFP+/DCU pairs: 100 ohm differential.
- 25 MHz and 125 MHz clocks: continuous reference plane, no test stubs.
- Power routing: size by current and temperature rise, not default KiCad width.

## Placement order

1. Lock the board-edge connector strategy: USB-C J3, HDMI J4, microSD J5,
   PS/2 J6, SFP+ J7/cage, and PMODs.
2. Place U1 so the SFP+/DCU, HDMI, FT2232H, SPI flash, and PMOD banks escape
   without crossing avoidable power regions.
3. Place the USB-C power/data cluster: J3, TPS25751AD, VBUS clamp, CC
   capacitors, PPHV capacitors, U10 EEPROM, J9 programming header, FT2232H USB
   ESD, and FT2232H.
4. Place the buck regulators as a compact power island fed only from
   `+5V_PROTECTED`. Keep switch loops off the SFP+, HDMI, clocks, and DCU
   reference region.
5. Place FPGA decoupling by rail and quadrant before routing signals. The
   dense 1.2 V and ground balls drive the escape strategy.
6. Place the boot flash and recovery JTAG header near their assigned U1 balls.
7. Place clocks last only if there is still a short, direct route to the
   assigned pins; otherwise move U1 or the relevant connector block.

## CABGA554 escape

The U1 footprint uses 0.4 mm lands on a 0.8 mm pitch depopulated CABGA554
pattern. Treat the current footprint as structurally generated but still
requiring independent land-pattern review before fabrication.

Working assumptions until the fabricator responds:

- Prefer dogbone fanout for inner balls unless via-in-pad is explicitly chosen
  with filled/capped process control and assembly sign-off.
- Keep every ground ball tied to L2/L5 with short, direct vias.
- Avoid routing high-current power through narrow BGA escape necks; enter the
  FPGA power regions from planes with local via arrays.
- Do not consume all escape channels with reserved PMOD and UI nets before
  SFP+, clocks, configuration, and power are proven routable.
- Preserve the DNP unused-DCU strap options until Lattice gives written
  guidance.

## Region constraints

- USB-C/FTDI/PD: one compact board-edge region. Raw `USB_VBUS_RAW` must stay
  physically distinct from post-contract `+5V_PROTECTED`.
- SFP+: board edge, shortest DCU0 channel-0 path, no probing pads, no
  unnecessary layer changes, clear of regulator switch nodes.
- HDMI: board edge, four controlled differential routes, ESD at connector,
  AC-coupling close to the intended side after placement review.
- microSD and PS/2: board edge with insertion/plug clearance proven from the
  manufacturer drawings.
- PMODs: edge-accessible, 3.3 V only, with power protection close to headers.
- Clocks: place oscillators close to U1 balls A2 and the DCU0 REFCLK pins with
  uninterrupted return paths.

## Release gates

- Fabricator stackup and impedance table accepted and entered into KiCad.
- Generated placement manifest is current and every footprint resolves.
- CABGA554 footprint and pad stack reviewed against Lattice and assembly
  process limits.
- Connector/cage drawings checked against board edge, courtyard, insertion
  direction, and keep-outs.
- Lattice Power Calculator result reviewed against the 15 W USB-C budget.
- USB-C PD image programmed/read back on U10 and insufficient-source behavior
  verified.
- Full ERC/DRC, grouped BOM, assembly notes, and independent schematic/layout
  review complete.
