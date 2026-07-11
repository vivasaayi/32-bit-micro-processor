# Rev-A fabricator stackup request

Status: **request template; fabricator response required before placement freeze**.

Please propose a manufacturable six-layer controlled-impedance stackup for the
AruviX ECP5-5G Rev-A board. The current outline is provisionally 100 x 70 mm
and the target finished thickness is 1.6 mm unless a different thickness gives
materially better CABGA554 escape or impedance geometry.

## Board constraints

- FPGA: Lattice `LFE5UM5G-85F-8BG554I` in 23 x 23 mm CABGA554.
- BGA pitch: 0.8 mm with 0.4 mm nominal copper lands.
- Layer intent: L1 signal/components, L2 solid GND, L3 signal, L4 power,
  L5 solid GND, L6 signal/components.
- Outer-layer USB 2.0 target: 90 ohm differential.
- HDMI pseudo-differential, SFP+/DCU, and LVDS clock target: 100 ohm
  differential.
- High-current rails: 5 V input up to 3 A, three local 3 A buck stages, and
  separately filtered FPGA/DCU rails.
- Preferred finish: ENIG unless the fabricator recommends a better process for
  the 0.8 mm BGA and fine-pitch WQFN parts.

## Response requested

Return the actual production values for every item below. Do not substitute
generic calculator values.

| Item | Fabricator response |
| --- | --- |
| Finished board thickness and tolerance | |
| L1-L6 finished copper weights | |
| Core/prepreg material family and nominal Dk/Df | |
| Dielectric thickness between every copper layer | |
| Minimum production trace/space | |
| Minimum finished mechanical drill and capture pad | |
| Minimum annular ring and hole-to-copper clearance | |
| Recommended 0.8 mm BGA dogbone via drill/pad | |
| Via aspect-ratio limit | |
| Filled/capped via-in-pad capability and added cost | |
| Solder-mask registration and minimum mask web | |
| Recommended BGA mask definition for 0.4 mm lands | |
| Controlled-impedance tolerance | |
| Impedance coupon availability and report format | |
| ENIG thickness range or proposed alternative finish | |
| Panel rails, tooling holes, fiducials, and breakaway rules | |

## Impedance geometry requested

Please provide production-ready width, gap, copper thickness, reference layer,
and solder-mask assumptions for:

| Route class | Preferred layer/reference | Target | Width | Gap | Tolerance |
| --- | --- | ---: | ---: | ---: | ---: |
| USB 2.0 D+/D- | L1 referenced to L2 | 90 ohm differential | | | |
| HDMI/DVI pairs | L1 referenced to L2 | 100 ohm differential | | | |
| SFP+/DCU pairs | L1 referenced to L2 | 100 ohm differential | | | |
| Inner signal pair | L3 referenced to L2 or L4 | 100 ohm differential | | | |
| 25/125 MHz clocks | L1 referenced to L2 | 50 ohm single-ended | | N/A | |

If an asymmetric or alternative stackup materially improves the BGA escape or
100-ohm geometry, include it as an option and identify its cost and lead-time
impact.

## Release condition

The returned stackup must be entered into KiCad before controlled-impedance
netclasses, BGA escape vias, or high-current geometry are frozen. Fabrication
release also requires an independent CABGA554 land-pattern review and final
connector/cage mechanical review.
