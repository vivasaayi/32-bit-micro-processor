# DVI-compatible HDMI output contract

Rev A provides fixed-mode DVI video through an HDMI Type-A receptacle. The
FPGA uses four explicit complementary LVCMOS33 pairs, following the proven
ULX3S GPDI technique. This is not a standards-complete HDMI transmitter.

## Connector and protection

- J4: Amphenol ICC `10029449-111RLF`, horizontal HDMI Type-A receptacle.
- C118-C125: 22 nF, 50 V, C0G AC-coupling capacitors on all eight conductors.
- D1-D8: TI `TPD1E05U06DYA`, low-capacitance connector-side ESD protection.
- F2: Bourns `MF-PSMF010X-2`, 100 mA resettable protection for HDMI +5 V.
- C126: local 100 nF bypass on the fused `HDMI_5V` branch.
- Signal-reference pins connect to digital ground; the connector shell uses
  the separately managed `CHASSIS_GND` net.

The AC coupling is copied from the later ULX3S GPDI revisions. Do not replace
these capacitors with zero-ohm links without revalidating sink biasing,
common-mode voltage, emissions, and hot-plug behavior.

## Pair mapping

| HDMI lane | HDL index | FPGA balls | Bank-7 functions |
| --- | --- | --- | --- |
| Blue/data 0 | `gpdi_[dp/dn][0]` | C2/C1 | PL11A/PL11B |
| Green/data 1 | `gpdi_[dp/dn][1]` | D4/D3 | PL14A/PL14B |
| Red/data 2 | `gpdi_[dp/dn][2]` | D2/E1 | PL17A/PL17B |
| Pixel clock | `gpdi_[dp/dn][3]` | F2/F1 | PL20A/PL20B |

All eight outputs are constrained as LVCMOS33 with 4 mA drive. The HDL emits
the negative legs as explicit logical complements.

## Deliberate rev-A omissions

HDMI pins for DDC SCL/SDA, CEC, utility, and HPD are marked no-connect. The
initial 640 x 480 DVI mode therefore does not read EDID and cannot depend on
hot-plug detection. These features can be added later with suitable 5 V
tolerance and level translation.

## Layout constraints

- Place J4 at the board edge and D1-D8 immediately behind it.
- Route J4 to ESD to AC coupling to FPGA as four 100 ohm differential pairs.
- Length-match within each pair; pair-to-pair matching is secondary.
- Keep every ESD ground return short and via directly into a solid ground
  reference without creating a signal stub.
- Do not add test points to the connector-side high-speed nets.
- Verify J4 and every protection footprint against current package drawings
  before fabrication release.
