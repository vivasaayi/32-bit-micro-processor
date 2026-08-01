#!/usr/bin/env python3
"""Generate the AXS-024 TFmini-S lidar carrier PMOD module design.

Catalog entry #24 (L3, UART) in boards/sensor-modules/README.md. Carrier for
the Benewake TFmini-S UART lidar. The TFmini-S is a 5 V-powered sensor with
3.3 V UART logic: the carrier takes external 5 V on a screw terminal and
keeps the PMOD strictly 3.3 V.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-024-lidar"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-024 TFmini-S Lidar Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #24 - level L3 (UART, 9-byte frame parsing)",
            "TFmini-S is 5 V powered: external 5 V on J3, GND common with the PMOD",
            "TFmini-S UART logic is 3.3 V: TX/RX connect to the PMOD directly",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("TFmini-S LIDAR CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "UART lesson: 115200-baud stream of 9-byte frames (header 0x59 0x59, distance,\n"
        "signal strength, checksum) - a compact frame-sync + checksum FSM exercise.\n"
        "J2 mates the TFmini-S pigtail (JST GH 4-pin): 1 +5V, 2 RXD (into lidar), 3 TXD\n"
        "(out of lidar), 4 GND. Verify the pigtail wire order against the Benewake manual.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: THE TFmini-S REQUIRES EXTERNAL 5 V ON J3.\n"
        "The PMOD 3V3 rail does NOT power the lidar (it draws ~140 mA at 5 V, peaks ~200 mA).\n"
        "Feed 5 V into J3 pin 1 with its ground on J3 pin 2 - that ground is common with the\n"
        "PMOD ground plane. Never feed 5 V into any PMOD pin.",
        20, 50, 1.4, "5v-warning", True,
    )

    # PMOD Type 3 (UART). TXD/RXD named from the host FPGA's viewpoint.
    sch.pmod_plug("J1", 45.72, 80, {
        1: None,
        2: "TXD",
        3: "RXD",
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

    # TFmini-S pigtail connector, JST GH 4-pin: +5V, RXD, TXD, GND.
    j2x, j2y = 120.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "TFmini-S (JST GH 4P)",
        "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
        "https://www.jst.com/products/crimp-style-connectors-wire-to-board-type/gh-connector/",
        "TFmini-S pigtail: 1 +5V, 2 lidar RXD (host TXD), 3 lidar TXD, 4 GND",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={
            "Manufacturer": "JST",
            "MPN": "SM04B-GHS-TB",
            "PlugIn": "Benewake TFmini-S (5 V supply, 3.3 V UART logic)",
        },
    )
    sch.label("EXT_5V", j2x - 5.08, j2y - 2.54, "j2/5v", 180)
    sch.label("TXD", j2x - 5.08, j2y, "j2/rx", 180)
    sch.label("LIDAR_TX", j2x - 5.08, j2y + 2.54, "j2/tx", 180)
    sch.label("GND", j2x - 5.08, j2y + 5.08, "j2/gnd", 180)

    # External 5 V entry.
    j3x, j3y = 160.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 5V IN",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 5 V for the TFmini-S: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    sch.text("LINE CONDITIONING AND DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 125, "LIDAR_TX", "RXD",
        description="Series protection on the lidar-driven UART TX line (3.3 V logic)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 44, 125, "EXT_5V", "GND",
        description="TFmini-S supply decoupling at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 58, 125, "EXT_5V", "GND",
        description="Bulk reservoir for the lidar transmit-pulse current on the 5 V feed",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 125)
    sch.power_flag("#FLG02", "GND", 104, 125)
    sch.power_flag("#FLG03", "EXT_5V", 118, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 3 UART, HOST VIEWPOINT)\n"
        "1 NC   2 TXD (host out)   3 RXD (host in)   4 NC   5 GND   6 3V3\n"
        "7 NC   8 NC               9 NC              10 NC  11 GND  12 3V3\n"
        "Default 115200 baud 8N1. Lidar power comes from J3 (5 V), never from the PMOD.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#24 TFmini-S lidar carrier, level L3, UART",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
