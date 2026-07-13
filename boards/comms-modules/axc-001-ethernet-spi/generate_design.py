#!/usr/bin/env python3
"""Generate the AXC-001 W5500 SPI Ethernet PMOD module design.

Catalog entry #1 (L3, SPI + INT) in boards/comms-modules/README.md. W5500
offloaded TCP/IP controller + Hanrun HR911105A integrated-magnetics RJ45.
Analog network copied from the WIZnet "W5500-Ref-RJ45WithMag" reference
schematic (49.9R line pull-ups, 10R+22nF TX center tap, 49.9R+6.8nF RX AC
terminations, 10nF RX center-tap cap, 12.4k 1% EXRES1 bias).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-001-ethernet-spi"

W5500_DATASHEET = "https://docs.wiznet.io/img/products/w5500/W5500_ds_v110e.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def cap_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Murata", "MPN": mpn}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXC-001 W5500 SPI Ethernet PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #1 - level L3 (SPI, offloaded TCP/IP)",
            "PMOD Type 2A: 1 ~CS, 2 MOSI, 3 MISO, 4 SCK, 7 ~INT, 8 ~RST",
            "Analog front end per WIZnet W5500-Ref-RJ45WithMag reference schematic",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    w5500 = sch.use_symbol("Interface_Ethernet", "W5500")
    jack = sch.use_symbol("Connector", "RJ45_Hanrun_HR911105A_Horizontal")
    sch.use_symbol("Device", "Crystal_GND24")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "FerriteBead")

    sch.text("W5500 SPI ETHERNET (OFFLOADED TCP/IP)", 20, 18, 2.5, "heading", True)
    sch.text(
        "WIZnet W5500: hardwired TCP/IP + MAC + PHY behind a plain SPI slave - a working web\n"
        "server in a weekend. Paired lesson: AXC-002 (LAN8720A) rebuilds the MAC in fabric with\n"
        "the same upper-layer HDL/AruviOS interfaces. SPI mode 0/3, up to 33 MHz (80 MHz burst).\n"
        "~INT is open-drain, pulled up on-module, and reaches PMOD pin 7 per the platform rule.",
        20, 30, 1.25, "heading-note",
    )

    # --- PMOD plug (Type 2A) -------------------------------------------------
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "INT_N",
        8: "RST_N",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # --- W5500 ---------------------------------------------------------------
    u1x, u1y = 140.0, 80.0
    sch.component(
        w5500, "U1", "W5500", "Package_QFP:LQFP-48_7x7mm_P0.5mm",
        W5500_DATASHEET,
        "Hardwired TCP/IP embedded Ethernet controller, SPI, 8 sockets",
        [str(pin) for pin in range(1, 49)], u1x, u1y,
        fields={"Manufacturer": "WIZnet", "MPN": "W5500"},
    )

    def upin(net: str, px: float, py: float, name: str) -> None:
        sch.label(net, u1x + px, u1y - py, name, 180 if px < 0 else 0)

    # SPI / control (left).
    upin("CS_N", -15.24, 25.4, "u1/scs")
    upin("SCK", -15.24, 22.86, "u1/sclk")
    upin("W5500_MISO", -15.24, 20.32, "u1/miso")
    upin("MOSI", -15.24, 17.78, "u1/mosi")
    upin("W5500_INT_N", -15.24, 15.24, "u1/int")
    upin("RST_N", -15.24, 12.7, "u1/rst")
    # PMODE straps left open: internal pull-ups give PMODE=111 (all capable,
    # auto-negotiation enabled) exactly as the WIZnet reference schematic does.
    sch.no_connect(u1x - 15.24, u1y - 7.62, "u1/pmode0")
    sch.no_connect(u1x - 15.24, u1y - 5.08, "u1/pmode1")
    sch.no_connect(u1x - 15.24, u1y - 2.54, "u1/pmode2")
    upin("XI", -15.24, -2.54, "u1/xi")
    upin("XO", -15.24, -5.08, "u1/xo")
    # RSVD pins 38-42 and 23: "must be tied to GND" per W5500 datasheet.
    upin("GND", -15.24, -10.16, "u1/rsvd38")
    upin("GND", -15.24, -12.7, "u1/rsvd39")
    upin("GND", -15.24, -15.24, "u1/rsvd40")
    upin("GND", -15.24, -17.78, "u1/rsvd41")
    upin("GND", -15.24, -20.32, "u1/rsvd42")
    upin("GND", -15.24, -25.4, "u1/rsvd23")
    # Supplies (stacked pins share one connection point each).
    upin("3V3", -2.54, 30.48, "u1/vdd")
    upin("GND", -2.54, -30.48, "u1/gnd")
    upin("3V3A", 2.54, 30.48, "u1/avdd")
    upin("GND", 2.54, -30.48, "u1/agnd")
    # MDI + analog service pins (right).
    upin("TXN", 15.24, 25.4, "u1/txn")
    upin("TXP", 15.24, 22.86, "u1/txp")
    upin("RXN", 15.24, 17.78, "u1/rxn")
    upin("RXP", 15.24, 15.24, "u1/rxp")
    sch.no_connect(u1x + 15.24, u1y + 5.08, "u1/spdled")
    upin("LINK_LED_N", 15.24, -7.62, "u1/linkled")
    sch.no_connect(u1x + 15.24, u1y + 10.16, "u1/dupled")
    upin("ACT_LED_N", 15.24, -12.7, "u1/actled")
    upin("EXRES1", 15.24, -17.78, "u1/exres1")
    # VBG: bandgap monitor, "must be left floating" per datasheet.
    sch.no_connect(u1x + 15.24, u1y + 20.32, "u1/vbg")
    upin("TOCAP", 15.24, -22.86, "u1/tocap")
    upin("V1V2", 15.24, -25.4, "u1/1v2o")

    # --- MagJack ---------------------------------------------------------------
    j2x, j2y = 230.0, 70.0
    sch.component(
        jack, "J2", "HR911105A", "Connector_RJ:RJ45_Hanrun_HR911105A_Horizontal",
        "https://www.lcsc.com/datasheet/C12074.pdf",
        "RJ45 MagJack, integrated 10/100 magnetics + green/yellow LEDs",
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "SH"],
        j2x, j2y,
        fields={"Manufacturer": "Hanrun", "MPN": "HR911105A"},
    )
    sch.label("TXP", j2x - 20.32, j2y - 7.62, "j2/tdp", 180)
    sch.label("TCT", j2x - 20.32, j2y - 5.08, "j2/tct", 180)
    sch.label("TXN", j2x - 20.32, j2y - 2.54, "j2/tdn", 180)
    sch.label("RXP", j2x - 20.32, j2y, "j2/rdp", 180)
    sch.label("RCT", j2x - 20.32, j2y + 2.54, "j2/rct", 180)
    sch.label("RXN", j2x - 20.32, j2y + 5.08, "j2/rdn", 180)
    # Pin 8 = chassis ground of the internal Bob Smith network ("connect CHS
    # GND to PCB ground" per the HR911105A datasheet); SH = shell.
    sch.label("GND", j2x + 10.16, j2y + 10.16, "j2/chs")
    sch.label("GND", j2x + 15.24, j2y + 10.16, "j2/sh")
    # LEDs (HR911105A datasheet: green anode 9 / cathode 10, yellow anode 12 /
    # cathode 11). Anodes feed from 3V3 via 330R; W5500 LED outputs sink.
    sch.label("LINK_LED_A", j2x + 22.86, j2y + 2.54, "j2/grn-a")
    sch.label("LINK_LED_N", j2x + 22.86, j2y + 5.08, "j2/grn-k")
    sch.label("ACT_LED_A", j2x + 22.86, j2y - 7.62, "j2/ylw-a")
    sch.label("ACT_LED_N", j2x + 22.86, j2y - 5.08, "j2/ylw-k")

    # --- 25 MHz crystal --------------------------------------------------------
    y1x, y1y = 120.0, 135.0
    sch.component(
        "Device:Crystal_GND24", "Y1", "25MHz 12pF",
        "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "",
        "25 MHz crystal, CL = 12 pF, 3.2x2.5 mm 4-pad",
        ["1", "2", "3", "4"], y1x, y1y,
        fields={"Manufacturer": "Abracon", "MPN": "TBD: ABM8-25.000MHZ class, CL=12pF"},
    )
    sch.label("XI", y1x - 3.81, y1y, "y1/xi", 180)
    sch.label("XO", y1x + 3.81, y1y, "y1/xo")
    sch.label("GND", y1x, y1y + 5.08, "y1/gnd")

    sch.text("TERMINATION, BIAS, AND CLOCK", 20, 105, 2.5, "term-heading", True)
    sch.text(
        "Crystal load caps: C = 2 x (CL - Cstray) = 2 x (12 pF - 3 pF) = 18 pF each,\n"
        "matching the 18 pF used in the WIZnet reference with a 25 MHz CL=12 pF crystal.\n"
        "EXRES1: exact-value 12.4k 1% bias resistor to GND required by the datasheet.",
        150, 110, 1.15, "xtal-note",
    )

    sch.passive(
        "Device:C", "C1", "18pF 50V C0G", C0603, 30, 120, "XI", "GND",
        description="Crystal load cap (2x(CL-Cstray), CL=12pF, Cstray~3pF)",
        fields=cap_fields("GRM1885C1H180JA01D"),
    )
    sch.passive(
        "Device:C", "C2", "18pF 50V C0G", C0603, 42, 120, "XO", "GND",
        description="Crystal load cap",
        fields=cap_fields("GRM1885C1H180JA01D"),
    )
    sch.passive(
        "Device:R", "R7", "1M", R0603, 54, 120, "XI", "XO",
        description="Crystal feedback bias resistor (per WIZnet reference)",
        fields=resistor_fields("RC0603FR-071ML"),
    )
    sch.passive(
        "Device:R", "R6", "12.4k 1%", R0603, 66, 120, "EXRES1", "GND",
        description="EXRES1 bias: exact 12.4k 1% to GND required by the W5500 datasheet",
        fields=resistor_fields("RC0603FR-0712K4L"),
    )
    # TX pair: current-mode driver needs 49.9R pull-ups to 3V3A; center tap
    # feeds from 3V3A through 10R with 22nF decoupling (reference values).
    sch.passive(
        "Device:R", "R1", "49.9R 1%", R0603, 82, 120, "3V3A", "TXP",
        description="TX+ line pull-up (WIZnet reference termination)",
        fields=resistor_fields("RC0603FR-0749R9L"),
    )
    sch.passive(
        "Device:R", "R2", "49.9R 1%", R0603, 94, 120, "3V3A", "TXN",
        description="TX- line pull-up",
        fields=resistor_fields("RC0603FR-0749R9L"),
    )
    sch.passive(
        "Device:R", "R3", "10R 1%", R0603, 106, 120, "3V3A", "TCT",
        description="TX center-tap feed from 3V3A (reference: 10R + 22nF)",
        fields=resistor_fields("RC0603FR-0710RL"),
    )
    sch.passive(
        "Device:C", "C3", "22nF 50V X7R", C0603, 118, 120, "TCT", "GND",
        description="TX center-tap decoupling",
        fields=cap_fields("GRM188R71H223KA01D"),
    )
    # RX pair: 49.9R + 6.8nF AC termination per line; RX center tap to GND
    # through 10nF (reference values for the integrated-MagJack design).
    sch.passive(
        "Device:R", "R4", "49.9R 1%", R0603, 130, 120, "RXP", "RXP_T",
        description="RX+ AC termination series element",
        fields=resistor_fields("RC0603FR-0749R9L"),
    )
    sch.passive(
        "Device:C", "C4", "6.8nF 50V X7R", C0603, 142, 120, "RXP_T", "GND",
        description="RX+ AC termination cap",
        fields=cap_fields("GRM188R71H682KA01D"),
    )
    sch.passive(
        "Device:R", "R5", "49.9R 1%", R0603, 154, 120, "RXN", "RXN_T",
        description="RX- AC termination series element",
        fields=resistor_fields("RC0603FR-0749R9L"),
    )
    sch.passive(
        "Device:C", "C5", "6.8nF 50V X7R", C0603, 166, 120, "RXN_T", "GND",
        description="RX- AC termination cap",
        fields=cap_fields("GRM188R71H682KA01D"),
    )
    sch.passive(
        "Device:C", "C6", "10nF 50V X7R", C0603, 178, 120, "RCT", "GND",
        description="RX center-tap decoupling",
        fields=cap_fields("GRM188R71H103KA01D"),
    )
    sch.passive(
        "Device:C", "C7", "4.7uF 10V X5R", C0603, 190, 120, "TOCAP", "GND",
        description="Internal 1.2V regulator TOCAP cap (4.7uF per datasheet)",
        fields=cap_fields("GRM188R61A475KE15D"),
    )
    sch.passive(
        "Device:C", "C8", "10nF 50V X7R", C0603, 202, 120, "V1V2", "GND",
        description="1V2OUT cap (10nF per datasheet)",
        fields=cap_fields("GRM188R71H103KA01D"),
    )

    sch.text("HOST LINES, LEDS, AND DECOUPLING", 20, 140, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R12", "100R", R0603, 30, 155, "W5500_MISO", "MISO",
        description="Series protection on the module-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R13", "100R", R0603, 42, 155, "W5500_INT_N", "INT_N",
        description="Series protection on the module-driven ~INT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R10", "10k", R0603, 54, 155, "3V3", "W5500_INT_N",
        description="~INT pull-up (open-drain output, pulled up on-module per line rule)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R11", "10k", R0603, 66, 155, "3V3", "RST_N",
        description="~RST idle pull-up so an unconfigured host cannot hold the part in reset",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R8", "330R", R0603, 78, 155, "3V3", "LINK_LED_A",
        description="Green (link) LED current limit",
        fields=resistor_fields("RC0603FR-07330RL"),
    )
    sch.passive(
        "Device:R", "R9", "330R", R0603, 90, 155, "3V3", "ACT_LED_A",
        description="Yellow (activity) LED current limit",
        fields=resistor_fields("RC0603FR-07330RL"),
    )
    # Ferrite bead splits the digital rail from the analog bank (reference:
    # 120R@100MHz 0603 bead between 3V3D and 3V3A).
    fbx, fby = 102.0, 155.0
    sch.component(
        "Device:FerriteBead", "FB1", "120R@100MHz",
        "Inductor_SMD:L_0603_1608Metric", "",
        "3V3 -> 3V3A analog-rail isolation bead (reference: HH-1M1608-121JT class)",
        ["1", "2"], fbx, fby,
        fields={"Manufacturer": "Murata", "MPN": "BLM18AG121SN1D"},
    )
    sch.label("3V3", fbx, fby - 3.81, "fb1/top")
    sch.label("3V3A", fbx, fby + 3.81, "fb1/bottom")

    for index, (net, x) in enumerate([
        ("3V3A", 114), ("3V3A", 126), ("3V3A", 138), ("3V3A", 150), ("3V3", 162),
    ]):
        sch.passive(
            "Device:C", f"C{9 + index}", "100nF 16V X7R", C0603, x, 155, net, "GND",
            description=f"{net} decoupling",
            fields=cap_fields("GRM188R71C104KA01D"),
        )
    sch.passive(
        "Device:C", "C14", "10uF 10V X5R", C0805, 174, 155, "3V3", "GND",
        description="Digital rail bulk",
        fields=cap_fields("GRM21BR61A106KE19L"),
    )
    sch.passive(
        "Device:C", "C15", "10uF 10V X5R", C0805, 186, 155, "3V3A", "GND",
        description="Analog rail bulk",
        fields=cap_fields("GRM21BR61A106KE19L"),
    )

    sch.power_flag("#FLG01", "3V3", 204, 155)
    sch.power_flag("#FLG02", "GND", 216, 155)
    sch.power_flag("#FLG03", "3V3A", 228, 155)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS    2 MOSI   3 MISO   4 SCK    5 GND   6 3V3\n"
        "7 ~INT   8 ~RST   9 NC     10 NC    11 GND  12 3V3\n"
        "SPI mode 0 or 3. ~INT open-drain, 10k pull-up on-module. ~RST 10k pull-up.",
        20, 175, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES / NOTES\n"
        "- RSVD pins 23, 38-42 tied to GND; VBG left floating; PMODE straps left open\n"
        "  (internal pull-ups = 111 all-capable auto-negotiation) - all per the W5500 datasheet.\n"
        "- HR911105A pin 8 (Bob Smith chassis return) and shell tied to module GND; the WIZnet\n"
        "  reference's 1nF/2kV chassis split is a layout decision deferred to the PCB.\n"
        "- Keep the jack and analog termination away from the PMOD edge; >25 mil edge clearance.",
        20, 195, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#1 W5500 SPI Ethernet, level L3, SPI + INT",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
