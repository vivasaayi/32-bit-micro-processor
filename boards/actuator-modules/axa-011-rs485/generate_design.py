#!/usr/bin/env python3
"""Generate the AXA-011 RS-485 node PMOD module design.

Catalog entry #11 (L3) in boards/actuator-modules/README.md. MAX3485: 3.3 V
half-duplex RS-485 transceiver, up to 10 Mbps. UART framing plus DE turnaround
timing in fabric; termination and failsafe bias sit behind solder jumpers so
one board design serves any position on a multi-drop bus.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

import re

import sensor_module_lib
from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-011-rs485"
MAX3485_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX3483-MAX3491.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2B = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ2O = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
MKDS3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-011 RS-485 Node PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #11 - level L3 (half-duplex UART + DE turnaround)",
            "MAX3485 3.3 V transceiver; JP1 bridged = DE drives ~RE (auto half-duplex)",
            "120R termination (JP3) and 390R failsafe bias (JP4/JP5) open by default",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    max3485 = sch.use_symbol("Interface_UART", "MAX3485")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_2_Open")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("RS-485 NODE (HALF-DUPLEX MULTI-DROP)", 20, 20, 2.5, "heading", True)
    sch.text(
        "The pragmatic robot bus: UART framing in fabric plus one new skill - driver-enable\n"
        "turnaround. The fabric asserts DE for exactly the frame it transmits and releases the\n"
        "bus before the reply (count bit times; scope the dead time). JP1 (bridged, default)\n"
        "ties ~RE to DE so the receiver mutes while transmitting - no local echo. Cut JP1 and\n"
        "bridge JP2 to control ~RE from PMOD 4 instead (local echo = cheap self-test).",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "MULTI-DROP RULES: terminate (JP3) at THE TWO BUS ENDS ONLY. Failsafe bias\n"
        "(JP4/JP5, 390R) at EXACTLY ONE node per bus - it holds A-B > +200 mV while every\n"
        "driver idles, so receivers do not chatter on noise. All jumpers open by default.\n"
        "BIAS MATH (worst case = BOTH ends terminated, so A-B sees 120R||120R = 60R):\n"
        "Vab = 3V3 x 60 / (390 + 60 + 390) = 236 mV > 200 mV spec. 560R would give only\n"
        "168 mV and leave RO undefined on an idle bus - that is why these are 390R.",
        20, 52, 1.4, "bus-warning", True,
    )

    # PMOD Type 3 UART positions (1 CTS slot -> DE, 4 RTS slot -> ~RE override).
    sch.pmod_plug("J1", 45.72, 90, {
        1: "DE",
        2: "TXD",
        3: "RXD",
        4: "RE_HOST",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # MAX3485: RO/~RE/DE/DI left, A/B right, VCC top, GND bottom.
    u1x, u1y = 120.0, 90.0
    sch.component(
        max3485, "U1", "MAX3485",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        MAX3485_DATASHEET,
        "3.3 V half-duplex RS-485/RS-422 transceiver, 10 Mbps",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "MAX3485ESA+"},
    )
    sch.label("RS_RO", u1x - 10.16, u1y - 5.08, "u1/ro", 180)
    sch.label("RE_N", u1x - 10.16, u1y - 2.54, "u1/re", 180)
    sch.label("DE", u1x - 10.16, u1y, "u1/de", 180)
    sch.label("TXD", u1x - 10.16, u1y + 5.08, "u1/di", 180)
    sch.label("3V3", u1x, u1y - 15.24, "u1/vcc")
    sch.label("GND", u1x, u1y + 15.24, "u1/gnd")
    sch.label("A", u1x + 10.16, u1y - 7.62, "u1/a")
    sch.label("B", u1x + 10.16, u1y - 2.54, "u1/b")

    # Bus terminal.
    j2x, j2y = 175.0, 90.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "RS-485 BUS (A/B/GND)", MKDS3,
        "", "RS-485 bus: 1 A (non-inverting), 2 B (inverting), 3 GND reference",
        ["1", "2", "3"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent"},
    )
    sch.label("A", j2x - 5.08, j2y - 2.54, "j2/a", 180)
    sch.label("B", j2x - 5.08, j2y, "j2/b", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    sch.text("RECEIVER-ENABLE JUMPERS, TERMINATION, BIAS, DECOUPLING", 20, 120, 2.5, "support-heading", True)
    # JP1 bridged: DE drives ~RE (auto half-duplex). JP2 open: PMOD 4 drives ~RE.
    jp1x, jp1y = 30.0, 132.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "RE=DE", SJ2B, "",
        "Bridged default: DE drives ~RE (transmit mutes the receiver)",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("DE", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("RE_N", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 30.0, 140.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP2", "RE=PMOD4", SJ2O, "",
        "Open default: bridge (and cut JP1) to control ~RE from PMOD pin 4",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("RE_HOST", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("RE_N", jp2x + 5.08, jp2y, "jp2/b")
    # JP3 termination.
    jp3x, jp3y = 30.0, 148.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP3", "TERM 120R", SJ2O, "",
        "Open default: bridge at the two physical bus ends only",
        ["1", "2"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("A", jp3x - 5.08, jp3y, "jp3/a", 180)
    sch.label("TERM_A", jp3x + 5.08, jp3y, "jp3/b")
    # JP4/JP5 failsafe bias.
    jp4x, jp4y = 30.0, 156.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP4", "BIAS A", SJ2O, "",
        "Open default: bridge (with JP5) at exactly one node for failsafe bias",
        ["1", "2"], jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("A_BIAS", jp4x - 5.08, jp4y, "jp4/a", 180)
    sch.label("A", jp4x + 5.08, jp4y, "jp4/b")
    jp5x, jp5y = 30.0, 164.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP5", "BIAS B", SJ2O, "",
        "Open default: bridge (with JP4) at exactly one node for failsafe bias",
        ["1", "2"], jp5x, jp5y, in_bom=False, in_pos=False,
    )
    sch.label("B", jp5x - 5.08, jp5y, "jp5/a", 180)
    sch.label("B_BIAS", jp5x + 5.08, jp5y, "jp5/b")

    sch.passive(
        "Device:R", "R1", "100R", R0603, 60, 145, "RS_RO", "RXD",
        description="Series protection on the transceiver-driven RXD line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 74, 145, "DE", "GND",
        description="DE pull-down: node idles as receiver until the host drives DE high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "120R 1%", R0603, 88, 145, "TERM_A", "B",
        description="Bus termination (behind JP3)",
        fields=resistor_fields("RC0603FR-07120RL"),
    )
    sch.passive(
        "Device:R", "R4", "390R 1%", R0603, 102, 145, "3V3", "A_BIAS",
        description=(
            "Failsafe bias: A to 3V3 (behind JP4). 390R holds A-B at 236 mV with "
            "both bus ends terminated (60R); 560R gave only 168 mV, under the 200 mV spec"
        ),
        fields=resistor_fields("RC0603FR-07390RL"),
    )
    sch.passive(
        "Device:R", "R5", "390R 1%", R0603, 116, 145, "B_BIAS", "GND",
        description=(
            "Failsafe bias: B to GND (behind JP5). Matched to R4 so the bias divider "
            "is symmetric about the bus common mode"
        ),
        fields=resistor_fields("RC0603FR-07390RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 130, 145, "3V3", "GND",
        description="VCC decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 148, 145)
    sch.power_flag("#FLG02", "GND", 162, 145)

    sch.text(
        "PMOD PIN MAP (TYPE 3 UART POSITIONS)\n"
        "1 DE (CTS slot)   2 TXD   3 RXD   4 ~RE override (RTS slot)   5 GND   6 3V3\n"
        "7 NC   8 NC   9 NC   10 NC   11 GND  12 3V3\n"
        "RXD transceiver-driven via 100R. DE pulled down 10k (idle = listen; ~RE low =\n"
        "receiver on). MAX3485 RO failsafe covers OPEN inputs only - an idle terminated\n"
        "bus needs the JP4/JP5 bias pair at one node.",
        20, 186, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#11 RS-485 node (MAX3485), level L3",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
