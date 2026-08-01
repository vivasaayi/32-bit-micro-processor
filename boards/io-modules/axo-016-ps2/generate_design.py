#!/usr/bin/env python3
"""Generate the AXO-016 PS/2 keyboard/mouse PMOD module design.

Catalog entry #16 (L3) in boards/io-modules/README.md - the keyboard keystone
of the standalone-computer path. PS/2 is a 5 V open-collector bus: the module
takes external 5 V on a screw terminal for keyboard power and level-shifts
CLK/DATA bidirectionally with the classic BSS138 + pull-up circuit, keeping
the PMOD strictly 3.3 V.

Connector note: the stock Connector:Mini-DIN-6 SYMBOL exists, but KiCad 9
ships NO Mini-DIN footprint in any library (Connector_DIN.pretty holds only
DIN 41612 backplane parts; a full-library search finds no MiniDIN geometry).
Per the never-invent-geometry rule this board is a 1x04 socket carrier for a
PS/2 pigtail / panel-mount Mini-DIN-6 adapter (VCC/GND/CLK/DATA) instead.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-016-ps2"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
BSS138_DS = "https://www.onsemi.com/pdf/datasheet/bss138-d.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def shifter(sch: SchematicBuilder, ref: str, x: float, y: float,
            lv_net: str, hv_net: str, what: str) -> None:
    """One BSS138 bidirectional open-collector level-shift leg.

    Q_NMOS_GSD geometry: G at (-5.08, 0), S at (+2.54, +5.08) bottom,
    D at (+2.54, -5.08) top. Source = 3.3 V side, drain = 5 V side, gate
    tied to the 3.3 V rail (classic Philips AN97055 circuit).
    """
    sch.component(
        "Transistor_FET:BSS138", ref, "BSS138",
        "Package_TO_SOT_SMD:SOT-23", BSS138_DS,
        f"Bidirectional open-collector level shifter, {what}",
        ["1", "2", "3"], x, y,
        fields={"Manufacturer": "onsemi", "MPN": "BSS138"},
    )
    sch.label("3V3", x - 5.08, y, f"{ref.lower()}/g", 180)
    sch.label(lv_net, x + 2.54, y + 5.08, f"{ref.lower()}/s")
    sch.label(hv_net, x + 2.54, y - 5.08, f"{ref.lower()}/d")


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-016 PS/2 Keyboard/Mouse PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #16 - level L3 (PS/2 clock/data protocol)",
            "PS/2 is 5 V open-collector: BSS138 level shift per line, 10k pull-ups both sides",
            "Keyboard power is EXTERNAL 5 V on J3 (~100 mA class); PMOD stays 3.3 V only",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Transistor_FET", "BSS138")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("PS/2 KEYBOARD / MOUSE INTERFACE", 20, 18, 2.5, "heading", True)
    sch.text(
        "The standalone-computer keyboard port. PS/2 is a 5 V open-collector bus at 10-16.7 kHz:\n"
        "the DEVICE drives CLK; both ends drive DATA (host-to-device commands need bidirectional\n"
        "lines). Each line gets the classic BSS138 shifter (gate to 3V3, source 3.3 V side, drain\n"
        "5 V side) with a 10k pull-up on each side - open-collector in both directions.\n"
        "CONNECTOR: no Mini-DIN footprint exists in the stock KiCad 9 libraries (only the symbol),\n"
        "so J2 is a 1x04 socket for a PS/2 pigtail / panel-mount Mini-DIN-6 adapter: VCC GND CLK DATA.",
        20, 30, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: KEYBOARD POWER IS EXTERNAL 5 V ON J3.\n"
        "Most PS/2 keyboards need 5 V and draw up to ~100 mA (some work at 3.3 V - not guaranteed).\n"
        "The PMOD 3V3 rail does not power the keyboard. J3 ground is common with the PMOD ground.\n"
        "Never feed 5 V into any PMOD pin.",
        20, 52, 1.4, "5v-warning", True,
    )

    # PMOD Type 1 (GPIO): CLK on 1, DATA on 2.
    sch.pmod_plug("J1", 45.72, 80, {
        1: "PS2_CLK",
        2: "PS2_DATA",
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

    # PS/2 pigtail/adapter carrier socket: VCC, GND, CLK, DATA.
    j2x, j2y = 120.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "PS/2 PIGTAIL (1x4 SOCKET)",
        "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
        "", "PS/2 pigtail or Mini-DIN-6 panel adapter: 1 +5V, 2 GND, 3 CLK, 4 DATA (5 V side)",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x4 2.54 mm socket strip",
            "PlugIn": "PS/2 pigtail or panel-mount Mini-DIN-6 adapter (keyboard/mouse)",
        },
    )
    sch.label("EXT_5V", j2x - 5.08, j2y - 2.54, "j2/5v", 180)
    sch.label("GND", j2x - 5.08, j2y, "j2/gnd", 180)
    sch.label("PS2_CLK_HV", j2x - 5.08, j2y + 2.54, "j2/clk", 180)
    sch.label("PS2_DATA_HV", j2x - 5.08, j2y + 5.08, "j2/data", 180)

    # External 5 V entry.
    j3x, j3y = 165.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 5V IN",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 5 V for the PS/2 device: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # --- level shifters --------------------------------------------------------
    sch.text("BSS138 BIDIRECTIONAL LEVEL SHIFT (ONE PER LINE)", 20, 105, 2.5, "shift-heading", True)
    shifter(sch, "Q1", 40, 120, "PS2_CLK_LV", "PS2_CLK_HV", "PS/2 CLK line")
    shifter(sch, "Q2", 65, 120, "PS2_DATA_LV", "PS2_DATA_HV", "PS/2 DATA line")

    sch.passive(
        "Device:R", "R1", "10k", R0603, 90, 120, "3V3", "PS2_CLK_LV",
        description="CLK pull-up, 3.3 V side", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 104, 120, "EXT_5V", "PS2_CLK_HV",
        description="CLK pull-up, 5 V side", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 118, 120, "3V3", "PS2_DATA_LV",
        description="DATA pull-up, 3.3 V side", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 132, 120, "EXT_5V", "PS2_DATA_HV",
        description="DATA pull-up, 5 V side", fields=resistor_fields("RC0603FR-0710KL"),
    )
    # Device-driven lines pass 100R series resistors per the line rule.
    sch.passive(
        "Device:R", "R5", "100R", R0603, 146, 120, "PS2_CLK_LV", "PS2_CLK",
        description="Series protection on the device-driven CLK line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R6", "100R", R0603, 160, 120, "PS2_DATA_LV", "PS2_DATA",
        description="Series protection on the bidirectional DATA line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    sch.text("DECOUPLING", 20, 138, 2.5, "decoup-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 152, "EXT_5V", "GND",
        description="PS/2 device supply decoupling at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 44, 152, "EXT_5V", "GND",
        description="Bulk reservoir for keyboard inrush/scan current on the 5 V feed",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 58, 152, "3V3", "GND",
        description="Module decoupling on the 3.3 V pull-up rail",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 80, 152)
    sch.power_flag("#FLG02", "GND", 94, 152)
    sch.power_flag("#FLG03", "EXT_5V", 108, 152)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 PS2_CLK   2 PS2_DATA   3 NC   4 NC    5 GND   6 3V3\n"
        "7 NC        8 NC         9 NC   10 NC   11 GND  12 3V3\n"
        "Both lines are open-collector: drive the FPGA pin low or release it (never drive high).",
        20, 172, 1.15, "pinmap", True,
    )
    sch.text(
        "NOTES\n"
        "- HDL: instantiate the ps2_rx core from hdl/ (11-bit frames: start, 8 data LSB-first,\n"
        "  odd parity, stop; device clocks, host samples on falling CLK edge).\n"
        "- ESD: PS/2 is a hot-plugged human-touched connector. Rev-A layout should add a TVS\n"
        "  array (e.g. PESD5V0 class) on CLK/DATA/5V at J2; the host-side PMOD ESD diodes\n"
        "  protect the FPGA but not this module's 5 V side.\n"
        "- Some keyboards run at 3.3 V; that is device-specific and NOT relied on here.",
        20, 192, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#16 PS/2 keyboard/mouse, level L3, PS/2 clock/data",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
