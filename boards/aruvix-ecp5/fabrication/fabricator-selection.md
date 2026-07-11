# Rev-A fabricator selection

Status: **primary and secondary RFQ candidates selected; stackup not frozen**.

Research date: 2026-07-10.

## Recommendation

Send the first custom stackup/DFM request to **Sierra Circuits**. Send the same
requirements to **JLCPCB** as a second-source and cost comparison. Keep
**PCBWay** as a third quote if either response leaves the BGA escape, impedance
coupon, or assembly inspection requirements ambiguous.

The first AruviX ECP5 spin carries a 554-ball FPGA, 5 Gb/s SFP+ channel,
USB 2.0, HDMI/DVI pairs, multiple switch-mode rails, and several provisional
mechanical footprints. Engineering review and a documented stackup response
are more important than obtaining the lowest bare-board price.

## Candidate comparison

| Candidate | Published fit for Rev-A | Use in this project |
| --- | --- | --- |
| Sierra Circuits | Online service supports BGA pitch down to 0.5 mm, via-in-pad with non-conductive fill, controlled impedance up to eight layers at +/-10%, and U.S. fabrication/assembly. Custom/HDI service adds stackup engineering and tighter capabilities. | Primary custom RFQ and first-spin DFM partner. Ask for dogbone and filled/capped via-in-pad options. |
| JLCPCB | Published multilayer capability includes 0.09/0.09 mm local trace/space, 0.2 mm BGA pads, +/-10% impedance, and filled/capped via-in-pad for six-layer boards. | Second-source quote and manufacturability comparison using a named standard stackup. |
| PCBWay | Published capability includes 0.15 mm drills, 0.15 mm annular rings, multilayer fabrication, assembly, and +/-10% impedance control. | Third quote if the first two responses do not provide a complete stackup and DFM answer. |

## Official capability sources

- Sierra Circuits online manufacturing:
  <https://www.protoexpress.com/products/online-pcb-manufacturing/>
- Sierra Circuits HDI capabilities:
  <https://www.protoexpress.com/products/hdi-printed-circuit-boards/>
- JLCPCB manufacturing and assembly capabilities:
  <https://jlcpcb.com/capabilities/Capabilities%2C/>
- PCBWay PCB capabilities:
  <https://www.pcbway.com/capabilities.html>

## Quote decision gates

Do not select a fabricator solely because the online portal accepts the board
dimensions. The written response must include:

1. Exact L1-L6 materials, copper, and dielectric thicknesses.
2. Production width/gap for 90-ohm and 100-ohm differential routes.
3. A confirmed CABGA554 dogbone via/pad geometry and an optional filled/capped
   via-in-pad geometry.
4. Solder-mask rules for 0.4 mm BGA lands and the TPS25751 WQFN.
5. Impedance tolerance, coupon method, and whether measured results are
   supplied.
6. Bare-board electrical test, assembly X-ray/AOI coverage, panel rules, lead
   time, NRE, and quantity pricing.

Prefer the response that provides a complete, internally consistent process
table and an engineer-reviewed DFM path. A lower quote with unspecified
dielectric, via fill, or impedance verification does not clear the release
gate.
