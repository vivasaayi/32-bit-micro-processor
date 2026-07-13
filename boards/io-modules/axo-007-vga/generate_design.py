#!/usr/bin/env python3
"""Generate the AXO-007 VGA output dual-PMOD module design.

Catalog entry #7 (L4, RGB + HSYNC/VSYNC) in boards/io-modules/README.md.
The classic FPGA rite of passage: 4:4:4 RGB through three 4-bit
binary-weighted resistor DACs into a DE-15 (HD15 "VGA") socket. 14 signals,
so it spans TWO adjacent host PMODs like the camera (axs-050) and the
7-seg (axo-002): J1 = RED/GREEN nibbles, J3 = BLUE nibble + HS/VS.

DAC math (stated per spec in README.md too): each color drives 3.3 V CMOS
levels through 511R / 1.02k / 2.05k / 4.12k (bit 3 = MSB down to bit 0).
All-ones Thevenin source: Req = 511 || 1020 || 2050 || 4120 = 272.6R,
Veq = 3.3 V, so into the monitor's 75R termination
Vfs = 3.3 * 75 / (75 + 272.6) = 0.711 V ~ the 0.7 V VGA full scale.
Task catalog asked for "E96 512R"; 512 is not an E96 value - the E96 value
is 511R (RC0603FR-07511RL), a 0.2% deviation, used here and documented.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-007-vga"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
DE15_FOOTPRINT = (
    "Connector_Dsub:DSUB-15-HD_Socket_Horizontal_P2.29x2.54mm_"
    "EdgePinOffset8.35mm_Housed_MountingHolesOffset10.89mm"
)
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

# (bit, value, Yageo MPN) - binary-weighted ladder, MSB first.
DAC_BITS = [
    (3, "511R", "RC0603FR-07511RL"),
    (2, "1.02k", "RC0603FR-071K02L"),
    (1, "2.05k", "RC0603FR-072K05L"),
    (0, "4.12k", "RC0603FR-074K12L"),
]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-007 VGA Output Dual-PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #7 - level L4 (video timing from scratch)",
            "Spans TWO adjacent host PMODs: J1 = RED3-0/GRN3-0, J3 = BLU3-0 + HS/VS",
            "4-bit R-ladder DACs: 511R/1.02k/2.05k/4.12k -> 0.711 V full scale into 75R",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    de15 = sch.use_symbol("Connector", "DE15_Socket_HighDensity_MountingHoles")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("VGA OUTPUT: 4:4:4 R-LADDER DAC (DUAL PMOD)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Video timing from scratch (vga_timing HDL core): 640x480@60 needs 25.175 MHz - the ECP5's\n"
        "25 MHz oscillator is within stock monitor tolerance. Each color is a 4-bit binary-weighted DAC:\n"
        "3.3 V through 511R/1.02k/2.05k/4.12k (E96, 1%) sums into the monitor's 75R termination.\n"
        "All-ones: Req = 511||1020||2050||4120 = 272.6R, so Vfs = 3.3 x 75/(75+272.6) = 0.711 V = VGA\n"
        "full scale (0.7 V). 4096 colors. HS/VS are 3.3 V CMOS through 100R (monitors accept 3.3 V).",
        20, 32, 1.25, "heading-note",
    )

    # PMOD A: RED and GREEN nibbles (Type 1 GPIO usage, host-driven).
    sch.pmod_plug("J1", 45.72, 62, {
        1: "RED3",
        2: "RED2",
        3: "RED1",
        4: "RED0",
        5: "GND",
        6: "3V3",
        7: "GRN3",
        8: "GRN2",
        9: "GRN1",
        10: "GRN0",
        11: "GND",
        12: "3V3",
    }, value="PMOD A: RED/GREEN")

    # PMOD B: BLUE nibble + syncs.
    sch.pmod_plug("J3", 45.72, 97, {
        1: "BLU3",
        2: "BLU2",
        3: "BLU1",
        4: "BLU0",
        5: "GND",
        6: "3V3",
        7: "HS",
        8: "VS",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    }, value="PMOD B: BLUE/SYNC")

    # DE-15 high-density female socket (the VGA connector).
    j2x, j2y = 215.0, 78.0
    sch.component(
        de15, "J2", "VGA DE-15 SOCKET", DE15_FOOTPRINT, "",
        "High-density DSUB-15 female socket, right angle (VGA)",
        [str(p) for p in range(1, 16)] + ["SH"], j2x, j2y,
        fields={
            "Manufacturer": "Amphenol CS",
            "MPN": "L77HDE15SD1CH4F",
        },
    )
    # Left column: pins 6,1,7,2,8,3,9,4,10,5 top-down (local y 12.7 .. -10.16).
    left_pins = {
        6: "GND", 1: "VGA_R", 7: "GND", 2: "VGA_G", 8: "GND",
        3: "VGA_B", 9: None, 4: None, 10: "GND", 5: "GND",
    }
    left_local_y = {6: 12.7, 1: 10.16, 7: 7.62, 2: 5.08, 8: 2.54,
                    3: 0.0, 9: -2.54, 4: -5.08, 10: -7.62, 5: -10.16}
    for pin, net in left_pins.items():
        px, py = j2x - 7.62, j2y - left_local_y[pin]
        if net is None:
            sch.no_connect(px, py, f"j2/pin{pin}")
        else:
            sch.label(net, px, py, f"j2/pin{pin}", 180)
    # Right column: pins 11-15 (local y 10.16, 5.08, 0, -5.08, -10.16).
    right_pins = {11: None, 12: None, 13: "HS_OUT", 14: "VS_OUT", 15: None}
    right_local_y = {11: 10.16, 12: 5.08, 13: 0.0, 14: -5.08, 15: -10.16}
    for pin, net in right_pins.items():
        px, py = j2x + 7.62, j2y - right_local_y[pin]
        if net is None:
            sch.no_connect(px, py, f"j2/pin{pin}")
        else:
            sch.label(net, px, py, f"j2/pin{pin}")
    sch.label("GND", j2x, j2y + 17.78, "j2/shield")

    sch.text("BINARY-WEIGHTED DAC LADDERS (0.7 V INTO THE MONITOR'S 75R)", 20, 118, 2.5,
             "dac-heading", True)
    ref = 1
    for color, prefix, sum_net, row_y in (
        ("RED", "RED", "VGA_R", 130.0),
        ("GREEN", "GRN", "VGA_G", 146.0),
        ("BLUE", "BLU", "VGA_B", 162.0),
    ):
        for col, (bit, value, mpn) in enumerate(DAC_BITS):
            sch.passive(
                "Device:R", f"R{ref}", value, R0603, 30 + 15.24 * col, row_y,
                f"{prefix}{bit}", sum_net,
                description=f"{color} DAC bit {bit} ({'MSB' if bit == 3 else '2^' + str(bit)})",
                fields=resistor_fields(mpn),
            )
            ref += 1
    sch.passive(
        "Device:R", "R13", "100R", R0603, 100, 130, "HS", "HS_OUT",
        description="HSYNC series resistor (edge-rate/short protection into the cable)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R14", "100R", R0603, 100, 146, "VS", "VS_OUT",
        description="VSYNC series resistor",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 115, 130, "3V3", "GND",
        description="Rail decoupling at the connector",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.power_flag("#FLG01", "3V3", 130, 130)
    sch.power_flag("#FLG02", "GND", 144, 130)

    sch.text(
        "ESD NOTE: the VGA cable is a human-handled connector. The series ladder resistors\n"
        "(273R+ to any FPGA pin) and the host PMOD socket's own 200R + clamp diodes are the\n"
        "protection budget; no stock 6-ch 75R-video TVS array exists, so a dedicated video\n"
        "ESD array is deferred to a layout-stage part pick. Shield SH is tied to GND.\n"
        "DDC (pins 12/15) unwired: no EDID - monitors fall back to analog-timing detection.",
        150, 156, 1.15, "esd-note",
    )

    sch.text(
        "PMOD PIN MAPS (HOST VIEWPOINT, ALL HOST-DRIVEN)\n"
        "J1 (PMOD A): 1 RED3  2 RED2  3 RED1  4 RED0  5 GND  6 3V3\n"
        "             7 GRN3  8 GRN2  9 GRN1  10 GRN0  11 GND  12 3V3\n"
        "J3 (PMOD B): 1 BLU3  2 BLU2  3 BLU1  4 BLU0  5 GND  6 3V3\n"
        "             7 HS  8 VS  9 NC  10 NC  11 GND  12 3V3\n"
        "DE-15: 1 R  2 G  3 B  13 HS  14 VS  5-8/10 GND  4/9/11/12/15 NC.",
        20, 186, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#7 VGA output, level L4, 4:4:4 RGB + HS/VS (dual PMOD)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
