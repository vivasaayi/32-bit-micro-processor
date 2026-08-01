#!/usr/bin/env python3
"""Generate the AXS-044 PMS5003 particulate-matter carrier PMOD module design.

Catalog entry #44 (L3, UART) in boards/sensor-modules/README.md. Carrier for
the Plantower PMS5003: 5 V-powered (fan!) with 3.3 V UART logic. External 5 V
enters on a screw terminal; the PMOD stays strictly 3.3 V.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-044-particulate"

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
        title="AXS-044 PMS5003 Particulate Matter Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #44 - level L3 (UART, 32-byte binary frames)",
            "PMS5003 is 5 V powered (fan): external 5 V on J3, GND common with the PMOD",
            "PMS5003 UART/SET/RESET logic is 3.3 V: safe to wire to the PMOD directly",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_02x05_Odd_Even")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("PMS5003 PARTICULATE MATTER CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "Laser-scattering PM1.0/PM2.5/PM10 sensor. 9600-baud UART, fixed 32-byte frames with\n"
        "a 16-bit checksum. SET (sleep) and RESET are host-controllable on PMOD pins 1 and 7,\n"
        "both pulled up on-module so the sensor runs if the host leaves them alone.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "WARNING 1: THE PMS5003 REQUIRES EXTERNAL 5 V ON J3 (fan draws ~100 mA).\n"
        "The PMOD 3V3 rail does not power it; J3 ground is common with the PMOD ground.\n"
        "WARNING 2: J2 pin numbering. J2 is a 1.27 mm 2x5 header wired so that KiCad pad N =\n"
        "PMS5003 connector pin N (1 VCC, 2 VCC, 3 GND, 4 GND, 5 RESET, 6 NC, 7 RX, 8 NC,\n"
        "9 TX, 10 SET). The PMS5003 mates via its supplied cable; before fab, verify this\n"
        "pad-N-to-pin-N assumption against the physical connector and cable orientation.",
        20, 48, 1.4, "warnings", True,
    )

    # PMOD Type 3 (UART) + SET on pin 1 and RESET_N on pin 7.
    sch.pmod_plug("J1", 45.72, 85, {
        1: "PM_SET",
        2: "TXD",
        3: "RXD",
        4: None,
        5: "GND",
        6: "3V3",
        7: "PM_RESET_N",
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # PMS5003 mating header (1.27 mm 2x5). Pad N = PMS5003 pin N (see warning).
    j2x, j2y = 120.0, 85.0
    sch.component(
        "Connector_Generic:Conn_02x05_Odd_Even", "J2", "PMS5003 (2x5 1.27mm)",
        "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Horizontal",
        "https://www.plantower.com/en/products_33/74.html",
        "PMS5003 header, pad N = sensor pin N: 1/2 VCC(5V), 3/4 GND, 5 RESET, 7 RX, 9 TX, 10 SET",
        [str(pin) for pin in range(1, 11)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1.27 mm 2x5 shrouded header matching the PMS5003 cable",
            "PlugIn": "Plantower PMS5003 (5 V supply, 3.3 V logic)",
        },
    )
    # Odd pins (1,3,5,7,9) on the left, even pins (2,4,6,8,10) on the right.
    sch.label("EXT_5V", j2x - 5.08, j2y - 5.08, "j2/1", 180)   # 1 VCC
    sch.label("EXT_5V", j2x + 7.62, j2y - 5.08, "j2/2")        # 2 VCC
    sch.label("GND", j2x - 5.08, j2y - 2.54, "j2/3", 180)      # 3 GND
    sch.label("GND", j2x + 7.62, j2y - 2.54, "j2/4")           # 4 GND
    sch.label("PM_RESET_N", j2x - 5.08, j2y, "j2/5", 180)      # 5 RESET
    sch.no_connect(j2x + 7.62, j2y, "j2/6")                    # 6 NC
    sch.label("TXD", j2x - 5.08, j2y + 2.54, "j2/7", 180)      # 7 RX (host TXD)
    sch.no_connect(j2x + 7.62, j2y + 2.54, "j2/8")             # 8 NC
    sch.label("PM_TX", j2x - 5.08, j2y + 5.08, "j2/9", 180)    # 9 TX
    sch.label("PM_SET", j2x + 7.62, j2y + 5.08, "j2/10")       # 10 SET

    # External 5 V entry.
    j3x, j3y = 170.0, 85.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 5V IN",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 5 V for the PMS5003: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    sch.text("LINE CONDITIONING, PULL-UPS, AND DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 130, "PM_TX", "RXD",
        description="Series protection on the sensor-driven UART TX line (3.3 V logic)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 130, "3V3", "PM_SET",
        description="SET pull-up: sensor runs (normal mode) when the host leaves pin 1 alone",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 130, "3V3", "PM_RESET_N",
        description="RESET pull-up: sensor out of reset when the host leaves pin 7 alone",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 72, 130, "EXT_5V", "GND",
        description="PMS5003 supply decoupling at the header",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 86, 130, "EXT_5V", "GND",
        description="Fan start-up bulk reservoir on the 5 V feed",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 104, 130)
    sch.power_flag("#FLG02", "GND", 118, 130)
    sch.power_flag("#FLG03", "EXT_5V", 132, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 3 UART + CONTROL, HOST VIEWPOINT)\n"
        "1 PM_SET     2 TXD (host out)   3 RXD (host in)   4 NC   5 GND   6 3V3\n"
        "7 PM_RESET_N 8 NC               9 NC              10 NC  11 GND  12 3V3\n"
        "9600 baud 8N1. Drive PM_SET low to sleep, PM_RESET_N low to reset; both idle high.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#44 PMS5003 particulate carrier, level L3, UART",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
