#!/usr/bin/env python3
"""Generate the AXC-007 CP2102N USB-UART console PMOD module design.

Catalog entry #7 (L1, UART + RTS/CTS) in boards/comms-modules/README.md.
Every AruviOS session needs a console; this board makes kits self-contained.
USB-C receptacle + CC pull-downs reuse the exact stock symbol/footprint pair
proven on boards/usb-c-5v-breakout.

Power architecture (CP2102N datasheet, bus-powered configuration): VREGIN
and the VBUS-sense pin tie to USB VBUS; the internal regulator output VDD
(3.3 V) powers the chip and - because the QFN28 package has NO separate VIO
pin - sets the I/O level to 3.3 V. VDD is deliberately NOT connected to the
PMOD 3V3 rail, so no USB power can back-feed the host and no 5 V exists
anywhere near the PMOD.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-007-console"

CP2102N_DATASHEET = "https://www.silabs.com/documents/public/data-sheets/cp2102n-datasheet.pdf"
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
        title="AXC-007 CP2102N USB-UART Console PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #7 - level L1 (UART console + RTS/CTS)",
            "PMOD Type 3: 1 CTS, 2 TXD, 3 RXD, 4 RTS (host FPGA = DTE viewpoint)",
            "Bus-powered CP2102N; VDD isolated from PMOD 3V3 - no back-feed path",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    cp = sch.use_symbol("Interface_USB", "CP2102N-Axx-xQFN28")
    usbc = sch.use_symbol("Connector", "USB_C_Receptacle_USB2.0_16P")
    esd = sch.use_symbol("Power_Protection", "USBLC6-2SC6")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("CP2102N USB-UART CONSOLE (USB-C)", 20, 18, 2.5, "heading", True)
    sch.text(
        "The kit console: AruviOS shell over USB at up to 3 Mbaud with RTS/CTS flow control.\n"
        "DIRECTION NAMING (host FPGA = DTE): CP2102N TXD carries data TOWARD the FPGA, so it\n"
        "lands on PMOD pin 3 RXD through 100R; FPGA TXD on PMOD pin 2 drives CP2102N RXD.\n"
        "RTS/CTS cross the same way. Module-driven lines (CP TXD, CP RTS) carry the 100R.\n"
        "POWER: bus-powered per the CP2102N datasheet - VREGIN=VBUS, internal 3.3 V VDD runs\n"
        "the I/O (QFN28 has no VIO pin). VDD never touches PMOD 3V3: no back-feed, no 5 V out.",
        20, 30, 1.25, "heading-note",
    )

    # --- PMOD (Type 3 UART with flow control) ----------------------------------
    sch.pmod_plug("J1", 45.72, 85, {
        1: "CTS",
        2: "TXD",
        3: "RXD",
        4: "RTS",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # --- USB-C receptacle (same stock pair as usb-c-5v-breakout) ----------------
    j2x, j2y = 110.0, 165.0
    sch.component(
        usbc, "J2", "USB4105-GF-A-120",
        "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        "https://gct.co/files/drawings/usb4105.pdf",
        "USB-C receptacle, USB 2.0, 16 pins (UFP, 5.1k CC pull-downs)",
        ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12",
         "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12", "SH"],
        j2x, j2y,
        fields={"Manufacturer": "GCT", "MPN": "USB4105-GF-A-120"},
    )
    sch.label("VBUS", j2x + 15.24, j2y - 15.24, "j2/vbus")
    sch.label("CC1", j2x + 15.24, j2y - 10.16, "j2/cc1")
    sch.label("CC2", j2x + 15.24, j2y - 7.62, "j2/cc2")
    sch.label("USB_DM", j2x + 15.24, j2y - 2.54, "j2/dm-a7")
    sch.label("USB_DM", j2x + 15.24, j2y, "j2/dm-b7")
    sch.label("USB_DP", j2x + 15.24, j2y + 2.54, "j2/dp-a6")
    sch.label("USB_DP", j2x + 15.24, j2y + 5.08, "j2/dp-b6")
    sch.no_connect(j2x + 15.24, j2y + 12.7, "j2/sbu1")
    sch.no_connect(j2x + 15.24, j2y + 15.24, "j2/sbu2")
    sch.label("GND", j2x, j2y + 22.86, "j2/gnd")
    sch.label("GND", j2x - 7.62, j2y + 22.86, "j2/shield")

    # --- ESD protection -----------------------------------------------------------
    u2x, u2y = 160.0, 160.0
    sch.component(
        esd, "U2", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
        "https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
        "USB 2.0 ESD protection array on D+/D-",
        ["1", "2", "3", "4", "5", "6"], u2x, u2y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "USBLC6-2SC6"},
    )
    sch.label("USB_DM", u2x - 5.08, u2y, "u2/io1a", 180)
    sch.label("USB_DM", u2x + 5.08, u2y, "u2/io1b")
    sch.label("USB_DP", u2x - 5.08, u2y + 2.54, "u2/io2a", 180)
    sch.label("USB_DP", u2x + 5.08, u2y + 2.54, "u2/io2b")
    sch.label("VBUS", u2x, u2y - 5.08, "u2/vbus")
    sch.label("GND", u2x, u2y + 7.62, "u2/gnd")

    # --- CP2102N --------------------------------------------------------------------
    u1x, u1y = 150.0, 80.0
    sch.component(
        cp, "U1", "CP2102N-A02-GQFN28",
        "Package_DFN_QFN:QFN-28-1EP_5x5mm_P0.5mm_EP3.35x3.35mm",
        CP2102N_DATASHEET,
        "USB 2.0 full-speed to UART bridge, QFN-28 (no VIO pin: I/O at internal VDD 3.3 V)",
        [str(pin) for pin in range(1, 30)], u1x, u1y,
        fields={"Manufacturer": "Silicon Labs", "MPN": "CP2102N-A02-GQFN28"},
    )

    def upin(net: str, px: float, py: float, name: str) -> None:
        sch.label(net, u1x + px, u1y - py, name, 180 if px < 0 else 0)

    upin("CP_RST_N", -12.7, 27.94, "u1/rst")
    upin("VBUS", -12.7, 15.24, "u1/vbus")
    upin("USB_DM", -12.7, 12.7, "u1/dm")
    upin("USB_DP", -12.7, 10.16, "u1/dp")
    upin("VBUS", -2.54, 33.02, "u1/vregin")
    upin("CP_VDD", 0.0, 33.02, "u1/vdd")
    upin("GND", 0.0, -33.02, "u1/gnd")
    upin("CP_TXD", 12.7, 27.94, "u1/txd")
    upin("TXD", 12.7, 25.4, "u1/rxd")
    upin("CP_RTS", 12.7, 22.86, "u1/rts")
    upin("RTS", 12.7, 20.32, "u1/cts")
    for py, name in [
        (17.78, "dsr"), (15.24, "dtr"), (12.7, "dcd"), (10.16, "ri"),
        (5.08, "suspend"), (2.54, "suspend-n"), (-2.54, "gpio0"),
        (-5.08, "gpio1"), (-7.62, "gpio2"), (-10.16, "gpio3"),
        (-12.7, "gpio4"), (-15.24, "gpio5"), (-17.78, "gpio6"),
        (-22.86, "chren"), (-25.4, "chr0"), (-27.94, "chr1"),
    ]:
        sch.no_connect(u1x + 12.7, u1y - py, f"u1/{name}")

    # --- passives ----------------------------------------------------------------------
    sch.text("CC, RESET, FLOW-CONTROL SERIES, AND DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "5.1k", R0603, 30, 130, "CC1", "GND",
        description="CC1 pull-down: UFP, advertises default USB power sink",
        fields=resistor_fields("RC0603FR-075K1L"),
    )
    sch.passive(
        "Device:R", "R2", "5.1k", R0603, 42, 130, "CC2", "GND",
        description="CC2 pull-down (both orientations)",
        fields=resistor_fields("RC0603FR-075K1L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 54, 130, "CP_VDD", "CP_RST_N",
        description="~RST pull-up to CP2102N VDD (belt-and-braces over the internal pull-up)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 66, 130, "CP_TXD", "RXD",
        description="Series protection on the module-driven data line (CP TXD -> host RXD)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 78, 130, "CP_RTS", "CTS",
        description="Series protection on the module-driven flow line (CP ~RTS -> host CTS)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    caps = [
        ("C1", "100nF 16V X7R", 92, "VBUS", "VREGIN/VBUS HF decoupling", "GRM188R71C104KA01D", C0603),
        ("C2", "10uF 10V X5R", 104, "VBUS", "VREGIN bulk (>=4.7uF per datasheet)", "GRM21BR61A106KE19L", C0805),
        ("C3", "100nF 16V X7R", 116, "CP_VDD", "VDD HF decoupling", "GRM188R71C104KA01D", C0603),
        ("C4", "10uF 10V X5R", 128, "CP_VDD", "VDD bulk (>=4.7uF per datasheet)", "GRM21BR61A106KE19L", C0805),
    ]
    for ref, value, x, net, desc, mpn, fp in caps:
        sch.passive(
            "Device:C", ref, value, fp, x, 130, net, "GND",
            description=desc, fields={"Manufacturer": "Murata", "MPN": mpn},
        )

    sch.power_flag("#FLG01", "3V3", 146, 130)
    sch.power_flag("#FLG02", "GND", 158, 130)
    sch.power_flag("#FLG03", "VBUS", 170, 130)
    sch.power_flag("#FLG04", "CP_VDD", 182, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 3 UART, HOST FPGA = DTE)\n"
        "1 CTS (in, from CP ~RTS via 100R)   2 TXD (host out -> CP RXD)\n"
        "3 RXD (in, from CP TXD via 100R)    4 RTS (host out -> CP ~CTS)\n"
        "5 GND   6 3V3   7-10 NC   11 GND   12 3V3\n"
        "WHY NO 5 V REACHES THE PMOD: VBUS stops at VREGIN/VBUS-sense and the ESD array;\n"
        "the UART pins swing at the CP2102N's internal 3.3 V VDD, which connects to nothing\n"
        "but U1's own decoupling. PMOD 3V3 pins 6/12 are host-supplied and unused on-module.\n"
        "3.3 V CP2102N I/O vs 3.3 V FPGA I/O: levels compatible, grounds common via PMOD.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#7 CP2102N USB-UART console, level L1, UART + RTS/CTS",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
