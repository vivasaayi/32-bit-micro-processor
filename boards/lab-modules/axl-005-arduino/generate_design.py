#!/usr/bin/env python3
"""Generate the AXL-005 5V Arduino-kit module adapter PMOD design.

Catalog entry #5 (L1, adapters) in boards/lab-modules/README.md - the
strategic one: makes Arduino "37-in-1" kit modules usable on AruviX day one.
Per the BINDING review finding, FIXED-DIRECTION buffers replace the TXS0108E:
each of the 4 channels has a 74AHCT1G125 (3.3V->5V drive out) and a
SN74LVC1G125 (5V->3.3V receive, input 5V-tolerant at VCC 3.3V) whose ~OE
enables are complementary-selected by one 3-way solder jumper - so exactly
one gate drives at a time and there is no contention in either mode.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-005-arduino"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AHCT_DS = "https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf"
LVC_DS = "https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def gate(sch, lib_id, ref, value, mpn, ds, what, x, y, in_net, out_net, oe_net, vcc_net):
    """Place one 1G125 gate (74LVC1G125 parent geometry) with its labels."""
    sch.component(
        lib_id, ref, value, SOT235, ds, what, ["1", "2", "3", "4", "5"], x, y,
        fields={"Manufacturer": "Texas Instruments", "MPN": mpn},
    )
    sch.label(in_net, x - 15.24, y, f"{ref.lower()}/in", 180)
    sch.label(out_net, x + 12.7, y, f"{ref.lower()}/out")
    sch.label(oe_net, x, y - 10.16, f"{ref.lower()}/oe")
    sch.label(vcc_net, x - 5.08, y - 10.16, f"{ref.lower()}/vcc", 180)
    sch.label("GND", x - 5.08, y + 10.16, f"{ref.lower()}/gnd", 180)


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-005 5V Arduino-Kit Module Adapter PMOD",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #5 - level L1 (classroom adapter, the strategic one)",
            "FIXED-direction buffers per review finding: AHCT1G125 out / LVC1G125 in per channel",
            "JP per channel enables exactly ONE gate: no contention, no TXS0108E edge problems",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    ahct = sch.use_symbol("74xGxx", "74AHCT1G125")
    lvc = sch.use_symbol("74xGxx", "SN74LVC1G125DBV")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("5V ARDUINO-KIT MODULE ADAPTER (4 CHANNELS, FIXED-DIRECTION SHIFT)", 20, 16, 2.5, "heading", True)
    sch.text(
        "Four S/V/G sockets take the cheap Arduino '37-in-1' kit modules at their native 5 V.\n"
        "Review finding (binding): auto-direction TXS0108E is edge-rate sensitive and drives\n"
        "LEDs/long kit wires poorly - direction is KNOWN per socket, so each channel has a\n"
        "74AHCT1G125 (3.3->5 V; TTL-compatible inputs accept 3.3 V - the axa-005 trick) and a\n"
        "SN74LVC1G125 (5->3.3 V; input is 5 V-tolerant at VCC 3.3 V). JPn grounds exactly one\n"
        "gate's ~OE; the other is pulled to its rail = Hi-Z. Default (1-2) = INPUT (sensor mode).\n"
        "PER-CHANNEL TRUTH TABLE (JPn / AHCT ~OE / LVC ~OE / S pin):\n"
        "  1-2 (default): AHCT ~OE=5V Hi-Z | LVC ~OE=GND drives | S -> LVC -> 100R -> PMOD (input)\n"
        "  2-3:           AHCT ~OE=GND drives | LVC ~OE=3V3 Hi-Z | PMOD -> AHCT -> S (output)\n"
        "  open (mid-rework): both Hi-Z; S held low by its 100k, PMOD line floats at the host.",
        20, 28, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: 5 V COMES FROM THE EXTERNAL SCREW TERMINAL J6 ONLY (line pattern).\n"
        "Kit modules draw from EXT_5V on the socket V pin; 5 V is NEVER back-fed to PMOD 3V3.",
        20, 52, 1.4, "5v-warning", True,
    )

    # PMOD Type 1: CH1-CH4 on pins 1-4.
    sch.pmod_plug("J1", 45.72, 80, {
        1: "CH1", 2: "CH2", 3: "CH3", 4: "CH4", 5: "GND", 6: "3V3",
        7: None, 8: None, 9: None, 10: None, 11: "GND", 12: "3V3",
    })

    # Four channels: TX gate (AHCT, 3.3->5), RX gate (LVC, 5->3.3), jumper, socket.
    for ch in range(1, 5):
        y = 80.0 + 36.0 * (ch - 1)
        gate(
            sch, ahct, f"U{ch}", "74AHCT1G125", "SN74AHCT1G125DBVR", AHCT_DS,
            f"CH{ch} drive gate 3.3->5 V (VCC 5 V, TTL-compatible input)",
            120.0, y, f"CH{ch}", f"S{ch}", f"DIR{ch}_TX", "EXT_5V",
        )
        gate(
            sch, lvc, f"U{ch + 4}", "SN74LVC1G125", "SN74LVC1G125DBVR", LVC_DS,
            f"CH{ch} receive gate 5->3.3 V (VCC 3.3 V, 5 V-tolerant input)",
            170.0, y, f"S{ch}", f"CH{ch}_RX", f"DIR{ch}_RX", "3V3",
        )
        # Direction jumper: common = GND; 1-2 (default) grounds the LVC
        # enable (input mode), 2-3 grounds the AHCT enable (output mode).
        jpx, jpy = 210.0, y
        sch.component(
            "Jumper:SolderJumper_3_Bridged12", f"JP{ch}", f"CH{ch} DIR (1-2=IN)", SJ3, "",
            f"CH{ch} direction: 1-2 (default) input 5->3.3, 2-3 output 3.3->5",
            ["1", "2", "3"], jpx, jpy, in_bom=False, in_pos=False,
        )
        sch.label(f"DIR{ch}_RX", jpx - 5.08, jpy, f"jp{ch}/rx", 180)
        sch.label(f"DIR{ch}_TX", jpx + 5.08, jpy, f"jp{ch}/tx")
        sch.label("GND", jpx, jpy + 3.81, f"jp{ch}/common")
        # S/V/G socket.
        jx, jy = 245.0, y
        sch.component(
            "Connector_Generic:Conn_01x03", f"J{ch + 1}", f"CH{ch} S/V/G",
            "Connector_PinSocket_2.54mm:PinSocket_1x03_P2.54mm_Vertical", "",
            f"Arduino-kit module socket CH{ch}: 1 S(ignal), 2 V(+5V), 3 G(round)",
            ["1", "2", "3"], jx, jy,
            fields={"Manufacturer": "generic", "MPN": "TBD: 1x3 female socket 2.54 mm"},
        )
        sch.label(f"S{ch}", jx - 5.08, jy - 2.54, f"j{ch + 1}/s", 180)
        sch.label("EXT_5V", jx - 5.08, jy, f"j{ch + 1}/v", 180)
        sch.label("GND", jx - 5.08, jy + 2.54, f"j{ch + 1}/g", 180)

    # External 5 V entry.
    j6x, j6y = 290.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J6", "EXT 5V IN",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 5 V for the kit modules and AHCT gates: 1 +5V, 2 GND",
        ["1", "2"], j6x, j6y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j6x - 5.08, j6y, "j6/5v", 180)
    sch.label("GND", j6x - 5.08, j6y + 2.54, "j6/gnd", 180)

    # Support passives.
    sch.text("SERIES, ENABLE PULL-UPS, IDLE PULL-DOWNS, DECOUPLING", 20, 218, 2.5, "support-heading", True)
    for ch in range(1, 5):
        x = 26 + 13 * (ch - 1)
        sch.passive(
            "Device:R", f"R{ch}", "100R", R0603, x, 232, f"CH{ch}_RX", f"CH{ch}",
            description=f"Series protection on the module-driven CH{ch} receive path",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
        sch.passive(
            "Device:R", f"R{ch + 4}", "10k", R0603, x + 52, 232, "EXT_5V", f"DIR{ch}_TX",
            description=f"CH{ch} AHCT ~OE pull-up: drive gate disabled unless JP{ch} bridges 2-3",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{ch + 8}", "10k", R0603, x + 104, 232, "3V3", f"DIR{ch}_RX",
            description=f"CH{ch} LVC ~OE pull-up: receive gate disabled unless JP{ch} bridges 1-2",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{ch + 12}", "100k", R0603, x + 156, 232, f"S{ch}", "GND",
            description=f"CH{ch} socket idle pull-down (defined level with no module fitted)",
            fields=resistor_fields("RC0603FR-07100KL"),
        )
        sch.passive(
            "Device:C", f"C{ch}", "100nF 16V X7R", C0603, x, 250, "EXT_5V", "GND",
            description=f"U{ch} (AHCT) decoupling",
            fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
        )
        sch.passive(
            "Device:C", f"C{ch + 4}", "100nF 16V X7R", C0603, x + 52, 250, "3V3", "GND",
            description=f"U{ch + 4} (LVC) decoupling",
            fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
        )
    sch.passive(
        "Device:C", "C9", "10uF 10V X5R", C0805, 130, 250, "EXT_5V", "GND",
        description="EXT_5V bulk at the screw terminal",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C10", "10uF 10V X5R", C0805, 144, 250, "3V3", "GND",
        description="3V3 bulk at the PMOD plug",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 162, 250)
    sch.power_flag("#FLG02", "GND", 176, 250)
    sch.power_flag("#FLG03", "EXT_5V", 190, 250)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 CH1   2 CH2   3 CH3   4 CH4   5 GND   6 3V3\n"
        "7 NC    8 NC    9 NC    10 NC   11 GND  12 3V3\n"
        "Sockets J2-J5: 1 S, 2 V (EXT_5V), 3 G - matches the common kit S/V/G order;\n"
        "verify a kit module's silkscreen before plugging (some clones swap V and G).",
        20, 272, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#5 Arduino-kit 5V adapter, level L1, 4x jumpered-direction GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
