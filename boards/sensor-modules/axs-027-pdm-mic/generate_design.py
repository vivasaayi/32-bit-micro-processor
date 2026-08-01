#!/usr/bin/env python3
"""Generate the AXS-027 SPH0641LU4H-1 PDM microphone PMOD module design.

Catalog entry #27 (L4, PDM) in boards/sensor-modules/README.md. Uses the
Knowles SPH0641LU4H-1 (the catalog named the MP34DT06, which has no stock
KiCad assets; the SPH0641 is the same 1-bit-PDM/CIC-decimator lesson).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-027-pdm-mic"

SPH0641_DATASHEET = (
    "https://www.knowles.com/docs/default-source/model-downloads/sph0641lu4h-1-revb.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-027 SPH0641LU4H-1 PDM Microphone PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #27 - level L4 (PDM / CIC decimation)",
            "PMOD custom map: 1 DATA (mic-driven via 100R), 3 CLK (host-driven)",
            "JP1 SELECT strap: 1-2 GND = drive on clock-low half (default), 2-3 VDD",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    mic = sch.use_symbol("Sensor_Audio", "SPH0641LU4H-1")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("SPH0641LU4H-1 PDM MEMS MICROPHONE", 20, 20, 2.5, "heading", True)
    sch.text(
        "The CIC-filter lesson: the host drives CLK (1-3.2 MHz), the mic returns a 1-bit PDM\n"
        "stream, and the fabric builds the CIC decimator + droop-compensation FIR to recover PCM.\n"
        "Substitution: catalog listed the MP34DT06 (no stock KiCad assets); same lesson.",
        20, 32, 1.25, "heading-note",
    )

    # Custom PDM map documented in the README: only DATA and CLK are used.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "DATA",
        2: None,
        3: "CLK",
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

    u1x, u1y = 120.0, 70.0
    sch.component(
        mic, "U1", "SPH0641LU4H-1",
        "Sensor_Audio:Knowles_LGA-5_3.5x2.65mm", SPH0641_DATASHEET,
        "Digital PDM MEMS microphone, bottom port, -26 dBFS, 64.3 dB SNR, multi-mode",
        [str(pin) for pin in range(1, 6)], u1x, u1y,
        fields={"Manufacturer": "Knowles", "MPN": "SPH0641LU4H-1"},
    )
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("SEL", u1x + 10.16, u1y - 2.54, "u1/sel")
    sch.label("CLK", u1x + 10.16, u1y, "u1/clock")
    sch.label("MIC_DATA", u1x + 10.16, u1y + 2.54, "u1/data")

    sch.text("OUTPUT CONDITIONING AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "MIC_DATA", "DATA",
        description="Series protection on the microphone-driven PDM data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 44, 120, "3V3", "GND",
        description="VDD decoupling close to the microphone",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    # SELECT strap: which clock half-cycle this mic drives DATA in.
    jp1x, jp1y = 70.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "SELECT L/R", SJ3, "",
        "PDM slot select: 1-2 SELECT to GND = drive on clock-low half (default), "
        "2-3 SELECT to VDD = drive on clock-high half",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp1x - 5.08, jp1y, "jp1/low", 180)
    sch.label("3V3", jp1x + 5.08, jp1y, "jp1/high")
    sch.label("SEL", jp1x, jp1y + 3.81, "jp1/common")

    sch.power_flag("#FLG01", "3V3", 95, 120)
    sch.power_flag("#FLG02", "GND", 109, 120)

    sch.text(
        "PMOD PIN MAP (CUSTOM PDM, HOST IS CLOCK MASTER)\n"
        "1 DATA   2 NC   3 CLK   4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC   9 NC    10 NC   11 GND  12 3V3\n"
        "CLK 1-3.2 MHz standard mode (up to 4.8 MHz ultrasonic per datasheet).\n"
        "SELECT=GND: DATA is driven during the clock-LOW half-cycle and tri-stated during\n"
        "clock-high, so a second mic strapped to VDD can share the line (stereo PDM).\n"
        "Layout: bottom-side port hole, keep clear of paste and pour.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#27 SPH0641LU4H-1 PDM microphone, level L4, PDM",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
