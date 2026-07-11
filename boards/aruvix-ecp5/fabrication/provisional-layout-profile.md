# Provisional Rev-A layout profile

Status: **approved for iterative placement and trial routing; not fabrication
release**.

This profile deliberately converts the open fabricator questions into one
named, revisable assumption set. It allows placement, BGA escape experiments,
and first-pass routing to proceed before DFM. A fabricator response can replace
these values without changing the schematic or component-region plan.

## Assumed process

- Fabricator model: JLCPCB six-layer JLC3313, nominal 1.6 mm.
- Finish: ENIG.
- Copper: 0.035 mm outer layers; 0.0152 mm inner layers.
- Layer use: L1 signal/components, L2 solid GND, L3 signal, L4 power,
  L5 solid GND, L6 signal/components.
- Outer prepreg: 0.0994 mm JLC3313, provisional Dk 4.1.
- L2-L3 and L4-L5 cores: 0.55 mm NP-155F, provisional Dk 4.41.
- Center dielectric: 0.1504 mm JLC2116-equivalent, provisional Dk 4.16.
- Solder mask: 0.01 mm nominal per side, provisional Dk 3.8 for impedance
  calculations.
- Standard BGA escape: dogbone, 0.50 mm via pad, 0.20 mm finished drill.
- CABGA554 copper land: 0.40 mm circular; pin 1 remains identified by package
  graphics rather than a different copper shape.
- No blind/buried vias or via-in-pad in the first trial route.
- Local BGA escape trace: 0.10 mm width and 0.10 mm clearance.

The center dielectric is normalized so KiCad's modeled finished stack totals
1.6 mm. It is an engineering approximation, not a claim about the fabricator's
pressed thickness. Replace it with the returned production construction.

## Provisional netclasses

| Netclass | Width | Gap/clearance | Via | Intended use |
| --- | ---: | ---: | ---: | --- |
| `BGA_ESCAPE_PROVISIONAL` | 0.10 mm | 0.10 mm | 0.50/0.20 mm | Local CABGA554 fanout only; assign manually while escaping |
| `USB2_90R_PROVISIONAL` | 0.15 mm | 0.13 mm pair gap | 0.50/0.20 mm | USB-C to ESD to FT2232H |
| `DIFF100_PROVISIONAL` | 0.13 mm | 0.15 mm pair gap | 0.50/0.20 mm | HDMI, SFP+/DCU, LVDS reference clock |
| `CLOCK50_PROVISIONAL` | 0.15 mm | 0.15 mm clearance | 0.50/0.20 mm | 25 MHz clocks and similar direct clock routes |
| `POWER_PROVISIONAL` | 0.50 mm | 0.20 mm clearance | 0.60/0.30 mm | FPGA rails and ordinary local power branches |
| `POWER_3A_PROVISIONAL` | 1.00 mm | 0.25 mm clearance | 0.80/0.40 mm | Raw/protected 5 V distribution before plane pours |

The 90-ohm and 100-ohm geometries are routing placeholders. Do not release
Gerbers using them until checked in the selected fabricator's field solver or
returned impedance table.

## Iteration policy

Placement may proceed under this profile. Trial routing may proceed to prove
fanout and topology, but use these rules:

1. Keep all controlled pairs on L1 over the uninterrupted L2 ground plane
   wherever practical.
2. Treat L3 as a provisional escape/slow-signal layer until its reference
   relationship is reviewed.
3. Do not cross splits in L4 with L3 routes that depend on L4 as their return.
4. Use the BGA escape class only inside the fanout field, then widen to the
   destination netclass.
5. Do not add via-in-pad merely to reduce placement effort; first prove the
   dogbone option.
6. Keep switch nodes and regulator loops out of the clock, USB, HDMI, and
   SERDES regions.
7. Record every rule that prevents completion. Those conflicts drive the next
   stackup or layer-count revision.

## Mandatory revisit points

Revise this profile when any of the following arrives:

- Fabricator stackup or impedance calculation.
- CABGA554 escape DFM result.
- Lattice Power Calculator result.
- Connector/cage mechanical correction.
- Evidence that six layers cannot escape U1 while preserving return planes.

Changing the profile is expected. The purpose of the profile is to make those
changes explicit and localized instead of requiring repeated manual analysis
across the whole design.
