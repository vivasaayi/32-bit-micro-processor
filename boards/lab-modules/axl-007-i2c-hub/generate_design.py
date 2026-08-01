#!/usr/bin/env python3
"""Generate the AXL-007 I2C hub PMOD module design.

Catalog entry #7 (L3, adapters) in boards/lab-modules/README.md. TCA9548A
8-channel I2C mux: upstream = PMOD I2C (3/4 + 9/10 repeat, jumpered
pull-ups), downstream channels 0-3 = 4x Qwiic sockets, each with its OWN
fixed 4.7k pull-up pair (a muxed segment floats when deselected - nothing
else can hold it up). Channels 4-7 unused (no_connect, documented).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-007-i2c-hub"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
QWIIC_FP = "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
TCA_DS = "https://www.ti.com/lit/ds/symlink/tca9548a.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-007 I2C Hub PMOD Module (TCA9548A)",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #7 - level L3 (why muxes exist / address clashes)",
            "Upstream: PMOD Type 6 ext (3/4 + 9/10), ~RESET host-driven on PMOD 2",
            "Downstream ch0-3 -> Qwiic, each with its own fixed 4.7k pull-up pair",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    tca = sch.use_symbol("Interface_Expansion", "TCA9548APWR")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("I2C HUB - TCA9548A 8-CHANNEL MUX (4 USED)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Solves address clashes when a class chains many identical modules: select a channel\n"
        "by writing one control byte to 0x70, then talk to the device behind it. EVERY\n"
        "downstream segment carries its own fixed 4.7k pull-up pair - a deselected mux segment\n"
        "is electrically floating, so it cannot borrow the upstream pull-ups (the lesson).\n"
        "Upstream pull-ups sit behind JP1/JP2 as usual. A0-A2 strapped to GND: address 0x70.\n"
        "Channels 4-7 are left unconnected in rev 1 (4x Qwiic fits the 20 mm outline).",
        20, 30, 1.25, "heading-note",
    )

    # PMOD Type 6 extended: pin 2 = ~RESET (host-driven, direct).
    sch.pmod_plug("J1", 45.72, 80, {
        1: None, 2: "RESET_N", 3: "SCL", 4: "SDA", 5: "GND", 6: "3V3",
        7: None, 8: None, 9: "SCL", 10: "SDA", 11: "GND", 12: "3V3",
    })

    # TCA9548A.
    u1x, u1y = 120.0, 90.0
    sch.component(
        tca, "U1", "TCA9548APWR", "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", TCA_DS,
        "8-channel I2C switch with reset, address 0x70",
        [str(pin) for pin in range(1, 25)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "TCA9548APWR"},
    )
    sch.label("SCL", u1x - 10.16, u1y - 17.78, "u1/scl", 180)
    sch.label("SDA", u1x - 10.16, u1y - 15.24, "u1/sda", 180)
    sch.label("RESET_N", u1x - 10.16, u1y - 5.08, "u1/reset", 180)
    sch.label("GND", u1x - 10.16, u1y + 7.62, "u1/a2", 180)
    sch.label("GND", u1x - 10.16, u1y + 10.16, "u1/a1", 180)
    sch.label("GND", u1x - 10.16, u1y + 12.7, "u1/a0", 180)
    sch.label("3V3", u1x, u1y - 22.86, "u1/vcc")
    sch.label("GND", u1x, u1y + 25.4, "u1/gnd")
    # Downstream channels 0-3.
    for n in range(4):
        sch.label(f"SC{n}", u1x + 10.16, u1y - 17.78 + 5.08 * n, f"u1/sc{n}")
        sch.label(f"SD{n}", u1x + 10.16, u1y - 15.24 + 5.08 * n, f"u1/sd{n}")
    # Channels 4-7 unused.
    for n in range(4):
        sch.no_connect(u1x + 10.16, u1y + 2.54 + 5.08 * n, f"u1/sc{n + 4}")
        sch.no_connect(u1x + 10.16, u1y + 5.08 + 5.08 * n, f"u1/sd{n + 4}")

    # 4x Qwiic downstream sockets.
    for n in range(4):
        ref = f"J{n + 2}"
        jx, jy = 170.0, 62.0 + 20.0 * n
        sch.component(
            "Connector_Generic:Conn_01x04", ref, f"QWIIC CH{n}", QWIIC_FP,
            "https://www.sparkfun.com/qwiic",
            f"Qwiic socket on mux channel {n}: 1 GND, 2 3V3, 3 SDA, 4 SCL",
            ["1", "2", "3", "4"], jx, jy,
            fields={"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)"},
        )
        sch.label("GND", jx - 5.08, jy - 2.54, f"{ref.lower()}/gnd", 180)
        sch.label("3V3", jx - 5.08, jy, f"{ref.lower()}/3v3", 180)
        sch.label(f"SD{n}", jx - 5.08, jy + 2.54, f"{ref.lower()}/sda", 180)
        sch.label(f"SC{n}", jx - 5.08, jy + 5.08, f"{ref.lower()}/scl", 180)

    sch.text("PULL-UPS (UPSTREAM JUMPERED, DOWNSTREAM FIXED PER CHANNEL), RESET, DECOUPLING",
             20, 150, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 26, 165, "3V3", "SDA_PU",
        description="Upstream SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 39, 165, "3V3", "SCL_PU",
        description="Upstream SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    jp1x, jp1y = 55.0, 161.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut when the host or another chained module provides the upstream SDA pull-up",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 55.0, 169.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut when the host or another chained module provides the upstream SCL pull-up",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    for n in range(4):
        sch.passive(
            "Device:R", f"R{3 + 2 * n}", "4.7k", R0603, 72 + 13 * n, 165, "3V3", f"SD{n}",
            description=f"Channel {n} SDA pull-up (fixed: a deselected segment floats otherwise)",
            fields=resistor_fields("RC0603FR-074K7L"),
        )
        sch.passive(
            "Device:R", f"R{4 + 2 * n}", "4.7k", R0603, 72 + 13 * n, 180, "3V3", f"SC{n}",
            description=f"Channel {n} SCL pull-up (fixed)",
            fields=resistor_fields("RC0603FR-074K7L"),
        )
    sch.passive(
        "Device:R", "R11", "10k", R0603, 128, 165, "3V3", "RESET_N",
        description="~RESET pull-up: hub out of reset until the host drives PMOD 2 low",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 141, 165, "3V3", "GND",
        description="U1 decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 10V X7R", C0603, 154, 165, "3V3", "GND",
        description="Module bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 170, 165)
    sch.power_flag("#FLG02", "GND", 184, 165)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 NC    2 ~RESET   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC    8 NC       9 SCL   10 SDA  11 GND  12 3V3\n"
        "Mux address 0x70 (A0-A2 = GND). Channels 4-7 unconnected in rev 1.",
        205, 70, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#7 I2C hub (TCA9548A), level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
