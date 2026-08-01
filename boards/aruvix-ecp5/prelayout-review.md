# Pre-layout release review

Status: **capture complete; fabrication release blocked**.

The schematic now captures the planned Rev-A platform blocks: regulated FPGA
rails, boot flash and recovery JTAG, FT2232H JTAG/UART bridge, Type-C debug
data interface, system and SERDES clocks, SFP+, HDMI/DVI, microSD SPI,
PS/2-fallback keyboard, local UI, and two PMOD host sockets.

## Automated evidence

Run these checks from this directory:

```sh
python3 tools/generate_device.py --check
python3 tools/generate_schematic_skeleton.py
python3 tools/audit_prelayout.py
kicad-cli sch erc aruvix-ecp5.kicad_sch --severity-all
kicad-cli pcb drc aruvix-ecp5.kicad_pcb --severity-all
```

`audit_prelayout.py` requires every assignment-table ball to have exactly one
generated FPGA net mapping and verifies that the exported schematic netlist
connects that net to the same U1 ball. It audits active, fixed, routed, and
reserved assignments. Reserved hardware nets are intentionally excluded from
the LPF until matching HDL ports are introduced. The review caught and closed
the original omission of the fixed flash CS# (AB2) and IO2/WP# (AF2) balls.

The active Rev-A HDL interface was also rebuilt on 2026-07-10 with the local
open-source toolchain against `um5g-85k`, `CABGA554`, and speed grade 8. Place,
route, timing, and bitstream packing passed with these reported margins:

| Clock | Required | Reported maximum |
| --- | ---: | ---: |
| TMDS shift | 125 MHz | 405.68 MHz |
| Pixel | 25 MHz | 80.52 MHz |
| Core divider | 3.2 MHz | 8.41 MHz |

## Capture review result

| Area | Result | Remaining release work |
| --- | --- | --- |
| Device and ball map | 554 CABGA554 balls generated and structurally checked | Independent package/footprint review before layout release |
| Active HDL interface | Exact CABGA554 LPF generated from active assignments; place, route, timing, and bitstream packing pass | Add HDL ports and constraints only when a reserved hardware signal is promoted |
| Reserved I/O | User button plus two PMOD sockets reserved in ball map | Add HDL ports, then deliberately promote each required net to active |
| Digital rails | Rail tree, sequencing, and FPGA bypass capture complete | Lattice Power Calculator, regulator layout, thermal/current review |
| USB-C debug and board power | FT2232H data path plus TPS25751AD SafeMode sink, EEPROM, CC/VBUS protection, protected PPHV handoff, and first 5 V / 3 A-only full-flash image captured | Program/read back U10, resolve TI-export identity/PR-swap metadata, and complete TI checklist review |
| SERDES/SFP+ | DCU0 channel-0 interface and selectable unused-DCU options captured | Lattice written unused-DCU ruling, loopback bitstream, connector/cage footprint audit |
| HDMI/microSD/PS2/UI/PMOD | Electrical capture and ball assignments complete | Connector mechanical audit, board-edge placement, prototype bring-up |
| PCB | U1-only six-layer placement shell has no DRC violations; layout-readiness plan captured | Fabricator stackup, final impedance rules, full component placement, routing, BOM, fabrication outputs |

## Fabrication blockers

1. Validate the frozen 5 V / 3 A USB-C input contract. Program and read back
   U10 with the generated TPS25751A sink-only image, verify PPHV remains off
   for insufficient sources, resolve TI-export identity/PR-swap metadata, and
   complete the current TI checklist review.
2. Run the Lattice Power Calculator using the intended fabric, HDMI, FTDI,
   SFP+, PMOD, and startup assumptions. Use its result to review each buck,
   the 5 V branch, cable capability, and thermal margin.
3. Apply and independently review the unused-DCU assembly override from
   Lattice Hardware Checklist `FPGA-TN-02038-2.1`: populate R8 and R12; leave
   R9-R11 and R13-R23 DNP.
4. Build and prove the minimal DCUA loopback bitstream before routing the SFP+
   channel for fabrication.
5. Audit every non-generic connector and package land pattern against its
   current mechanical drawing: SFP+/cage, HDMI, USB-C, USB-A, microSD, and
   the FPGA BGA.
6. Obtain the fabricator's six-layer stackup, then set actual 100 ohm
   differential and single-ended impedance geometry before placement/routing.
7. Add all components to the PCB, route power and high-speed interfaces, then
   repeat ERC/DRC, BOM availability, assembly, and independent review.

## Explicitly not release evidence

A clean DRC on the present U1-only PCB shell proves only that the generated
FPGA footprint shell is syntactically valid. It does not demonstrate component
clearance, regulated-power loop layout, escape routing, controlled impedance,
EMC, thermal performance, or fabricator manufacturability.
