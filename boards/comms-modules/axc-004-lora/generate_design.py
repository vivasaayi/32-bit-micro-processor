#!/usr/bin/env python3
"""Generate the AXC-004 RFM95W LoRa radio PMOD module design.

Catalog entry #4 (L3, SPI + DIO IRQs) in boards/comms-modules/README.md.
RFM95W (SX1276, 915 MHz band; fit RFM95W-868S2 for EU). The stock symbol
ships without a default footprint - RF_Module:HOPERF_RFM9XW_SMD is assigned
explicitly here, as documented in the line README.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-004-lora"

RFM95_DATASHEET = "https://www.hoperf.com/data/upload/portal/20190801/RFM95W-V2.0.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXC-004 RFM95W LoRa Radio PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #4 - level L3 (SPI + DIO interrupts)",
            "PMOD Type 2A: 1 ~CS, 2 MOSI, 3 MISO, 4 SCK, 7 DIO0, 8 ~RST, 9 DIO1",
            "Antenna: JP1 1-2 u.FL (default) / 2-3 wire solder pad; RF keep-out rules",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    rfm = sch.use_symbol("RF_Module", "RFM95W-915S2")
    sch.use_symbol("Connector", "Conn_Coaxial")
    sch.use_symbol("Connector_Generic", "Conn_01x01")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("RFM95W LoRa RADIO (SX1276, 915 MHz)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Months-on-a-charge field links: LoRa spreading factors trade bitrate for km of range.\n"
        "SPI mode 0, <= 10 MHz. DIO0 fires on TX-done/RX-done, DIO1 on RX-timeout - both reach\n"
        "PMOD pins per the platform interrupt rule. Pair with a sensor module + battery board.\n"
        "US 915 MHz variant; fit the RFM95W-868S2 for the EU band (same footprint).",
        20, 30, 1.25, "heading-note",
    )

    # --- PMOD (Type 2A) ---------------------------------------------------------
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "DIO0",
        8: "RST_N",
        9: "DIO1",
        10: None,
        11: "GND",
        12: "3V3",
    })

    # --- radio -------------------------------------------------------------------
    u1x, u1y = 130.0, 70.0
    sch.component(
        rfm, "U1", "RFM95W-915S2", "RF_Module:HOPERF_RFM9XW_SMD",
        RFM95_DATASHEET,
        "LoRa transceiver module, SX1276, 915 MHz, SPI (footprint assigned: symbol has no default)",
        [str(pin) for pin in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "HopeRF", "MPN": "RFM95W-915S2"},
    )

    def upin(net: str, px: float, py: float, name: str) -> None:
        sch.label(net, u1x + px, u1y - py, name, 180 if px < 0 else 0)

    upin("SCK", -12.7, 7.62, "u1/sck")
    upin("MOSI", -12.7, 5.08, "u1/mosi")
    upin("LORA_MISO", -12.7, 2.54, "u1/miso")
    upin("CS_N", -12.7, 0.0, "u1/nss")
    upin("RST_N", -12.7, -5.08, "u1/reset")
    upin("GND", -2.54, -15.24, "u1/gnd1")
    upin("3V3", 0.0, 12.7, "u1/3v3")
    upin("GND", 0.0, -15.24, "u1/gnd8")
    upin("GND", 2.54, -15.24, "u1/gnd10")
    upin("ANT", 12.7, 7.62, "u1/ant")
    sch.no_connect(u1x + 12.7, u1y - 2.54, "u1/dio5")
    sch.no_connect(u1x + 12.7, u1y, "u1/dio4")
    sch.no_connect(u1x + 12.7, u1y + 2.54, "u1/dio3")
    sch.no_connect(u1x + 12.7, u1y + 5.08, "u1/dio2")
    upin("LORA_DIO1", 12.7, -7.62, "u1/dio1")
    upin("LORA_DIO0", 12.7, -10.16, "u1/dio0")

    # --- antenna path --------------------------------------------------------------
    jp1x, jp1y = 175.0, 60.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "ANT: uFL/PAD", SJ3, "",
        "Antenna route: 1-2 (default) u.FL J2; 2-3 wire solder pad J3",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("ANT_UFL", jp1x - 5.08, jp1y, "jp1/ufl", 180)
    sch.label("ANT_PAD", jp1x + 5.08, jp1y, "jp1/pad")
    sch.label("ANT", jp1x, jp1y + 3.81, "jp1/common")

    j2x, j2y = 205.0, 60.0
    sch.component(
        "Connector:Conn_Coaxial", "J2", "u.FL",
        "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
        "https://www.hirose.com/product/series/U.FL",
        "u.FL RF receptacle for a 915 MHz whip/patch antenna",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Hirose", "MPN": "U.FL-R-SMT-1(10)"},
    )
    sch.label("ANT_UFL", j2x - 5.08, j2y, "j2/in", 180)
    sch.label("GND", j2x, j2y + 5.08, "j2/ext")

    j3x, j3y = 230.0, 60.0
    sch.component(
        "Connector_Generic:Conn_01x01", "J3", "ANT WIRE PAD",
        "Connector_Wire:SolderWire-0.127sqmm_1x01_D0.48mm_OD1mm", "",
        "Quarter-wave wire antenna pad (~78 mm at 915 MHz)",
        ["1"], j3x, j3y,
        fields={"Manufacturer": "n/a", "MPN": "wire antenna solder pad"},
    )
    sch.label("ANT_PAD", j3x - 5.08, j3y, "j3/pad", 180)

    # --- support ---------------------------------------------------------------------
    sch.text("LINE CONDITIONING AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    series = [
        ("R1", 30, "LORA_MISO", "MISO", "MISO"),
        ("R2", 44, "LORA_DIO0", "DIO0", "DIO0 (TX/RX done IRQ)"),
        ("R3", 58, "LORA_DIO1", "DIO1", "DIO1 (RX timeout IRQ)"),
    ]
    for ref, x, top, bottom, what in series:
        sch.passive(
            "Device:R", ref, "100R", R0603, x, 120, top, bottom,
            description=f"Series protection on the module-driven {what} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 72, 120, "3V3", "RST_N",
        description="~RST idle pull-up (SX1276 POR completes with the pin released)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 120, "3V3", "GND",
        description="Module HF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 100, 120, "3V3", "GND",
        description="TX burst bulk (PA draws ~120 mA at +20 dBm)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 118, 120)
    sch.power_flag("#FLG02", "GND", 132, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS   2 MOSI   3 MISO   4 SCK    5 GND   6 3V3\n"
        "7 DIO0  8 ~RST   9 DIO1   10 NC    11 GND  12 3V3\n"
        "RF KEEP-OUT: no ground pour or copper under the RFM95W antenna pin / feed line;\n"
        "antenna side faces away from the PMOD plug per the line rules. 50R feed to J2/J3.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#4 RFM95W LoRa, level L3, SPI + DIO IRQs",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
