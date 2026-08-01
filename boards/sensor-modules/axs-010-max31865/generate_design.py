#!/usr/bin/env python3
"""Generate the AXS-010 MAX31865 PT100 RTD front-end PMOD module design.

Catalog entry #10 (L3, SPI) in boards/sensor-modules/README.md: a PT100
resistance-temperature-detector front end supporting 2/3/4-wire sensors.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-010-max31865"

MAX31865_DATASHEET = (
    "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31865.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-010 MAX31865 PT100 RTD Front End PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #10 - level L3 (SPI protocol FSM)",
            "PMOD Type 2A: 1 ~CS, 2 MOSI, 3 MISO, 4 SCK, 7 ~DRDY",
            "PT100 on a 4-pos terminal block; JP3/JP4/JP5 set 2/3/4-wire mode",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    rtd = sch.use_symbol("Sensor_Temperature", "MAX31865xAP")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("MAX31865 PT100 RTD FRONT END", 20, 20, 2.5, "heading", True)
    sch.text(
        "Ratiometric RTD-to-digital converter: a 400R 0.1% reference resistor sets the scale, so the\n"
        "reading is a 15-bit ratio RTD/RREF - a clean fixed-point arithmetic lesson on top of the SPI FSM.\n"
        "Supports 2/3/4-wire PT100 hookups via solder jumpers (default as shipped: 2-wire).",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2A (expanded SPI) with ~DRDY on pin 7.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "DRDY_N",
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # MAX31865xAP (SSOP-20) pin table: 1 ~DRDY (-15.24,15.24), 2 DVDD
    # (-2.54,20.32), 3 VDD (2.54,20.32), 4 BIAS (15.24,15.24), 5 REFIN+
    # (15.24,12.7), 6 REFIN- (15.24,7.62), 7 ISENSOR (15.24,5.08), 8 FORCE+
    # (15.24,0), 9 FORCE2 (15.24,-2.54), 10 RTDIN+ (15.24,-5.08), 11 RTDIN-
    # (15.24,-10.16), 12 FORCE- (15.24,-12.7), 13 GND2 (2.54,-17.78),
    # 14 SDI (-15.24,12.7), 15 SCLK (-15.24,10.16), 16 ~CS (-15.24,7.62),
    # 17 SDO (-15.24,5.08), 18 DGND (-2.54,-17.78), 19 GND1 (hidden, stacked
    # on 13), 20 N.C. (hidden no_connect type).
    u1x, u1y = 120.0, 72.0
    sch.component(
        rtd, "U1", "MAX31865",
        "Package_SO:SSOP-20_5.3x7.2mm_P0.65mm", MAX31865_DATASHEET,
        "RTD-to-digital converter, 15-bit ratiometric, 2/3/4-wire PT100/PT1000",
        [str(pin) for pin in range(1, 21)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "MAX31865AAP+"},
    )
    # Digital side (left).
    sch.label("RTD_DRDY_N", u1x - 15.24, u1y - 15.24, "u1/drdy", 180)
    sch.label("MOSI", u1x - 15.24, u1y - 12.7, "u1/sdi", 180)
    sch.label("SCK", u1x - 15.24, u1y - 10.16, "u1/sclk", 180)
    sch.label("CS_N", u1x - 15.24, u1y - 7.62, "u1/cs", 180)
    sch.label("RTD_SDO", u1x - 15.24, u1y - 5.08, "u1/sdo", 180)
    # Supplies.
    sch.label("3V3", u1x - 2.54, u1y - 20.32, "u1/dvdd")
    sch.label("3V3", u1x + 2.54, u1y - 20.32, "u1/vdd")
    sch.label("GND", u1x + 2.54, u1y + 17.78, "u1/gnd2")  # also hidden GND1 (19)
    sch.label("GND", u1x - 2.54, u1y + 17.78, "u1/dgnd")
    # Analog front end (right). Datasheet: REFIN+ ties to BIAS; RREF between
    # REFIN+ and REFIN-; ISENSOR ties to REFIN- (low side of RREF).
    sch.label("VBIAS", u1x + 15.24, u1y - 15.24, "u1/bias")
    sch.label("VBIAS", u1x + 15.24, u1y - 12.7, "u1/refin-p")
    sch.label("REFIN_N", u1x + 15.24, u1y - 7.62, "u1/refin-n")
    sch.label("REFIN_N", u1x + 15.24, u1y - 5.08, "u1/isensor")
    sch.label("FORCE_P", u1x + 15.24, u1y, "u1/force-p")
    sch.label("FORCE2", u1x + 15.24, u1y + 2.54, "u1/force2")
    sch.label("RTDIN_P", u1x + 15.24, u1y + 5.08, "u1/rtdin-p")
    sch.label("RTDIN_N", u1x + 15.24, u1y + 10.16, "u1/rtdin-n")
    sch.label("FORCE_N", u1x + 15.24, u1y + 12.7, "u1/force-n")

    # RTD terminal block: 4-wire capable, FORCE+/SENSE+/SENSE-/FORCE-.
    j2x, j2y = 170.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "PT100 RTD",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal",
        "", "RTD terminal: 1 FORCE+, 2 SENSE+ (RTDIN+), 3 SENSE- (RTDIN-), 4 FORCE-",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "MKDS 1,5/4-5,08 (1715048)"},
    )
    sch.label("FORCE_P", j2x - 5.08, j2y - 2.54, "j2/1", 180)
    sch.label("RTDIN_P", j2x - 5.08, j2y, "j2/2", 180)
    sch.label("RTDIN_N", j2x - 5.08, j2y + 2.54, "j2/3", 180)
    sch.label("FORCE_N", j2x - 5.08, j2y + 5.08, "j2/4", 180)

    sch.text("REFERENCE, FILTERS, WIRING JUMPERS, DECOUPLING", 20, 105, 2.5, "support-heading", True)

    # Reference resistor: 400R 0.1% for PT100 full scale (datasheet topology:
    # RREF between REFIN+ and REFIN-).
    sch.passive(
        "Device:R", "R1", "400R 0.1%", R0805, 30, 120, "VBIAS", "REFIN_N",
        description="RTD reference resistor, 400R 0.1% 25ppm (PT100 range)",
        fields={
            "Manufacturer": "Panasonic",
            "MPN": "TBD: confirm ERA-6AEB4000V (400R 0.1% 0805)",
            "Datasheet": "https://industrial.panasonic.com/ww/products/pt/precision-chip-r",
        },
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 120, "RTD_SDO", "MISO",
        description="Series protection on the sensor-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 58, 120, "RTD_DRDY_N", "DRDY_N",
        description="Series protection on the sensor-driven ~DRDY line (push-pull)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 72, 120, "3V3", "CS_N",
        description="~CS idle pull-up so the SPI port stays deselected until the host drives it",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 120, "3V3", "GND",
        description="U1 VDD (analog supply) decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 100, 120, "3V3", "GND",
        description="U1 DVDD (digital supply) decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 114, 120, "RTDIN_P", "RTDIN_N",
        description="Differential filter across the RTD sense inputs (datasheet typical application)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C4", "10nF 50V C0G", C0603, 128, 120, "FORCE_P", "FORCE_N",
        description="Filter across the RTD force leads",
        fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D"},
    )

    # Wiring-mode jumpers. Default as shipped = 2-wire (both bridged, JP5 1-2):
    #   2-wire: JP3 + JP4 bridged, RTD across terminals 2-3 (or 1-4).
    #   3-wire: JP3 bridged, JP4 CUT, JP5 moved to 2-3 (FORCE2 = FORCE+);
    #           leads on terminals 1(+force), 2(+sense), 3(-).
    #   4-wire: JP3 + JP4 CUT, JP5 1-2 (FORCE2 = GND); all four terminals.
    jp3x, jp3y = 150.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP3", "2/3-WIRE +", SJ2, "",
        "Bridges FORCE+ to RTDIN+ for 2/3-wire RTDs; cut for true 4-wire sensing",
        ["1", "2"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("FORCE_P", jp3x - 5.08, jp3y, "jp3/a", 180)
    sch.label("RTDIN_P", jp3x + 5.08, jp3y, "jp3/b")

    jp4x, jp4y = 150.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP4", "2-WIRE -", SJ2, "",
        "Bridges RTDIN- to FORCE- for 2-wire RTDs; cut for 3-wire and 4-wire sensing",
        ["1", "2"], jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("RTDIN_N", jp4x - 5.08, jp4y, "jp4/a", 180)
    sch.label("FORCE_N", jp4x + 5.08, jp4y, "jp4/b")

    jp5x, jp5y = 150.0, 135.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP5", "FORCE2 SEL", SJ3, "",
        "FORCE2 per datasheet: 1-2 GND for 2/4-wire (default), 2-3 FORCE+ for 3-wire",
        ["1", "2", "3"], jp5x, jp5y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp5x - 5.08, jp5y, "jp5/gnd", 180)
    sch.label("FORCE_P", jp5x + 5.08, jp5y, "jp5/force-p")
    sch.label("FORCE2", jp5x, jp5y + 3.81, "jp5/common")

    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS    2 MOSI   3 MISO   4 SCK    5 GND   6 3V3\n"
        "7 ~DRDY  8 NC     9 NC     10 NC    11 GND  12 3V3\n"
        "SPI modes 1/3, max 5 MHz. ~DRDY is push-pull (passes R3 only, no pull-up needed).",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "RTD WIRING (J2: 1 F+, 2 S+, 3 S-, 4 F-)\n"
        "- 2-wire (default): JP3 + JP4 bridged, JP5 1-2. RTD across terminals 2-3.\n"
        "- 3-wire: JP3 bridged, cut JP4, move JP5 to 2-3. Leads on 1, 2, 3.\n"
        "- 4-wire: cut JP3 + JP4, JP5 1-2. All four terminals used.\n"
        "Current path: BIAS > RREF(R1) > ISENSOR > FORCE+ > RTD > FORCE- (datasheet SSOP topology).",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#10 MAX31865 PT100 RTD, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
