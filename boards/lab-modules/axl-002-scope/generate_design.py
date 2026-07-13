#!/usr/bin/env python3
"""Generate the AXL-002 oscilloscope front end dual-PMOD module design.

Catalog entry #2 (L5, instruments) in boards/lab-modules/README.md. AD9280
8-bit 32 MSPS parallel ADC behind a DC-coupled low-voltage front end
(rev-1 scope per the line's deferred note): jumper-selectable 10:1 divider,
OPA356 rail-to-rail buffer, BAT54S clamp. 8 data bits + clock exceed one
socket's IO, so the module spans TWO adjacent host PMODs (like axs-050).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-002-scope"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AD9280_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/AD9280.pdf"
OPA356_DS = "https://www.ti.com/lit/ds/symlink/opa356.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-002 Oscilloscope Front End Dual-PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #2 - level L5 (triggering, decimation, pre-trigger ring)",
            "Spans TWO adjacent host PMODs: J1 = D0-D7, J3 = CLK/OTR/STBY",
            "DC-COUPLED LOW-VOLTAGE FRONT END ONLY (rev-1 deferred note) - 0-2 V native span",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    ad9280 = sch.use_symbol("Analog_ADC", "AD9280ARS")
    opa356 = sch.use_symbol("Amplifier_Operational", "OPA356xxD")
    sch.use_symbol("Connector", "Conn_Coaxial")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Diode", "BAT54S")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("OSCILLOSCOPE FRONT END (AD9280, DUAL PMOD)", 20, 16, 2.5, "heading", True)
    sch.text(
        "AD9280 8-bit parallel ADC, sampled by a host-driven CLK (25 MHz from the ECP5; part is\n"
        "rated 32 MSPS). Front end is DC-COUPLED LOW-VOLTAGE ONLY for rev 1: native 0-2 V span,\n"
        "or 0-20 V with the 10:1 divider (cut JP3). BAT54S clamps the buffer input to the rails.\n"
        "WARNING (put on silkscreen): NOT a general scope probe input - no AC coupling, no\n"
        "isolation, no negative range. Requires BOTH adjacent PMOD sockets; CLK needs the\n"
        "clock-capable host pin tracked in boards/BACKLOG.md.",
        20, 28, 1.25, "heading-note",
    )

    # PMOD A: 8-bit data, all ADC-driven via 100R.
    sch.pmod_plug("J1", 45.72, 65, {
        1: "D0", 2: "D1", 3: "D2", 4: "D3", 5: "GND", 6: "3V3",
        7: "D4", 8: "D5", 9: "D6", 10: "D7", 11: "GND", 12: "3V3",
    }, value="PMOD A: DATA")

    # PMOD B: clock in, out-of-range out, standby control.
    sch.pmod_plug("J3", 45.72, 100, {
        1: "CLK", 2: "OTR", 3: "STBY", 4: None, 5: "GND", 6: "3V3",
        7: None, 8: None, 9: None, 10: None, 11: "GND", 12: "3V3",
    }, value="PMOD B: CTRL")

    # --- analog input: header + BNC, divider option, clamp, buffer ---------
    j2x, j2y = 100.0, 65.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "SIG IN (0-2V / 0-20V)",
        "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "",
        "Signal input header: 1 signal, 2 GND (parallel with the BNC)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x2 vertical 2.54 mm male pin header"},
    )
    sch.label("SIG_IN", j2x - 5.08, j2y, "j2/sig", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    j4x, j4y = 100.0, 82.0
    sch.component(
        "Connector:Conn_Coaxial", "J4", "BNC",
        "Connector_Coaxial:BNC_Amphenol_B6252HB-NPP3G-50_Horizontal",
        "https://www.amphenolrf.com/b6252hb-npp3g-50.html",
        "BNC input, parallel with J2 (stock footprint verified)",
        ["1", "2"], j4x, j4y,
        fields={"Manufacturer": "Amphenol RF", "MPN": "B6252HB-NPP3G-50"},
    )
    sch.label("SIG_IN", j4x - 5.08, j4y, "j4/sig", 180)
    sch.label("GND", j4x, j4y + 5.08, "j4/gnd")

    # Divider: SIG_IN -R1 910k- VIN -R2 100k- GND. JP3 bridges R1 (default 1:1).
    sch.passive(
        "Device:R", "R1", "910k", R0603, 125, 65, "SIG_IN", "VIN",
        description="Divider top leg; 910k/100k = 10.1:1 (910k is the closest E24 value to 900k)",
        fields=resistor_fields("RC0603FR-07910KL"),
    )
    sch.passive(
        "Device:R", "R2", "100k", R0603, 138, 65, "VIN", "GND",
        description="Divider bottom leg / input bleed (100k input impedance in 1:1 mode)",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    jp3x, jp3y = 131.0, 82.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP3", "1:1 (CUT FOR 10:1)", SJ2, "",
        "Bridged (default) = 1:1 direct input; cut = 10.1:1 divider via R1/R2",
        ["1", "2"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("SIG_IN", jp3x - 5.08, jp3y, "jp3/a", 180)
    sch.label("VIN", jp3x + 5.08, jp3y, "jp3/b")

    # Clamp: BAT54S series pair, COM on the buffer input node.
    d1x, d1y = 160.0, 65.0
    sch.component(
        "Diode:BAT54S", "D1", "BAT54S", "Package_TO_SOT_SMD:SOT-23",
        "https://assets.nexperia.com/documents/data-sheet/BAT54_SER.pdf",
        "Input clamp: VIN held between GND-0.3V and 3V3+0.3V ahead of the buffer",
        ["1", "2", "3"], d1x, d1y,
        fields={"Manufacturer": "Nexperia", "MPN": "BAT54S,215"},
    )
    sch.label("GND", d1x - 7.62, d1y, "d1/a", 180)
    sch.label("3V3", d1x + 7.62, d1y, "d1/k")
    sch.label("VIN", d1x, d1y + 5.08, "d1/com")

    # Buffer: OPA356 unity follower drives AIN.
    u2x, u2y = 185.0, 65.0
    sch.component(
        opa356, "U2", "OPA356", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", OPA356_DS,
        "200 MHz CMOS rail-to-rail op-amp, unity buffer driving the ADC input",
        [str(pin) for pin in range(1, 9)], u2x, u2y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "OPA356AIDR"},
    )
    sch.label("VIN", u2x - 7.62, u2y - 2.54, "u2/inp", 180)
    sch.label("AIN", u2x - 7.62, u2y + 2.54, "u2/inn", 180)
    sch.label("AIN", u2x + 7.62, u2y, "u2/out")
    sch.label("3V3", u2x - 2.54, u2y - 7.62, "u2/vp")
    sch.label("GND", u2x - 2.54, u2y + 7.62, "u2/vm")

    # --- ADC -----------------------------------------------------------------
    u1x, u1y = 232.0, 100.0
    sch.component(
        ad9280, "U1", "AD9280ARS",
        "Package_SO:SSOP-28_5.3x10.2mm_P0.65mm",  # symbol has no default; assigned per review
        AD9280_DS, "8-bit 32 MSPS parallel ADC, single supply",
        [str(pin) for pin in range(1, 29)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "AD9280ARSZ"},
    )
    # Left side.
    sch.label("AIN", u1x - 17.78, u1y - 20.32, "u1/ain", 180)
    sch.label("GND", u1x - 17.78, u1y - 15.24, "u1/clampin", 180)
    sch.label("AVDD_F", u1x - 17.78, u1y - 10.16, "u1/mode", 180)
    sch.label("REFTF", u1x - 17.78, u1y - 5.08, "u1/reftf", 180)
    sch.label("VREF", u1x - 17.78, u1y - 2.54, "u1/refts", 180)
    sch.label("GND", u1x - 17.78, u1y + 2.54, "u1/refbs", 180)
    sch.label("REFBF", u1x - 17.78, u1y + 5.08, "u1/refbf", 180)
    sch.label("VREF", u1x - 17.78, u1y + 10.16, "u1/vref", 180)
    sch.label("REFSENSE", u1x - 17.78, u1y + 15.24, "u1/refsense", 180)
    # Power.
    sch.label("AVDD_F", u1x - 5.08, u1y - 27.94, "u1/avdd")
    sch.label("3V3", u1x + 5.08, u1y - 27.94, "u1/drvdd")
    sch.label("GND", u1x - 2.54, u1y + 27.94, "u1/avss")
    sch.label("GND", u1x + 2.54, u1y + 27.94, "u1/drvss")
    # Right side.
    sch.label("GND", u1x + 17.78, u1y - 20.32, "u1/clamp")
    sch.label("STBY_S", u1x + 17.78, u1y - 15.24, "u1/stby")
    sch.label("GND", u1x + 17.78, u1y - 12.7, "u1/threestate")
    sch.label("ADC_OTR", u1x + 17.78, u1y - 7.62, "u1/otr")
    for i in range(8):
        sch.label(f"ADC_D{i}", u1x + 17.78, u1y - 2.54 + 2.54 * i, f"u1/d{i}")
    sch.label("CLK", u1x + 17.78, u1y + 20.32, "u1/clk")

    # --- reference, filtering, straps -----------------------------------------
    sch.text("REFERENCE (INTERNAL, TOP/BOTTOM MODE), AVDD FILTER, STRAPS",
             20, 130, 2.5, "ref-heading", True)
    sch.text(
        "MODE = AVDD selects top/bottom reference mode; REFTS = VREF, REFBS = AVSS gives a\n"
        "0 V .. VREF input span. JP4 default (1-2) sets REFSENSE to the R3/R4 tap: VREF =\n"
        "1.25 x (1 + 6.2k/10k) = 2.02 V -> the datasheet single-supply 0-2 V configuration.\n"
        "Bridge JP4 2-3 instead for REFSENSE = VREF -> VREF = 1.25 V (0-1.25 V span).\n"
        "No stock-verified ferrite bead -> AVDD is filtered with 10R + 10uF/100nF instead.",
        20, 142, 1.25, "ref-note",
    )

    sch.passive(
        "Device:R", "R3", "6.2k", R0603, 26, 160, "VREF", "REF_DIV",
        description="REFSENSE divider top: VREF = 1.25 V x (1 + R3/R4) = 2.02 V",
        fields=resistor_fields("RC0603FR-076K2L"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 39, 160, "REF_DIV", "GND",
        description="REFSENSE divider bottom",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    jp4x, jp4y = 55.0, 157.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP4", "VREF 2.0V/1.25V", SJ3, "",
        "Internal reference select: 1-2 (default) VREF=2.02V via R3/R4, 2-3 VREF=1.25V",
        ["1", "2", "3"], jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("REF_DIV", jp4x - 5.08, jp4y, "jp4/div", 180)
    sch.label("VREF", jp4x + 5.08, jp4y, "jp4/vref")
    sch.label("REFSENSE", jp4x, jp4y + 3.81, "jp4/common")

    sch.passive(
        "Device:R", "R5", "10R", R0603, 70, 160, "3V3", "AVDD_F",
        description="AVDD supply filter (with C7/C8; no stock-verified ferrite bead, documented)",
        fields=resistor_fields("RC0603FR-0710RL"),
    )
    sch.passive(
        "Device:R", "R6", "10k", R0603, 83, 160, "STBY_S", "GND",
        description="STBY default-run strap: ADC active until the host drives STBY high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R16", "100R", R0603, 96, 160, "STBY_S", "STBY",
        description="Series on the host STBY control line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 109, 160, "REFTF", "GND",
        description="REFTF decoupling (datasheet reference decoupling)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 122, 160, "REFBF", "GND",
        description="REFBF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C5", "10uF 10V X5R", C0805, 135, 160, "REFTF", "REFBF",
        description="Reference force-node bulk (datasheet: 10uF across REFTF-REFBF)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C6", "100nF 16V X7R", C0603, 148, 160, "VREF", "GND",
        description="VREF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C7", "10uF 10V X5R", C0805, 161, 160, "AVDD_F", "GND",
        description="AVDD filter bulk (10R + 10uF)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C8", "100nF 16V X7R", C0603, 174, 160, "AVDD_F", "GND",
        description="AVDD decoupling at the pin",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C9", "100nF 16V X7R", C0603, 187, 160, "3V3", "GND",
        description="DRVDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C10", "100nF 16V X7R", C0603, 200, 160, "3V3", "GND",
        description="U2 op-amp decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C11", "10uF 10V X5R", C0805, 213, 160, "3V3", "GND",
        description="Module bulk decoupling at the PMOD plugs",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    # ADC-driven outputs: 100R series x9 (D0-D7 + OTR).
    sch.text("SERIES PROTECTION ON ADC-DRIVEN LINES", 20, 178, 2.5, "series-heading", True)
    for i in range(8):
        sch.passive(
            "Device:R", f"R{7 + i}", "100R", R0603, 26 + 13 * i, 192,
            f"ADC_D{i}", f"D{i}",
            description=f"Series protection on the ADC-driven D{i} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    sch.passive(
        "Device:R", "R15", "100R", R0603, 26 + 13 * 8, 192, "ADC_OTR", "OTR",
        description="Series protection on the ADC-driven out-of-range flag",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    sch.power_flag("#FLG01", "3V3", 155, 192)
    sch.power_flag("#FLG02", "GND", 169, 192)
    sch.power_flag("#FLG03", "AVDD_F", 183, 192)

    sch.text(
        "PMOD PIN MAPS (HOST VIEWPOINT)\n"
        "J1 (PMOD A): 1 D0  2 D1  3 D2  4 D3  5 GND  6 3V3  7 D4  8 D5  9 D6  10 D7  11 GND  12 3V3\n"
        "J3 (PMOD B): 1 CLK (host out, clock-capable pin)  2 OTR  3 STBY  4/7-10 NC  5/11 GND  6/12 3V3\n"
        "CLK: 25 MHz from the host fabric (AD9280 rated to 32 MSPS). STBY: low = run (R6 strap).",
        20, 205, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#2 scope front end, level L5, 8-bit parallel + clk (dual PMOD)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
