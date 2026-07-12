#!/usr/bin/env python3
"""Generate the AXS-033 build-your-own sigma-delta ADC lab PMOD module design.

Catalog entry #33 (L4): a TLV3501 fast comparator plus an RC integrator close
a first-order sigma-delta modulator loop through the FPGA - the flip-flop and
the decimator live in fabric.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-033-sigma-delta"

TLV3501_DATASHEET = "https://www.ti.com/lit/ds/symlink/tlv3501.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-033 Sigma-Delta ADC Lab PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #33 - level L4 (build-your-own ADC)",
            "TLV3501 comparator + RC integrator; the modulator loop closes in fabric",
            "SD_CMP is the 1-bit stream out, SD_FB is the host-driven feedback bit",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    cmp_ = sch.use_symbol("Comparator", "TLV3501AIDBV")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x03")

    sch.text("BUILD-YOUR-OWN SIGMA-DELTA ADC", 20, 20, 2.5, "heading", True)
    sch.text(
        "First-order sigma-delta modulator with the loop closed through the FPGA: the comparator\n"
        "output (SD_CMP) is registered in fabric each clock; the registered bit drives SD_FB back\n"
        "into the R2/C1 integrator. The flip-flop is the quantizer memory, R2/C1 the integrator,\n"
        "and a CIC decimator in fabric turns the 1-bit stream into samples. R3/C2 are DNP pads for\n"
        "experimenting with the integrator time constant.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO): pin 1 module-driven comparator bit, pin 2
    # host-driven feedback bit.
    sch.pmod_plug("J1", 45.72, 75, {
        1: "SD_CMP",
        2: "SD_FB",
        3: None,
        4: None,
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Analog input header.
    j2x, j2y = 90.0, 75.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "ANALOG IN",
        "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "",
        "Analog input header: AIN, GND, 3V3 (input range 0..3V3)",
        ["1", "2", "3"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x3 pin header 2.54 mm"},
    )
    sch.label("AIN", j2x - 5.08, j2y - 2.54, "j2/ain", 180)
    sch.label("GND", j2x - 5.08, j2y, "j2/gnd", 180)
    sch.label("3V3", j2x - 5.08, j2y + 2.54, "j2/3v3", 180)

    # TLV3501: +in = analog input through R1, -in = the RC integrator node.
    u1x, u1y = 150.0, 75.0
    sch.component(
        cmp_, "U1", "TLV3501",
        "Package_TO_SOT_SMD:SOT-23-6", TLV3501_DATASHEET,
        "4.5 ns rail-to-rail comparator, push-pull output",
        [str(pin) for pin in range(1, 7)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "TLV3501AIDBVR"},
    )
    sch.label("SD_INT", u1x - 7.62, u1y + 2.54, "u1/inm", 180)
    sch.label("GND", u1x - 2.54, u1y + 7.62, "u1/v-")
    sch.label("CMP_INP", u1x - 7.62, u1y - 2.54, "u1/inp", 180)
    sch.label("3V3", u1x - 2.54, u1y - 7.62, "u1/v+")
    sch.label("CMP_OUT", u1x + 7.62, u1y, "u1/out")
    # SHDN is an active-HIGH shutdown (within 0.9 V of V+ disables): tie to
    # GND for normal operation.
    sch.label("GND", u1x, u1y + 7.62, "u1/shdn")

    sch.text("INTEGRATOR, INPUT, AND DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 125, "AIN", "CMP_INP",
        description="Analog input series resistor into the comparator +in",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 125, "SD_FB", "SD_INT",
        description="Feedback resistor of the RC integrator (primary option)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "10nF 50V C0G", C0603, 58, 125, "SD_INT", "GND",
        description="Integrator capacitor (primary option)",
        fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D"},
    )
    sch.passive(
        "Device:R", "R3", "4.7k DNP", R0603, 72, 125, "SD_FB", "SD_INT",
        description="DNP: alternative integrator resistor for time-constant experiments",
        dnp=True, fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:C", "C2", "22nF DNP C0G", C0603, 86, 125, "SD_INT", "GND",
        description="DNP: alternative integrator capacitor for time-constant experiments",
        dnp=True, fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H223JA01D"},
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 100, 125, "CMP_OUT", "SD_CMP",
        description="Series protection on the module-driven comparator output",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 114, 125, "3V3", "GND",
        description="Comparator supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 125)
    sch.power_flag("#FLG02", "GND", 146, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, CUSTOM)\n"
        "1 SD_CMP (module out)   2 SD_FB (host out)   3 NC   4 NC    5 GND   6 3V3\n"
        "7 NC                    8 NC                 9 NC   10 NC   11 GND  12 3V3\n"
        "Fabric loop: SD_FB <= SD_CMP registered at Fclk. Decimate with a CIC; OSR sets ENOB.\n"
        "R2C1 = 100 us; keep Fclk >> 1/(R2C1) so the integrator ripple stays small.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#33 sigma-delta ADC lab, level L4, mixed-signal",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
