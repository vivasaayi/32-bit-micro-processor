#!/usr/bin/env python3
"""Generate the AXA-010 CAN bus node PMOD module design.

Catalog entry #10 (L4) in boards/actuator-modules/README.md. Microchip
MCP2542WFD CAN FD transceiver only - deliberately no CAN controller chip:
implementing bit stuffing, CRC and arbitration in fabric is the L4 lesson.
The WFD variant has a VIO pin so RXD/TXD run at the PMOD's 3.3 V while the
transceiver core (VDD) runs from an external 5 V screw terminal.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-010-can"

MCP2542_DATASHEET = "https://ww1.microchip.com/downloads/en/DeviceDoc/MCP2542FD-4FD-2542WFD-4WFD-Data-Sheet-DS20005514C.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2B = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
MKDS3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-010 CAN Bus Node PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #10 - level L4 (CAN controller in fabric)",
            "Transceiver 5 V (VDD) on J2 screw terminal; logic I/O at PMOD 3V3 via VIO",
            "Split termination 2x60.4R + 4.7nF behind solder jumpers, bridged default",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    mcp = sch.use_symbol("Interface_CAN_LIN", "MCP2542WFDxMF")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("CAN BUS NODE (TRANSCEIVER ONLY - CONTROLLER LIVES IN FABRIC)", 20, 20, 2.5, "heading", True)
    sch.text(
        "The L4 showpiece: this module ships NO CAN controller silicon. Bit stuffing, CRC-15,\n"
        "arbitration, ACK slots and error frames are all implemented in FPGA fabric (can_ctrl\n"
        "core) - the transceiver only converts TXD/RXD to the differential pair. MCP2542WFD:\n"
        "CAN FD up to 8 Mbps, VIO pin ties the logic interface to the PMOD 3.3 V rail while\n"
        "VDD (4.5-5.5 V) comes from the J2 screw terminal per the line's external-rail rule.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "STBY POLARITY: HIGH = STANDBY (transmitter off, wake-on-bus receiver only).\n"
        "R2 10k pull-down keeps the node in NORMAL mode until the host says otherwise.\n"
        "TERMINATION: JP1/JP2 bridged = this node terminates (120R split). Cut BOTH to\n"
        "make a stub node - only the two physical ends of a CAN bus may terminate.",
        20, 52, 1.4, "stby-warning", True,
    )

    # PMOD (UART-like host-driven TXD, module-driven RXD).
    sch.pmod_plug("J1", 45.72, 90, {
        1: "STBY",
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

    # MCP2542WFD, DFN-8 (xMF). TXD/RXD/STBY left, CANH/CANL right,
    # VDD/VIO top, VSS (pins 2 + 9 pad) bottom.
    u1x, u1y = 120.0, 90.0
    sch.component(
        mcp, "U1", "MCP2542WFD",
        "Package_DFN_QFN:DFN-8-1EP_3x3mm_P0.65mm_EP1.55x2.4mm",
        MCP2542_DATASHEET,
        "CAN FD transceiver, 8 Mbps, VIO for 3.3 V logic, wake-on-CAN standby",
        [str(pin) for pin in range(1, 10)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP2542WFD-E/MF"},
    )
    sch.label("TXD", u1x - 12.7, u1y - 5.08, "u1/txd", 180)
    sch.label("CAN_RXD", u1x - 12.7, u1y - 2.54, "u1/rxd", 180)
    sch.label("STBY", u1x - 12.7, u1y + 5.08, "u1/stby", 180)
    sch.label("V5_CAN", u1x, u1y - 10.16, "u1/vdd")
    sch.label("3V3", u1x - 2.54, u1y - 10.16, "u1/vio")
    sch.label("GND", u1x, u1y + 10.16, "u1/vss")  # pins 2 + 9 (pad) stacked
    sch.label("CANH", u1x + 12.7, u1y - 2.54, "u1/canh")
    sch.label("CANL", u1x + 12.7, u1y + 2.54, "u1/canl")

    # Transceiver 5 V input.
    j2x, j2y = 175.0, 50.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "5V IN (VDD)", MKDS2,
        "", "Transceiver supply input: 1 V5_CAN (4.5-5.5 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("V5_CAN", j2x - 5.08, j2y, "j2/v5", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Bus terminal.
    j3x, j3y = 175.0, 90.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J3", "CAN BUS (H/L/GND)", MKDS3,
        "", "CAN bus: 1 CANH, 2 CANL, 3 GND reference",
        ["1", "2", "3"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent"},
    )
    sch.label("CANH", j3x - 5.08, j3y - 2.54, "j3/canh", 180)
    sch.label("CANL", j3x - 5.08, j3y, "j3/canl", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    sch.text("SPLIT TERMINATION (JUMPERED), SERIES PROTECTION, DECOUPLING", 20, 120, 2.5, "support-heading", True)
    # Split termination: CANH -JP1- 60.4R -+- 60.4R -JP2- CANL, midpoint 4.7nF to GND.
    jp1x, jp1y = 30.0, 132.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "TERM H", SJ2B, "",
        "Termination enable, CANH leg (bridged = terminated)",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("CANH", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("CANH_T", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 30.0, 140.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "TERM L", SJ2B, "",
        "Termination enable, CANL leg (bridged = terminated)",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("CANL_T", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("CANL", jp2x + 5.08, jp2y, "jp2/b")
    sch.passive(
        "Device:R", "R3", "60.4R 1%", R0603, 52, 145, "CANH_T", "TSPLIT",
        description="Split termination, CANH half (2x60.4R = 120R differential)",
        fields=resistor_fields("RC0603FR-0760R4L"),
    )
    sch.passive(
        "Device:R", "R4", "60.4R 1%", R0603, 66, 145, "TSPLIT", "CANL_T",
        description="Split termination, CANL half",
        fields=resistor_fields("RC0603FR-0760R4L"),
    )
    sch.passive(
        "Device:C", "C1", "4.7nF 50V X7R", C0603, 80, 145, "TSPLIT", "GND",
        description="Split-termination common-mode filter capacitor",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H472KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "100R", R0603, 94, 145, "CAN_RXD", "RXD",
        description="Series protection on the transceiver-driven RXD line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 108, 145, "STBY", "GND",
        description="STBY pull-down: normal mode by default (STBY high = standby)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 122, 145, "V5_CAN", "GND",
        description="VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 136, 145, "3V3", "GND",
        description="VIO decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C4", "10uF 25V X5R", C0805, 150, 145, "V5_CAN", "GND",
        description="VDD bulk reservoir",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )

    sch.power_flag("#FLG01", "3V3", 30, 160)
    sch.power_flag("#FLG02", "GND", 44, 160)
    sch.power_flag("#FLG03", "V5_CAN", 58, 160)

    sch.text(
        "PMOD PIN MAP\n"
        "1 STBY   2 TXD    3 RXD    4 NC     5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC     10 NC    11 GND  12 3V3\n"
        "TXD/STBY host-driven; RXD transceiver-driven via 100R. VIO = 3V3 so all PMOD\n"
        "logic is 3.3 V. The CAN controller (bit stuffing/CRC/arbitration) is YOUR fabric.",
        20, 180, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#10 CAN bus node (MCP2542WFD transceiver), level L4",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
