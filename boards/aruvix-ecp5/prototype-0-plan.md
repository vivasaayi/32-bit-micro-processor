# Prototype-0 execution plan

Status: **active learning-board program; not released for fabrication**.

Prototype-0 (P0) is the first complete pass through schematic review, PCB
layout, simulation, fabrication, assembly, bench bring-up, FPGA programming,
and CPU execution. It is allowed to be electrically or mechanically
suboptimal. It is not allowed to hide known safety, short-circuit, assembly,
or programming-access failures.

P0 uses one bare-PCB design and three assembly variants. This lets the power
system be tested before every expensive FPGA is exposed to it while preserving
an end-to-end board build on the same Gerbers.

## Success criteria

P0 is complete when all of the following evidence exists:

1. KiCad opens the canonical schematic and PCB without rescue dialogs, all
   intended components are placed, and the 3D viewer shows the assembled board.
2. Schematic ERC and PCB DRC either pass or have a short, reviewed waiver list
   in the release package. No waiver may cover a power short, unconnected
   required supply, board-outline error, or missing programming path.
3. The simulation package runs the regulator operating-point, startup, and load
   transient cases plus the FPGA logic testbench used for first programming.
4. A fabrication package contains Gerbers, drills, IPC-356, BOM, position data,
   schematic PDF, board STEP, fabrication notes, reports, and checksums.
5. At least one physical P0 PCB is received and inspected. A non-working board
   still satisfies the learning objective only after the failure is measured,
   recorded, and converted into a Rev-B action.
6. A minimum FPGA assembly reports the ECP5 JTAG ID, accepts an SRAM bitstream,
   blinks an LED, boots the same image from SPI flash, and emits a CPU UART
   message.

HDMI, microSD, keyboard, PMOD, and SFP+ are feature bring-up targets, not gates
for the first CPU message. SFP+ is DNP on the first minimum assembly.

## Assembly variants

All variants use the same bare PCB. Do not plan to add U1 to a power-only board
after reflow; assemble separate boards.

| Variant | Populate | Primary result |
| --- | --- | --- |
| P0-A power | USB-C receptacle and protection, TPS25751A and EEPROM, three bucks, sequencer parts, rail passives, LEDs, and test points; omit U1 and feature ICs | Validate PD handoff, sequencing, rail accuracy, ripple, load response, and thermal behavior without risking an FPGA |
| P0-B minimum FPGA | P0-A plus U1, 25 MHz clock, SPI flash, configuration straps, reset, direct JTAG recovery, FT2232H debug/UART path, and at least one LED | JTAG ID, SRAM blinky, flash boot, and CPU UART output |
| P0-C full | P0-B plus HDMI, microSD, keyboard, PMOD, remaining UI, and optional SFP+ population | Feature and signal-integrity bring-up |

Recommended first order: five or more bare boards, with one P0-A, two P0-B,
one P0-C, and at least one unassembled spare. Contract assembly may split the
BOM/placement variants or populate only P0-B/P0-C while P0-A is hand assembled.
The generated per-reference population intent is in
`prototype-0/assembly-variants.csv`; it is not an orderable BOM until sourcing
and assembly-house part matching are complete.

## Prototype assumptions

These assumptions are allowed for P0 and must be revisited for Rev B:

- Six-layer, 1.6 mm, standard through-via construction is the cost-controlled
  target. Final trace geometry comes from the selected fabricator's reviewed
  stackup; no provisional impedance number is fabrication evidence.
- The 57 FPGA 100 nF bypass capacitors may use the generated plane-coupled 0201
  fallback where direct 0402 placement is blocked. This is a P0 learning risk,
  not a claim of production-quality PDN performance.
- The stock KiCad 23 x 23 mm FCPBGA STEP body is an envelope-only U1 3D
  placeholder. It has the correct body envelope and pitch, but its rendered
  ball pattern is not CABGA554. The generated 554-pad ECAD footprint is the
  copper authority.
- J1 uses a local 50 x 14.5 x 10.4 mm cage envelope. J5, J6, U9, Y1, Y3, and
  L1-L3 use same-package or same-envelope KiCad models where exact vendor STEP
  files are unavailable. These are visualization aids, not connector or height
  clearance evidence; vendor STEP replacement remains a mechanical-review gate.
- Lattice Hardware Checklist `FPGA-TN-02038-2.1` controls unused-DCU assembly:
  the schematic populates R8 to power DCU0 channel-1 VCCHTX and R12 to power DCU1 VCCA;
  leave R9-R11 and R13-R23 DNP. Unused RX, reference-clock, and TX signal pins
  remain open. This decision supersedes the earlier unresolved-document note
  and still requires an independent schematic/BOM review before U1 assembly.
  The six permitted open SERDES supply-option nets remain explicit, named ERC
  waivers for P0.
- The generated TPS25751A 5 V / 3 A sink image is the P0 power contract. U10
  must be programmed and read back before connecting a P0-B or P0-C assembly to
  an arbitrary USB-C source.

## Milestones

### M0 - Digital twin closes

- Regenerate and validate symbols, footprint, ball map, schematic, and LPF.
- Resolve ERC findings into corrections or named P0 waivers.
- Place every component in the canonical PCB and reach complete 3D coverage
  for all components with physical bodies. Bare test pads need no STEP model.
- Freeze board outline, connector edge locations, mounting holes, keepouts,
  assembly sides, and height constraints.

Exit: a reviewable schematic, PCB, 3D view, and reproducible audit report.

### M1 - Power and minimum-boot layout

- The standard-stackup 0201 decoupling fallback is promoted into the canonical
  board; +1V2/+3V3 L4 coverage and the nine-site +2V5 routed tree are generated,
  while filled-zone and PDN review remain open.
- The three TPS62A03A channels have a generated, clearance-audited placement
  and local-loop profile promoted into the canonical board. A separate
  output-handoff trial connects all three post-inductor nodes to the FPGA rail
  distribution with three vias per channel; canonical promotion and
  current-density review remain open. The revised In2.Cu +1V2 corridor ties
  both L4 +1V2 islands together and estimates 22.7 mV drop for the 2 A abstract
  load at 85 C, inside the provisional 24 mV allocation.
- A generated +5V_PROTECTED path is continuous from the filled local PPHV
  plane through the L4 trunk to all three regulator input capacitors. It
  remains a separate trial pending current-density and thermal review.
- A generated PG/SEQ_EN trial connects U2, U3, U4, R7, and TP5 on a dedicated
  B.Cu spine and includes R7's low-current +5V_PROTECTED feed on In3.Cu.
  Canonical promotion, DRC, startup simulation, and bench validation remain
  open.
- A generated minimum-boot phase-1 trial closes the complete Y3-to-R62-to-U1
  25 MHz clock path and the U1-to-R73-to-D15 LED0 path. All generated copper is
  clearance-audited and closes exactly four ratsnest edges; SPI flash,
  recovery JTAG, PROGRAMN, INITN, DONE, and canonical promotion remain open.
- A generated minimum-boot phase-2 trial closes all seven Master-SPI flash
  nets, including R40 and the six required signal pulls, for 13 additional
  ratsnest edges. Its ten generated vias and routed copper pass the all-layer
  clearance audit. CS and MCLK provisionally use In4.Cu while In1.Cu remains
  the solid primary ground plane; return-path redesign or approval, recovery
  JTAG, configuration controls and straps, and canonical promotion remain open.
- A generated minimum-boot phase-3 trial closes CFG[2:0], PROGRAMN, INITN,
  DONE, the PROGRAM switch/GND connection, and J2 pin 10 for eight additional
  ratsnest edges. It relocates SW1 away from its U5 pad overlap and passes the
  exact all-layer clearance audit. In2.Cu and In4.Cu signal use remains
  provisional; recovery JTAG TCK/TMS/TDI/TDO and canonical promotion remain
  open.
- A separate U9 thermal trial validates nine GND-pad vias and six isolated
  DRAIN-pad vias; paste, tenting, and bottom-copper review remain open.
- A filled local PPHV trial connects U9 and all three protected-output
  capacitors with six vias per layer change; promotion and thermal review remain
  open.
- Place and route USB-C/PD, regulator distribution and sequencing, clocks,
  flash, JTAG, reset, and one LED before optional features.
- Fill and inspect ground/power planes and check every FPGA supply path.
- Run ERC, DRC, clearance, return-path, and manufacturability audits.

Exit: P0-A and P0-B are electrically routable and testable on the same PCB.

### M2 - Simulation and release candidate

- SPICE: protected 5 V path approximation, three regulator operating points,
  startup/sequencing, and minimum/maximum/load-step cases.
- Digital: synthesize/place/route the CABGA554 blinky and CPU smoke-test image;
  run its RTL testbench and pack the programming artifacts.
- SI/PDN: document controlled-impedance geometry and perform first-pass IBIS or
  field-solver checks for HDMI/SFP where models are available.
- Generate and independently inspect the complete fabrication package.

Exit: signed P0 release checklist with all assumptions and waivers visible.

The first executable system-level smoke model is in `simulation/`. It checks
rail ordering and a static-load assumption only; TI-model stability and
post-layout parasitic simulations remain open.

### M3 - Fabrication and incoming inspection

- Order bare PCBs and assembly variants; archive vendor DFM questions and the
  exact approved stackup.
- Inspect dimensions, layer registration evidence, finishes, solder mask,
  BGA escape, polarity marks, and assembly orientation before power is applied.
- Check all rails for shorts with a current-limited bench supply.

Exit: physical boards identified by serial number and linked to the release
manifest.

### M4 - Staged bring-up

1. P0-A: program/read back the PD EEPROM, negotiate 5 V, verify PPHV behavior,
   and measure +3V3, +1V2, +2V5, sequencing, ripple, and thermal rise under load.
2. P0-B: verify shorts again, use current-limited power, read JTAG IDCODE, load
   SRAM blinky, test reset/clock, program flash, power-cycle, then capture the
   CPU UART banner.
3. P0-C: bring up one interface at a time: FTDI, HDMI, microSD, keyboard, PMOD,
   then SFP+ loopback if populated.

Exit: measured results and failures are recorded against board serial numbers.

### M5 - Analysis and Rev-B input

- Compare measured rails, ripple, startup, clock quality, temperatures, and
  interface margins with simulations.
- Perform fault injection and boundary tests only after normal bring-up passes.
- Convert every bodge, DNP change, waiver, and failed measurement into a Rev-B
  issue with evidence and a proposed correction.

## Human and vendor gates

The following inputs cannot be manufactured into truth by a generator:

- Fabricator-approved six-layer stackup and controlled-impedance geometry.
- Independent package/connector drawing audit and assembly capability review.
- Lattice Power Calculator result for the actual placed-and-routed bitstream.
- TPS25751A EEPROM programming/readback and TI checklist review.
- Final BOM availability, substitutions, lifecycle, and assembly-part matching.
- Human inspection of filled zones, 3D clearances, polarity, pin 1, and release
  plots before ordering.

## Immediate work order

1. Close the current ERC findings and update the unused-DCU population table.
2. Complete U1 and connector 3D-model coverage and export a board STEP preview.
3. Complete the promoted 0201 plane-coupled P0 decoupling PDN review, then place
   the power tree and minimum-boot components around it.
4. Route the regulator loops and minimum boot path before optional interfaces.
5. Create executable simulation and release-audit commands.
