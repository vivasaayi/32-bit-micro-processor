#!/usr/bin/env python3
"""Generate the AXC-008 USB low-speed soft-host lab PMOD module design.

Catalog entry #8 (L5, 2x GPIO) in boards/comms-modules/README.md - the
famous "USB in pure fabric" project: bit-bang a USB 1.1 low-speed host
(1.5 Mbit/s, NRZI + bit stuffing in fabric) with nothing but resistors,
enough to read a keyboard or mouse. The PS/2 module (axo-016) is the
warm-up. Hardware: USB-A socket, 68R series elements, host-side 15k
pull-downs, ESD array, externally fed VBUS.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-008-usb-ls"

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
        title="AXC-008 USB Low-Speed Soft-Host Lab PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #8 - level L5 (bit-banged USB LS host)",
            "PMOD Type 1 GPIO: 1 D- and 2 D+ through 68R; 15k host-side pull-downs",
            "VBUS from external 5 V terminal via 0R link - never from the PMOD",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    usba = sch.use_symbol("Connector", "USB_A")
    esd = sch.use_symbol("Power_Protection", "USBLC6-2SC6")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("USB LOW-SPEED SOFT-HOST LAB (PURE-RESISTOR USB)", 20, 18, 2.5, "heading", True)
    sch.text(
        "USB 1.1 low-speed host entirely in fabric: 1.5 Mbit/s, NRZI encode/decode, bit\n"
        "stuffing, CRC5/CRC16, SE0 keep-alives - then HID reports from a real keyboard or\n"
        "mouse. Zero-cost hardware, maximum bragging rights. Both 15k pull-downs on-module\n"
        "give the host-side idle state; the device's own 1.5k pull-up on D- signals LS attach.\n"
        "Warm-up lesson: the PS/2 module (axo-016).",
        20, 30, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: FEED VBUS FROM J3 (EXTERNAL 5 V), NEVER FROM THE PMOD.\n"
        "A keyboard/mouse may draw up to 100 mA and VBUS must be 5 V; the PMOD rail is 3.3 V.\n"
        "R5 is a 0R link (no verified-stock polyfuse in the KiCad libraries - see README):\n"
        "replace with a 200 mA polyfuse at layout if one is qualified.",
        20, 52, 1.4, "vbus-warning", True,
    )

    # --- PMOD (Type 1 GPIO) -----------------------------------------------------
    sch.pmod_plug("J1", 45.72, 85, {
        1: "DM_HOST",
        2: "DP_HOST",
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

    # --- USB-A receptacle ----------------------------------------------------------
    j2x, j2y = 120.0, 80.0
    sch.component(
        usba, "J2", "USB-A", "Connector_USB:USB_A_Molex_67643_Horizontal",
        "https://www.molex.com/en-us/products/part-detail/676432910",
        "USB-A receptacle, THT horizontal, for the low-speed device under test",
        ["1", "2", "3", "4", "SH"], j2x, j2y,
        fields={"Manufacturer": "Molex", "MPN": "67643-2910"},
    )
    sch.label("VBUS", j2x + 7.62, j2y - 5.08, "j2/vbus")
    sch.label("USB_DM", j2x + 7.62, j2y + 2.54, "j2/dm")
    sch.label("USB_DP", j2x + 7.62, j2y, "j2/dp")
    sch.label("GND", j2x, j2y + 10.16, "j2/gnd")
    sch.label("GND", j2x - 2.54, j2y + 10.16, "j2/sh")

    # --- ESD ---------------------------------------------------------------------------
    u1x, u1y = 165.0, 80.0
    sch.component(
        esd, "U1", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
        "https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
        "USB ESD protection array on D+/D-",
        ["1", "2", "3", "4", "5", "6"], u1x, u1y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "USBLC6-2SC6"},
    )
    sch.label("USB_DM", u1x - 5.08, u1y, "u1/io1a", 180)
    sch.label("USB_DM", u1x + 5.08, u1y, "u1/io1b")
    sch.label("USB_DP", u1x - 5.08, u1y + 2.54, "u1/io2a", 180)
    sch.label("USB_DP", u1x + 5.08, u1y + 2.54, "u1/io2b")
    sch.label("VBUS", u1x, u1y - 5.08, "u1/vbus")
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")

    # --- external 5 V ---------------------------------------------------------------------
    j3x, j3y = 210.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 5V IN",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 5 V for device VBUS: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # --- resistor network -------------------------------------------------------------------
    sch.text("SERIES ELEMENTS, IDLE PULL-DOWNS, VBUS", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "68R", R0603, 30, 125, "USB_DM", "DM_HOST",
        description="D- series element (bidirectional; sets source impedance both ways)",
        fields=resistor_fields("RC0603FR-0768RL"),
    )
    sch.passive(
        "Device:R", "R2", "68R", R0603, 44, 125, "USB_DP", "DP_HOST",
        description="D+ series element",
        fields=resistor_fields("RC0603FR-0768RL"),
    )
    sch.passive(
        "Device:R", "R3", "15k", R0603, 58, 125, "USB_DM", "GND",
        description="Host-side D- idle pull-down (USB LS: device's 1.5k on D- wins at attach)",
        fields=resistor_fields("RC0603FR-0715KL"),
    )
    sch.passive(
        "Device:R", "R4", "15k", R0603, 72, 125, "USB_DP", "GND",
        description="Host-side D+ idle pull-down",
        fields=resistor_fields("RC0603FR-0715KL"),
    )
    sch.passive(
        "Device:R", "R5", "0R", R0603, 86, 125, "EXT_5V", "VBUS",
        description="VBUS link (placeholder for a 200 mA polyfuse - none verified in stock libs)",
        fields=resistor_fields("RC0603JR-070RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 100, 125, "VBUS", "GND",
        description="VBUS HF decoupling at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 114, 125, "VBUS", "GND",
        description="VBUS bulk for device inrush",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 125)
    sch.power_flag("#FLG02", "GND", 146, 125)
    sch.power_flag("#FLG03", "EXT_5V", 160, 125)
    sch.power_flag("#FLG04", "VBUS", 174, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 D- (via 68R)   2 D+ (via 68R)   3 NC   4 NC   5 GND   6 3V3\n"
        "7 NC             8 NC             9 NC   10 NC  11 GND  12 3V3\n"
        "FPGA pins: open-drain-style bit-bang - drive 0/1 to transmit, tristate to receive.\n"
        "LS signaling is 3.3 V-compatible in practice; add the note to the HDL lab that real\n"
        "hosts use 3.3 V drivers behind the same series resistors.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#8 USB LS soft-host lab, level L5, 2x GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
