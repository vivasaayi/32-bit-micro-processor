#!/usr/bin/env python3
"""Generate the AXS-050 OV7670 camera carrier dual-PMOD module design.

Catalog entry #50 (L5, parallel DVP) in boards/sensor-modules/README.md - the
flagship. Carrier for the common 18-pin OV7670 breakout (no FIFO). The 8-bit
parallel pixel bus plus sync/clock/SCCB signals need TWO PMOD sockets on the
ECP5 host: J1 carries D0-D7, J3 carries PCLK/XCLK/HREF/VSYNC and SCCB/control.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-050-camera"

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
        title="AXS-050 OV7670 Camera Carrier Dual-PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #50 - level L5 (parallel DVP capture, SCCB config)",
            "Spans TWO adjacent host PMODs: J1 = D0-D7, J3 = clocks/sync/SCCB/control",
            "All camera-driven lines (D0-D7, PCLK, HREF, VSYNC) pass series 100R",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_02x09_Odd_Even")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("OV7670 CAMERA CARRIER (DUAL PMOD)", 20, 18, 2.5, "heading", True)
    sch.text(
        "The flagship: capture live video into the FPGA. Feed XCLK (24 MHz from a fabric PLL),\n"
        "configure the sensor over SCCB (I2C-compatible, address 0x21), then sample D0-D7 on\n"
        "PCLK edges gated by HREF, framed by VSYNC. Requires BOTH adjacent PMOD sockets on the\n"
        "ECP5 host. WARNING: 18-pin OV7670 breakout pinouts are mostly-but-not-always identical -\n"
        "verify your board's silkscreen against the J2 map before fitting.",
        20, 30, 1.25, "heading-note",
    )

    # PMOD A: 8-bit pixel data (all camera-driven, via 100R).
    sch.pmod_plug("J1", 45.72, 60, {
        1: "D0",
        2: "D1",
        3: "D2",
        4: "D3",
        5: "GND",
        6: "3V3",
        7: "D4",
        8: "D5",
        9: "D6",
        10: "D7",
        11: "GND",
        12: "3V3",
    }, value="PMOD A: DATA")

    # PMOD B: clocks, sync, SCCB, control.
    sch.pmod_plug("J3", 45.72, 95, {
        1: "PCLK",
        2: "XCLK",
        3: "HREF",
        4: "VSYNC",
        5: "GND",
        6: "3V3",
        7: "SIOC",
        8: "SIOD",
        9: "RESET_N",
        10: "PWDN",
        11: "GND",
        12: "3V3",
    }, value="PMOD B: CTRL")

    # OV7670 breakout socket: 2x9, 2.54 mm. KiCad odd/even numbering matches the
    # common breakout's own odd/even pin numbering (pin 1 = 3.3V, pin 2 = GND, ...).
    j2x, j2y = 130.0, 75.0
    sch.component(
        "Connector_Generic:Conn_02x09_Odd_Even", "J2", "OV7670 SOCKET (2x9)",
        "Connector_PinSocket_2.54mm:PinSocket_2x09_P2.54mm_Vertical", "",
        "Socket for the common 18-pin OV7670 breakout (no FIFO)",
        [str(pin) for pin in range(1, 19)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 2x9 pin socket 2.54 mm",
            "PlugIn": "OV7670 breakout, 18-pin no-FIFO variant (3.3 V)",
        },
    )
    # Odd pins on the left (x-5.08), even pins on the right (x+7.62); rows top down.
    left = [
        ("3V3", "vcc"), ("SIOC", "sioc"), ("CAM_VSYNC", "vsync"),
        ("CAM_PCLK", "pclk"), ("CAM_D7", "d7"), ("CAM_D5", "d5"),
        ("CAM_D3", "d3"), ("CAM_D1", "d1"), ("RESET_N", "reset"),
    ]
    right = [
        ("GND", "gnd"), ("SIOD", "siod"), ("CAM_HREF", "href"),
        ("XCLK", "xclk"), ("CAM_D6", "d6"), ("CAM_D4", "d4"),
        ("CAM_D2", "d2"), ("CAM_D0", "d0"), ("PWDN", "pwdn"),
    ]
    for row, ((lnet, lname), (rnet, rname)) in enumerate(zip(left, right)):
        y = j2y - 10.16 + 2.54 * row
        sch.label(lnet, j2x - 5.08, y, f"j2/{lname}", 180)
        sch.label(rnet, j2x + 7.62, y, f"j2/{rname}")

    sch.text("SERIES PROTECTION ON CAMERA-DRIVEN LINES", 20, 115, 2.5, "series-heading", True)
    for index in range(8):
        sch.passive(
            "Device:R", f"R{index + 1}", "100R", R0603, 30 + 14 * index, 130,
            f"CAM_D{index}", f"D{index}",
            description=f"Series protection on the camera-driven D{index} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    for offset, (raw, cooked, what) in enumerate(
        (("CAM_PCLK", "PCLK", "pixel clock"),
         ("CAM_HREF", "HREF", "line valid"),
         ("CAM_VSYNC", "VSYNC", "frame sync")),
    ):
        sch.passive(
            "Device:R", f"R{9 + offset}", "100R", R0603, 30 + 14 * (8 + offset), 130,
            raw, cooked,
            description=f"Series protection on the camera-driven {what} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )

    sch.text("SCCB PULL-UPS, CONTROL STRAPS, AND DECOUPLING", 20, 145, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R12", "4.7k", R0603, 30, 160, "3V3", "SIOC",
        description="SCCB clock pull-up (SCCB is I2C-compatible; no jumper - bus is dedicated)",
        fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R13", "4.7k", R0603, 44, 160, "3V3", "SIOD",
        description="SCCB data pull-up",
        fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R14", "10k", R0603, 58, 160, "3V3", "RESET_N",
        description="RESET_N pull-up: camera out of reset until the host drives it low",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R15", "10k", R0603, 72, 160, "PWDN", "GND",
        description="PWDN pull-down: camera powered up until the host drives PWDN high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 160, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 100, 160, "3V3", "GND",
        description="Sensor core/analog bulk reservoir at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 118, 160)
    sch.power_flag("#FLG02", "GND", 132, 160)

    sch.text(
        "PMOD PIN MAPS (HOST VIEWPOINT)\n"
        "J1 (PMOD A): 1 D0  2 D1  3 D2  4 D3  5 GND  6 3V3  7 D4  8 D5  9 D6  10 D7  11 GND  12 3V3\n"
        "J3 (PMOD B): 1 PCLK  2 XCLK  3 HREF  4 VSYNC  5 GND  6 3V3  7 SIOC  8 SIOD\n"
        "             9 RESET_N  10 PWDN  11 GND  12 3V3\n"
        "XCLK: host-driven 24 MHz (fabric PLL). PCLK/HREF/VSYNC/D0-D7: camera-driven via 100R.\n"
        "SCCB = I2C-compatible, 7-bit address 0x21, 100 kHz; RESET_N idles high, PWDN idles low.",
        20, 182, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#50 OV7670 camera carrier, level L5, parallel DVP (dual PMOD)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
