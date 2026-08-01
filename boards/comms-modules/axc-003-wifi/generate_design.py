#!/usr/bin/env python3
"""Generate the AXC-003 ESP32-C3 WiFi/BLE co-processor PMOD module design.

Catalog entry #3 (L3, UART AT modem) in boards/comms-modules/README.md.
Uses the stock ESP32-C3-WROOM-02 symbol/footprint (the line README documents
the substitution for the catalog's ESP32-C3-MINI-1: same C3 silicon, mature
AT firmware). The FPGA stays the brain; the ESP32 is a modem.

README open decision resolved: the ESP32 SPI-capable GPIOs are routed to a
DNP 2x03 header so the esp-hosted upgrade is firmware + header only.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-003-wifi"

ESP_DATASHEET = (
    "https://www.espressif.com/sites/default/files/documentation/"
    "esp32-c3-wroom-02_datasheet_en.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXC-003 ESP32-C3 WiFi/BLE Co-Processor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #3 - level L3 (UART AT modem)",
            "PMOD Type 3: 1 ESP EN (via JP1), 2 TXD, 3 RXD, 4 GPIO9/BOOT",
            "WiFi TX bursts ~350 mA: strong local bulk; JP2 selects PMOD 3V3 / EXT 3V3",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    esp = sch.use_symbol("RF_Module", "ESP32-C3-WROOM-02")
    sch.use_symbol("Connector_Generic", "Conn_02x03_Odd_Even")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("ESP32-C3 WiFi/BLE CO-PROCESSOR (AT MODEM)", 20, 18, 2.5, "heading", True)
    sch.text(
        "The FPGA stays the brain; the ESP32-C3 is a modem driven with the Espressif AT command\n"
        "set over UART (115200 8N1 default). MQTT/cloud demos come free. Later lesson: flash\n"
        "esp-hosted firmware and move to SPI via the DNP J2 header - no board respin needed.\n"
        "Hold GPIO9 low + pulse EN low for the ROM serial bootloader (firmware download mode).",
        20, 30, 1.25, "heading-note",
    )
    sch.text(
        "POWER BUDGET WARNING: WiFi TX bursts reach ~350 mA - well beyond the ~100 mA the PMOD\n"
        "spec says a host rail should be assumed to supply (see pmod-common/PMOD-SPEC-NOTES.md).\n"
        "The module carries 30 uF of local bulk; verify the ECP5 host 3.3 V budget before long\n"
        "TX sessions, or cut JP2 1-2, bridge 2-3, and feed clean external 3.3 V on J3 (DNP).",
        20, 48, 1.4, "power-warning", True,
    )

    # --- PMOD (Type 3, EN/BOOT in the CTS/RTS slots) --------------------------
    sch.pmod_plug("J1", 45.72, 80, {
        1: "EN_HOST",
        2: "TXD",
        3: "RXD",
        4: "BOOT",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # --- ESP32-C3 module -------------------------------------------------------
    u1x, u1y = 130.0, 80.0
    sch.component(
        esp, "U1", "ESP32-C3-WROOM-02", "RF_Module:ESP32-C3-WROOM-02",
        ESP_DATASHEET,
        "WiFi 4 + BLE 5 module, ESP32-C3, 4 MB flash, PCB antenna",
        [str(pin) for pin in range(1, 20)], u1x, u1y,
        fields={"Manufacturer": "Espressif", "MPN": "ESP32-C3-WROOM-02-N4"},
    )

    def upin(net: str, px: float, py: float, name: str) -> None:
        sch.label(net, u1x + px, u1y - py, name, 180 if px < 0 else 0)

    upin("EN", -15.24, 17.78, "u1/en")
    sch.no_connect(u1x - 15.24, u1y - 12.7, "u1/io0")
    sch.no_connect(u1x - 15.24, u1y - 10.16, "u1/io1")
    upin("ESP_IO2", -15.24, 7.62, "u1/io2")
    upin("ESP_IO3", -15.24, 5.08, "u1/io3")
    upin("ESP_IO4", -15.24, 2.54, "u1/io4")
    sch.no_connect(u1x - 15.24, u1y, "u1/io5")
    upin("ESP_IO6", -15.24, -2.54, "u1/io6")
    upin("ESP_IO7", -15.24, -5.08, "u1/io7")
    upin("ESP_IO8", -15.24, -7.62, "u1/io8")
    upin("BOOT", -15.24, -10.16, "u1/io9")
    upin("ESP_IO10", -15.24, -12.7, "u1/io10")
    sch.no_connect(u1x - 15.24, u1y + 15.24, "u1/io18")
    sch.no_connect(u1x - 15.24, u1y + 17.78, "u1/io19")
    upin("ESP_3V3", 0.0, 22.86, "u1/3v3")
    upin("GND", 0.0, -22.86, "u1/gnd")
    upin("TXD", 15.24, 17.78, "u1/rxd")
    upin("ESP_TX", 15.24, 15.24, "u1/txd")

    # --- esp-hosted SPI expansion header (DNP) ---------------------------------
    j2x, j2y = 200.0, 80.0
    sch.component(
        "Connector_Generic:Conn_02x03_Odd_Even", "J2", "ESP SPI (DNP)",
        "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical", "",
        "esp-hosted SPI upgrade header: IO6/IO7/IO2/IO10 + IO3/IO4 handshake; roles are firmware-defined",
        ["1", "2", "3", "4", "5", "6"], j2x, j2y, dnp=True,
        fields={"Manufacturer": "generic", "MPN": "TBD: 2x3 pin header 2.54 mm"},
    )
    sch.label("ESP_IO6", j2x - 5.08, j2y - 2.54, "j2/1", 180)
    sch.label("ESP_IO7", j2x + 7.62, j2y - 2.54, "j2/2")
    sch.label("ESP_IO2", j2x - 5.08, j2y, "j2/3", 180)
    sch.label("ESP_IO10", j2x + 7.62, j2y, "j2/4")
    sch.label("ESP_IO3", j2x - 5.08, j2y + 2.54, "j2/5", 180)
    sch.label("ESP_IO4", j2x + 7.62, j2y + 2.54, "j2/6")

    # --- power-source selection --------------------------------------------------
    jp2x, jp2y = 200.0, 105.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP2", "PWR: PMOD/EXT", SJ3, "",
        "ESP rail source: 1-2 (default) PMOD 3V3; 2-3 external 3.3 V from J3",
        ["1", "2", "3"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("3V3", jp2x - 5.08, jp2y, "jp2/pmod", 180)
    sch.label("EXT_3V3", jp2x + 5.08, jp2y, "jp2/ext")
    sch.label("ESP_3V3", jp2x, jp2y + 3.81, "jp2/common")

    j3x, j3y = 235.0, 105.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 3V3 IN (DNP)",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 3.3 V feed: 1 +3V3, 2 GND (common with PMOD GND). Fit for JP2 2-3.",
        ["1", "2"], j3x, j3y, dnp=True,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_3V3", j3x - 5.08, j3y, "j3/3v3", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # --- pull-ups, series R, bulk ------------------------------------------------
    sch.text("STRAPS, LINE CONDITIONING, AND BULK", 20, 120, 2.5, "support-heading", True)
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "EN FROM HOST", SJ2, "",
        "Bridged (default): PMOD pin 1 controls ESP EN. Cut to hand EN to R1 only.",
        ["1", "2"], 30, 135, in_bom=False, in_pos=False,
    )
    sch.label("EN_HOST", 30 - 5.08, 135, "jp1/host", 180)
    sch.label("EN", 30 + 5.08, 135, "jp1/esp")

    pulls = [
        ("R1", 50, "ESP_3V3", "EN", "EN pull-up: module runs with JP1 cut or host pin floating"),
        ("R2", 62, "ESP_3V3", "BOOT", "GPIO9/BOOT pull-up: normal SPI boot; host drives low for download mode"),
        ("R3", 74, "ESP_3V3", "ESP_IO2", "GPIO2 strap pull-up (must be 1 for both boot modes)"),
        ("R4", 86, "ESP_3V3", "ESP_IO8", "GPIO8 strap pull-up (must be 1 for download mode)"),
    ]
    for ref, x, top, bottom, desc in pulls:
        sch.passive(
            "Device:R", ref, "10k", R0603, x, 140, top, bottom,
            description=desc, fields=resistor_fields("RC0603FR-0710KL"),
        )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 98, 140, "ESP_TX", "RXD",
        description="Series protection on the module-driven UART TX line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "1uF 10V X7R", C0603, 110, 140, "EN", "GND",
        description="EN power-on delay / glitch filter",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 122, 140, "ESP_3V3", "GND",
        description="Module HF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    for index, x in enumerate((134, 146, 158)):
        sch.passive(
            "Device:C", f"C{3 + index}", "10uF 10V X5R", C0805, x, 140, "ESP_3V3", "GND",
            description="WiFi TX burst bulk reservoir (~350 mA bursts, line current-spike rule)",
            fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
        )

    sch.power_flag("#FLG01", "3V3", 176, 140)
    sch.power_flag("#FLG02", "GND", 190, 140)
    sch.power_flag("#FLG03", "ESP_3V3", 204, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 3 UART, HOST VIEWPOINT)\n"
        "1 ESP EN (via JP1)   2 TXD (host out)   3 RXD (host in)   4 GPIO9/BOOT\n"
        "5 GND   6 3V3   7-10 NC   11 GND   12 3V3\n"
        "Download mode: host holds pin 4 low, pulses pin 1 low, then talks to the ROM loader.\n"
        "RF KEEP-OUT: PCB antenna end of U1 faces away from the PMOD plug; no copper under it.",
        20, 165, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#3 ESP32-C3 WiFi/BLE modem, level L3, UART AT",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
