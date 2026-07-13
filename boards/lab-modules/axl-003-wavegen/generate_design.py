#!/usr/bin/env python3
"""Generate the AXL-003 fast waveform generator PMOD module design.

Catalog entry #3 (L4, instruments) in boards/lab-modules/README.md. 8-bit
R-2R ladder DAC (R = 1k, 2R = 2k, 1% 0603) driven directly by the host on
PMOD 1-4/7-10, buffered by an OPA356 unity follower (the review-recommended
R-2R buffer), out through 100R to a header and BNC.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-003-wavegen"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
OPA356_DS = "https://www.ti.com/lit/ds/symlink/opa356.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-003 Fast Waveform Generator PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #3 - level L4 (dds_fast phase-accumulator DDS)",
            "8-bit R-2R ladder (1k/2k 1%) host-driven on PMOD 1-4/7-10, no series R needed",
            "OPA356 unity buffer -> 100R -> header + BNC; 0-3.3 V full scale",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    opa356 = sch.use_symbol("Amplifier_Operational", "OPA356xxD")
    sch.use_symbol("Connector", "Conn_Coaxial")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("FAST WAVEFORM GENERATOR (8-BIT R-2R DAC)", 20, 18, 2.5, "heading", True)
    sch.text(
        "DDS at MHz rates where the MCP4725 lab (axo-010) tops out at audio: the dds_fast core\n"
        "updates D0-D7 at a 25 MHz sample clock -> ~10 MHz usable output (>=2.5 samples/cycle\n"
        "plus the ladder/buffer settling). R-2R accuracy lesson: with 1% resistors the MSB leg\n"
        "error can reach ~2 LSB of an 8-bit scale - measure INL/DNL against AXL-002 and see why\n"
        "real DACs use trimmed or intrinsically-matched networks.",
        20, 30, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO), all host-driven: no series resistors on D0-D7.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "D0", 2: "D1", 3: "D2", 4: "D3", 5: "GND", 6: "3V3",
        7: "D4", 8: "D5", 9: "D6", 10: "D7", 11: "GND", 12: "3V3",
    })

    # R-2R ladder: 2k legs D_i -> LAD_i, 1k chain LAD_i -> LAD_i+1, 2k LSB
    # terminator LAD0 -> GND. Output node = LAD7 (MSB end).
    sch.text("R-2R LADDER (R = 1k, 2R = 2k, 16 RESISTORS)", 20, 100, 2.5, "ladder-heading", True)
    for i in range(8):
        sch.passive(
            "Device:R", f"R{i + 1}", "2k 1%", R0603, 26 + 13 * i, 115,
            f"D{i}", f"LAD{i}",
            description=f"R-2R bit leg for D{i} (2R)",
            fields=resistor_fields("RC0603FR-072KL"),
        )
    for i in range(7):
        sch.passive(
            "Device:R", f"R{i + 9}", "1k 1%", R0603, 26 + 13 * i, 132,
            f"LAD{i}", f"LAD{i + 1}",
            description=f"R-2R chain resistor LAD{i} -> LAD{i + 1} (R)",
            fields=resistor_fields("RC0603FR-071KL"),
        )
    sch.passive(
        "Device:R", "R16", "2k 1%", R0603, 26 + 13 * 7, 132, "LAD0", "GND",
        description="R-2R LSB terminator (2R to GND)",
        fields=resistor_fields("RC0603FR-072KL"),
    )

    # Unity buffer: OPA356, +in from the ladder, -in tied to the output.
    u1x, u1y = 165.0, 70.0
    sch.component(
        opa356, "U1", "OPA356", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", OPA356_DS,
        "200 MHz CMOS rail-to-rail op-amp, unity buffer on the ladder output",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "OPA356AIDR"},
    )
    sch.label("LAD7", u1x - 7.62, u1y - 2.54, "u1/inp", 180)
    sch.label("WAVE_BUF", u1x - 7.62, u1y + 2.54, "u1/inn", 180)
    sch.label("WAVE_BUF", u1x + 7.62, u1y, "u1/out")
    sch.label("3V3", u1x - 2.54, u1y - 7.62, "u1/vp")
    sch.label("GND", u1x - 2.54, u1y + 7.62, "u1/vm")

    sch.passive(
        "Device:R", "R17", "100R", R0603, 190, 70, "WAVE_BUF", "WAVE_OUT",
        description="Series back-termination / short-circuit protection on the output",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    # Outputs: header + BNC in parallel.
    j2x, j2y = 220.0, 65.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "WAVE OUT",
        "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "",
        "Waveform output header: 1 signal, 2 GND (parallel with the BNC)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x2 vertical 2.54 mm male pin header"},
    )
    sch.label("WAVE_OUT", j2x - 5.08, j2y, "j2/sig", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    j3x, j3y = 220.0, 82.0
    sch.component(
        "Connector:Conn_Coaxial", "J3", "BNC",
        "Connector_Coaxial:BNC_Amphenol_B6252HB-NPP3G-50_Horizontal",
        "https://www.amphenolrf.com/b6252hb-npp3g-50.html",
        "BNC output, parallel with J2 (stock footprint verified)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Amphenol RF", "MPN": "B6252HB-NPP3G-50"},
    )
    sch.label("WAVE_OUT", j3x - 5.08, j3y, "j3/sig", 180)
    sch.label("GND", j3x, j3y + 5.08, "j3/gnd")

    sch.text("DECOUPLING", 20, 150, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 26, 163, "3V3", "GND",
        description="U1 op-amp decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 40, 163, "3V3", "GND",
        description="U1 bulk decoupling (fast edges into capacitive loads)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 56, 163)
    sch.power_flag("#FLG02", "GND", 70, 163)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL HOST-DRIVEN)\n"
        "1 D0   2 D1   3 D2   4 D3   5 GND   6 3V3\n"
        "7 D4   8 D5   9 D6   10 D7  11 GND  12 3V3\n"
        "Full scale 0-3.3 V at the ladder; ~10 MHz usable at a 25 MHz update rate.",
        20, 182, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#3 fast waveform generator, level L4, 8-bit parallel out",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
