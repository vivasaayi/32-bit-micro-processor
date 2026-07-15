# AruviX ECP5 board

Target FPGA: Lattice ECP5-5G `LFE5UM5G-85F-8BG554I`.

Status: **active rev-A board target**. The goal is to get a usable AruviX
computer board fabricated quickly with no paid FPGA tool license, then revisit
newer commercial FPGA families after the platform is proven.

## Open in KiCad

Open `aruvix-ecp5.kicad_pro` with **KiCad 10.0 or newer**. The project opens to
the rev-A design cover sheet and loads the local `AruviX_ECP5` symbol and
footprint libraries through `sym-lib-table` and `fp-lib-table`.

The schematic hierarchy contains nine subsystem sheets: power, FPGA I/O banks,
configuration/debug, clocks, DCU power, SFP+ interface, FT2232H debug bridge,
USB-C PD power input, and I/O connectors. All twelve U1
symbol units are placed exactly once across the appropriate sheets. These are
device-placement sheets; electrical wiring and support components remain in
progress.

The accompanying PCB is a provisional 100 x 70 mm, six-layer placement shell.
It contains the verified CABGA554 footprint as U1, but its outline, placement,
stackup, and routing are not released for fabrication.

## Decision

Use ECP5 for rev-A because the current AruviX standalone-computer bitstream is
already proven through the open-source flow:

- Yosys synthesis with `synth_ecp5`.
- nextpnr-ecp5 place and route.
- ecppack bitstream generation.
- openFPGALoader programming.

This keeps the board accessible on macOS/Linux without a paid Radiant
subscription and keeps the electrical design close to the ULX3S reference.

## Device choice

The rev-A OPN is frozen as `LFE5UM5G-85F-8BG554I`. The open-source flow uses
`--um5g-85k --package CABGA554 --speed 8`. This package requires a new
footprint, symbol/pin map, and LPF; it is not a drop-in replacement for the
ULX3S BG381 device.

Rev A routes DCU0 channel 0 to one SFP+ cage, but the standalone computer must
not depend on SERDES to boot or operate. DCU0 channel 1 remains unused and DCU1
is disabled. PCIe, DDR, and paid vendor IP remain outside the rev-A baseline.

## Device-capture milestone

The CABGA554 device baseline is generated deterministically from Lattice's
ECP5UM5G-85 pinout CSV:

- `AruviX_ECP5.kicad_sym`: 12-unit, 554-ball FPGA symbol.
- `AruviX_ECP5.pretty/Lattice_caBGA-554_23x23mm_Layout26x24_P0.8mm.kicad_mod`:
  23 mm package footprint with the exact depopulated ball pattern.
- `source/ecp5um5g-85-cabga554-pins.csv`: normalized vendor pin source.
- `pinout/u1-ball-map.csv`: current treatment of every populated ball.
- `pinout/assignments.csv`: provisional board signal assignments.
- `pinout/aruvix-ecp5.lpf`: generated Rev-A nextpnr constraints.
- `tools/generate_device.py`: generator and structural validator.
- `tools/generate_schematic_skeleton.py`: deterministic hierarchy and U1-unit
  placement generator.
- `power-plan.md`: corrected ECP5-5G rail and configuration baseline.

Regenerate and validate with:

```sh
python3 tools/generate_device.py --check
python3 tools/generate_schematic_skeleton.py
python3 tools/audit_prelayout.py
python3 tools/generate_placement_manifest.py --check
KICAD_PYTHON=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9
"$KICAD_PYTHON" tools/generate_placement_board.py
"$KICAD_PYTHON" tools/generate_provisional_placement.py
"$KICAD_PYTHON" tools/generate_bga_escape_trial.py
"$KICAD_PYTHON" tools/generate_power_escape_trial.py
"$KICAD_PYTHON" tools/generate_regulator_layout_trial.py
"$KICAD_PYTHON" tools/generate_working_layout.py
"$KICAD_PYTHON" tools/generate_pd_thermal_via_trial.py
"$KICAD_PYTHON" tools/audit_pd_pphv_escape.py
"$KICAD_PYTHON" tools/generate_pd_pphv_plane_trial.py
"$KICAD_PYTHON" tools/generate_regulator_distribution_trial.py
"$KICAD_PYTHON" tools/generate_regulator_sequencing_trial.py
"$KICAD_PYTHON" tools/generate_regulator_output_handoff_trial.py
"$KICAD_PYTHON" tools/generate_minimum_boot_phase1_trial.py
"$KICAD_PYTHON" tools/generate_minimum_boot_phase2_flash_trial.py
"$KICAD_PYTHON" tools/generate_minimum_boot_phase3_config_trial.py
python3 tools/analyze_regulator_distribution.py
python3 tools/analyze_regulator_output_handoff.py
"$KICAD_PYTHON" tools/audit_prototype0.py
python3 tools/audit_p0_decoupling_planes.py
python3 tools/generate_prototype0_variants.py
python3 simulation/run_power_tree_smoke.py
make -C ../../fpga board-reva
```

`generate_schematic_skeleton.py` uses the KiCad 10 stock symbol libraries. On
systems where they are not installed in the default macOS location, set
`KICAD_SYMBOL_DIR` to the directory containing the stock `.kicad_sym` files.

The footprint uses the official 23 x 23 mm body, 0.8 mm pitch, 26-column by
24-row depopulated pattern, and 0.4 mm circular copper lands. Solder-mask
expansion will be frozen with the selected fabricator. Lattice documents a four-layer escape
using 4 mil trace/space and 7 mil via drills; rev A targets six layers to
provide cleaner power distribution and routing margin.

## Rev-A feature baseline

| Block | Baseline |
| --- | --- |
| FPGA | `LFE5UM5G-85F-8BG554I`, CABGA554 |
| Power | USB-C PD 5 V / 3 A sink input planned through `TPS25751ADREFR`, then three 3 A `TPS62A03ADRLR` bucks: 3.3 V first, then sequenced 1.2 V core and 2.5 V auxiliary; filtered DCU0 channel-0 rails; configurable unused-DCU straps pending Lattice clarification |
| SERDES | DCU0 channel 0 to one SFP+ cage; optional at runtime; 5 Gb/s maximum |
| Boot | 128 Mbit 3.3 V SPI NOR on sysCONFIG |
| Runtime RAM | Internal EBR first; no external SDRAM required for rev-A bring-up |
| Debug | FT2232H channel A for JTAG, channel B for UART |
| Video | DVI-compatible HDMI output using ULX3S/GPDI-style 3.3 V pseudo-differential pairs |
| Storage | FPGA-only microSD in SPI mode |
| Keyboard | USB-A connector carrying PS/2 clock/data |
| UI | Eight LEDs, reset button, user button |
| Expansion | Two PMOD headers |

## Active references

- Hardware plan: `../../docs/fpga/04-revA-hardware-design.md`
- ULX3S study guide: `../../docs/hw/01-ulx3s-study-guide.md`
- ECP5 reference constraints: `../../fpga/board_r1.lpf`
- Open-source build flow: `../../fpga/Makefile`
- FPGA power baseline: `power-plan.md`
- PCB layout readiness: `pcb-layout-plan.md`
- Fabricator stackup request: `fabrication/stackup-request.md`
- Fabricator selection: `fabrication/fabricator-selection.md`
- RFQ cover note: `fabrication/rfq-cover-note.md`
- Provisional layout assumptions: `fabrication/provisional-layout-profile.md`
- Generator-owned provisional per-net rules:
  `fabrication/provisional-netclass-assignments.json`
- Placement manifest: `placement/placement-manifest.csv`
- Populated placement staging board:
  `placement/aruvix-ecp5-placement-staging.kicad_pcb`
- Provisional major-component anchor table and generated review board:
  `placement/provisional-anchors.csv` and
  `placement/aruvix-ecp5-provisional-placement.kicad_pcb`
- Generated placement block inventory and report:
  `placement/provisional-blocks.csv` and
  `placement/provisional-placement-report.md`
- Assigned-ball CABGA554 escape trial and reports:
  `routing/aruvix-ecp5-bga-escape-trial.kicad_pcb`,
  `routing/bga-escape-trial.csv`, and
  `routing/bga-escape-trial-report.md`
- Power/ground CABGA554 plane-entry trial and reports:
  `routing/aruvix-ecp5-power-escape-trial.kicad_pcb`,
  `routing/power-escape-trial.csv`, and
  `routing/power-escape-trial-report.md`
- Canonical generated working PCB:
  `layout/aruvix-ecp5-reva-working.kicad_pcb` with status in
  `layout/working-layout-report.md`; provisional plane geometry and coverage
  are recorded in `layout/provisional-plane-regions.json` and
  `layout/plane-region-coverage.csv`, with pair-exit evidence in
  `layout/controlled-pair-corridor-audit.csv`; local escape geometry is sourced
  from `routing/controlled-pair-local-routes.json` and reported in
  `layout/controlled-pair-local-routes.csv`, with compensation requirements in
  `layout/controlled-pair-local-lengths.csv`; the lane-ordered HDMI support bank
  is sourced from `placement/hdmi-lane-bank.json` and reported in
  `layout/hdmi-lane-bank.csv`; connector-side routing is sourced from
  `routing/hdmi-connector-route-profile.json` and reported in
  `layout/hdmi-connector-routes.csv`; the FPGA-side transition row is reported
  in `layout/hdmi-transition-vias.csv`; tuned FPGA-side L3/L6 routing is sourced
  from `routing/hdmi-fpga-side-routes.json` and reported in
  `layout/hdmi-fpga-side-routes.csv` and `layout/hdmi-fpga-side-lengths.csv`,
  with combined routed mismatch in `layout/hdmi-route-length-budget.csv`;
  SFP TX routing is sourced from `routing/sfp-tx-route.json` and reported in
  `layout/sfp-tx-route.csv` and `layout/sfp-tx-lengths.csv`; the P0 canonical
  board materializes 57 plane-coupled 0201 FPGA bypass parts with ordinary
  through-via stubs, audited in `layout/fpga-decoupling-via-audit.csv`; 48 rail
  vias use matching L4 regions and nine +2V5 sites use a validated L4 tree.
  Filled-zone, spreading-inductance, and assembler reviews remain blocking and
  are tracked per capacitor in
  `layout/fpga-decoupling-plane-coverage.csv`; the separate strict
  0402/no-via-in-pad feasibility search is implemented by
  `tools/generate_decoupling_placement_trial.py` and recorded in
  `placement/fpga-decoupling-placement-candidates.csv`,
  `placement/fpga-decoupling-placement-plan.csv`, and
  `placement/fpga-decoupling-placement-trial.md`; the follow-on 0201 versus
  filled/capped 0402 via-in-pad comparison is implemented by
  `tools/generate_decoupling_option_study.py` and recorded in
  `placement/fpga-decoupling-option-candidates.csv`,
  `placement/fpga-decoupling-option-plan.csv`, and
  `placement/fpga-decoupling-option-study.md`; the separate plane-coupled
  0201 fallback trial is generated by
  `tools/generate_decoupling_cluster_trial.py` as
  `placement/aruvix-ecp5-decoupling-cluster-trial.kicad_pcb`, with placement,
  corridor, and electrical-review evidence in
  `placement/fpga-decoupling-cluster-plan.csv`,
  `placement/fpga-decoupling-cluster-corridors.json`, and
  `placement/fpga-decoupling-cluster-trial.md`; localized 0201
  filled/capped-through-via and stacked-microvia feasibility is generated by
  `tools/generate_decoupling_advanced_via_study.py` and recorded in
  `placement/fpga-decoupling-advanced-via-candidates.csv`,
  `placement/fpga-decoupling-advanced-via-plan.csv`, and
  `placement/fpga-decoupling-advanced-via-study.md`
- Generated three-channel regulator placement and local-loop trial:
  `routing/aruvix-ecp5-regulator-layout-trial.kicad_pcb`, with placement and
  route evidence in `placement/regulator-layout-trial.csv`,
  `routing/regulator-layout-trial.csv`, and
  `routing/regulator-layout-trial.md`
- Generated protected-5 V trunk and regulator-input corridor trial:
  `routing/aruvix-ecp5-regulator-distribution-trial.kicad_pcb`, with route
  evidence and open current-density gates in
  `routing/regulator-distribution-trial.csv` and
  `routing/regulator-distribution-trial.md`; the corresponding resistance and
  voltage-drop estimate is in `routing/regulator-distribution-dc-loss.md`
- Generated regulator power-good and enable routing trial:
  `routing/aruvix-ecp5-regulator-sequencing-trial.kicad_pcb`, with clearance,
  route, R7 protected-5-V pull-up feed, and end-to-end connectivity evidence in
  `routing/regulator-sequencing-trial.csv` and
  `routing/regulator-sequencing-trial.md`
- Generated regulator output-to-FPGA rail handoff trial:
  `routing/aruvix-ecp5-regulator-output-handoff-trial.kicad_pcb`, with
  three-via output arrays, route geometry, neck constraints, and end-to-end
  connectivity evidence in `routing/regulator-output-handoff-trial.csv` and
  `routing/regulator-output-handoff-trial.md`; the handoff resistance estimate
  is in `routing/regulator-output-handoff-dc-loss.md`
- Generated minimum-boot phase-1 routing trial:
  `routing/aruvix-ecp5-minimum-boot-phase1-trial.kicad_pcb`, with validated
  25 MHz oscillator-to-FPGA and FPGA-to-LED0 routes and connectivity evidence
  in `routing/minimum-boot-phase1-trial.csv` and
  `routing/minimum-boot-phase1-trial.md`; flash, recovery JTAG, and
  configuration-control routing remain open
- Generated minimum-boot phase-2 Master-SPI flash routing trial:
  `routing/aruvix-ecp5-minimum-boot-phase2-flash-trial.kicad_pcb`, with all
  seven flash-side nets, source-series MCLK path, required signal pulls, and
  connectivity evidence in `routing/minimum-boot-phase2-flash-trial.csv` and
  `routing/minimum-boot-phase2-flash-trial.md`; the provisional CS/MCLK use of
  In4.Cu requires return-path review before canonical promotion
- Generated minimum-boot phase-3 configuration/control routing trial:
  `routing/aruvix-ecp5-minimum-boot-phase3-config-trial.kicad_pcb`, with
  CFG[2:0], PROGRAMN, INITN, DONE, the relocated PROGRAM switch, its GND
  stitch, and recovery-header PROGRAMN routed and clearance-audited. Evidence
  is in `routing/minimum-boot-phase3-config-trial.csv` and
  `routing/minimum-boot-phase3-config-trial.md`; provisional In2.Cu/In4.Cu
  use requires crosstalk and return-path review before canonical promotion
- Generated TPS25751A exposed-pad thermal-via feasibility trial:
  `routing/aruvix-ecp5-pd-thermal-via-trial.kicad_pcb`, with geometry evidence
  in `routing/pd-thermal-via-trial.csv` and
  `routing/pd-thermal-via-trial.md`
- TPS25751A PPHV off-pad escape feasibility search:
  `placement/pd-pphv-via-candidates.csv` and
  `placement/pd-pphv-escape-feasibility.md`
- Generated filled local PPHV-plane connectivity trial:
  `routing/aruvix-ecp5-pd-pphv-plane-trial.kicad_pcb`, with selected-via and
  connectivity evidence in `routing/pd-pphv-plane-trial.csv` and
  `routing/pd-pphv-plane-trial.md`
- FPGA ball map: `pinout/u1-ball-map.csv`
- SERDES/SFP+ contract: `serdes-plan.md`
- Boot and recovery contract: `configuration-plan.md`
- USB JTAG/UART bridge contract: `debug-bridge-plan.md`
- USB-C board-power contract: `usb-power-plan.md`
- System and SERDES clock contract: `clock-plan.md`
- DVI-compatible HDMI output contract: `video-plan.md`
- microSD SPI storage contract: `storage-plan.md`
- PS/2-fallback keyboard contract: `keyboard-plan.md`
- Local LEDs and buttons contract: `user-interface-plan.md`
- PMOD expansion contract: `expansion-plan.md`
- Pre-layout release review: `prelayout-review.md`
- BOM and prototype procurement review: `bom-review.md`
- Prototype-0 staged build, simulation, release, and bring-up plan:
  `prototype-0-plan.md`, with generated baseline status in
  `prototype-0/readiness-report.md`

## Near-term gates

- [x] Exact OPN frozen: `LFE5UM5G-85F-8BG554I`.
- [x] Generate and structurally verify the FPGA symbol, footprint, and complete
      CABGA554 ball map.
- [x] Generate a provisional 26-signal board LPF and pass place, route, timing,
      and bitstream packing on `um5g-85k/CABGA554/speed-8`.
- [x] Route DCU0 channel 0 to one SFP+ cage; leave DCU0 channel 1 unused and
      disable DCU1.
- [x] Resolve the unused-DCU population from Lattice Hardware Checklist
      `FPGA-TN-02038-2.1`: P0 populates R8 and R12 and leaves R9-R11/R13-R23
      DNP; retain the straps for assembly visibility and independent review.
- [ ] Prove a minimal DCUA 1.25 Gb/s loopback design with the open-source flow.
- [ ] Review provisional board I/O against connector placement, then freeze the
      rev-A LPF for schematic capture.
- [ ] Purchase prototype FPGA inventory before PCB layout release.
- [x] Capture FT2232H + EEPROM for JTAG/UART, including the 12 MHz clock,
      local 1.8 V rail, USB-C data interface, CC terminations, and ESD protection.
- [x] Freeze J3 as the shared debug-data and USB-C PD board-power input: 5 V /
      3 A only, with a SafeMode `TPS25751ADREFR` sink path before
      `+5V_PROTECTED`.
- [x] Capture the exact TPS25751AD, 64-Kbyte configuration EEPROM, SafeMode
      straps, VBUS/CC protection, and post-contract PPHV handoff to
      `+5V_PROTECTED`; remove the provisional J3 CC pull-downs.
- [x] Add J9 for first-programming access to the PD EEPROM and check in the
      reproducible 5 V / 3 A profile, GUI checklist, and image verifier.
- [x] Generate and audit the first 5 V / 3 A-only TPS25751A full-flash image.
- [ ] Program/read back U10, resolve TI-export identity and PR-swap metadata
      for release, and complete the TI schematic-checklist review.
- [ ] Decide whether to make the FT2232H practice board first.
- [x] Create an openable KiCad 10 project, review cover sheet, and provisional
      six-layer PCB shell with the CABGA554 U1 footprint.
- [x] Capture the Rev-A PCB layout-readiness baseline: six-layer target,
      placement order, CABGA554 escape assumptions, and release gates.
- [x] Prepare the fabricator shortlist, stackup questionnaire, and common RFQ
      cover note for Sierra Circuits and JLCPCB.
- [ ] Obtain fabricator stackup/impedance geometry and enter final netclasses
      before real component placement.
- [x] Add nine subsystem sheets and place U1 units 1-12 exactly once, with all
      symbol pin endpoints snapped to the KiCad connection grid.
- [x] Capture the protected-5-V to 3.3/1.2/2.5 V buck tree with 3.3-V-first
      sequencing, feedback networks, DNP feed-forward options, and test points.
- [x] Connect all U1 digital supply and ground balls and capture 57 per-ball
      100 nF bypass capacitors plus 12 rail/bank bulk capacitors.
- [x] Promote the P0 0201 plane-coupled bypass placement, local ordinary-via
      stubs, matching +1V2/+3V3 L4 regions, and routed +2V5 tree into the
      canonical PCB; filled-zone and PDN review remain open.
- [ ] Run the Lattice Power Calculator and confirm the 15 W USB-C input budget
      before board layout; change the power architecture if it is insufficient.
- [x] Capture separate populated DCU0 channel-0 filters and mutually exclusive
      DNP power/ground options for every disputed unused-DCU supply group.
- [x] Capture the Amphenol SFP+ connector/cage, direct high-speed pairs,
      management defaults, separate VccT/VccR filters, and 125 MHz LVDS DCU0
      reference oscillator.
- [x] Capture the 128 Mbit Master-SPI boot flash, `010` mode straps,
      configuration controls, direct recovery JTAG header, and required pulls.
- [x] Capture the 25 MHz LVCMOS system oscillator on FPGA ball A2 and the
      125 MHz LVDS DCU0 reference oscillator with independent filtered rails.
- [x] Capture the DVI-compatible HDMI Type-A output with eight AC-coupled
      pseudo-differential conductors, connector-side ESD, and fused +5 V.
- [x] Capture the microSD socket in FPGA-controlled SPI mode with filtered
      card power, idle pull-ups, clock damping, and connector-side ESD.
- [x] Capture the USB-A-shaped PS/2 keyboard port with explicit D-/data and
      D+/clock mapping, protected 5 V, pull-ups, damping, and ESD.
- [x] Capture eight active-high status LEDs plus separate active-low runtime
      reset and reserved user buttons.
- [x] Capture two standard 12-pin, fixed-3.3-V PMOD host sockets with
      independently protected power and 16 reserved FPGA I/O balls.
- [x] Audit every assignment-table ball against its generated FPGA schematic
      net and exported root-schematic netlist.
- [x] Capture the remaining ULX3S-derived FPGA support sheets.
- [x] Export and review the grouped BOM; record long-lead parts and the
      remaining procurement-release decisions.
- [ ] Freeze rev-A FPGA ball assignments and update `fpga/board_r1.lpf`.
- [x] Re-run `make board-reva` with the active CABGA554 LPF; place, route,
      timing, and bitstream packing pass on the exact rev-A target.

## Parked commercial track

The CertusPro-NX/LFCPNX work remains useful as future research, but it is not
the rev-A board target. It requires Lattice Radiant for real production
bitstreams and changes the package, rails, primitives, constraints, PCB stackup,
and risk profile.
