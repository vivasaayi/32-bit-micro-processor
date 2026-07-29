#!/usr/bin/env python3
"""Generate the AXA-005 8-channel RC servo bank PMOD module design.

Catalog entry #5 (L2) in boards/actuator-modules/README.md. A 74HCT541 octal
buffer translates eight host-driven 3.3 V PWM lines up to 5 V logic levels (the
HCT TTL-input level-shift lesson) and fans them out to eight standard
SIG/V+/GND servo headers. Generating eight independent phase-aligned PWM
channels in fabric is the lesson - no PCA9685.

The buffer runs from its own AP2204K-5.0 LDO (U2) rather than directly from
VSERVO: the 74HCT541 is only rated 4.5-5.5 V recommended supply, so a 6 V
servo pack would run it out of spec (and would push the JP1-cut enable pull-up
above the input abs-max of VCC+0.5 V). Servos keep the full 5-6 V VSERVO rail;
only the logic sees the regulated 5 V.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-005-servo-bank"

HCT541_DATASHEET = "https://www.ti.com/lit/ds/symlink/sn74hct541.pdf"
AP2204_DATASHEET = "https://www.diodes.com/assets/Datasheets/AP2204.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SERVO_HDR = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-005 8-Channel RC Servo Bank PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #5 - level L2 (8x independent fabric PWM)",
            "Servo power VSERVO 5-6 V on J3 screw terminal - NEVER through the PMOD",
            "74HCT541 runs from a local 5 V LDO (U2); TTL inputs accept 3.3 V = level-shift lesson",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    hct541 = sch.use_symbol("74xx", "74HCT541")
    ap2204 = sch.use_symbol("Regulator_Linear", "AP2204K-5.0")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("8-CHANNEL RC SERVO BANK", 20, 20, 2.5, "heading", True)
    sch.text(
        "PWM lesson: eight INDEPENDENT phase-aligned 50 Hz servo channels generated in fabric\n"
        "(deliberately no PCA9685). The 74HCT541 runs from the regulated 5 V rail V5BUF: its\n"
        "TTL-threshold inputs (VIH 2.0 V) accept the host's 3.3 V CMOS levels while its outputs\n"
        "swing to 5 V - that is the 3.3 V -> 5 V level-shift lesson. JP1 (bridged) grounds\n"
        "~OE1/~OE2; cut it to force all outputs hi-Z (R17 then pulls the enables to V5BUF).",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "SERVO POWER: VSERVO = 5-6 V ON J3 ONLY, NEVER A 2S PACK DIRECTLY (abs max here is\n"
        "the AP2204K's 24 V input, but servos are the real 6 V limit). U2 regulates VSERVO down\n"
        "to 5 V for the buffer, because the 74HCT541's RECOMMENDED supply is only 4.5-5.5 V -\n"
        "feeding it 6 V directly was out of spec. Servos still get the full VSERVO rail.\n"
        "Bulk capacitor quality matters: eight stalling servos brown out thin rails.",
        20, 52, 1.4, "vservo-warning", True,
    )

    # PMOD Type 1 (GPIO), all eight lines host-driven into HCT inputs.
    sch.pmod_plug("J1", 45.72, 85, {
        1: "PWM1",
        2: "PWM2",
        3: "PWM3",
        4: "PWM4",
        5: "GND",
        6: "3V3",
        7: "PWM5",
        8: "PWM6",
        9: "PWM7",
        10: "PWM8",
        11: "GND",
        12: "3V3",
    })

    # 74HCT541: A0-A7 inputs left, Y0-Y7 outputs right, G1/G2 enables bottom-left.
    u1x, u1y = 120.0, 80.0
    sch.component(
        hct541, "U1", "74HCT541",
        "Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm",
        HCT541_DATASHEET,
        "Octal buffer/driver, 3-state, TTL-threshold inputs",
        [str(pin) for pin in range(1, 21)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "SN74HCT541DW"},
    )
    for channel in range(8):
        # A0..A7 at local (-12.7, 12.7 - 2.54*n); Y0..Y7 at (12.7, same).
        py = 12.7 - 2.54 * channel
        sch.label(f"PWM{channel + 1}", u1x - 12.7, u1y - py, f"u1/a{channel}", 180)
        sch.label(f"BUF{channel + 1}", u1x + 12.7, u1y - py, f"u1/y{channel}")
    sch.label("OE_N", u1x - 12.7, u1y + 10.16, "u1/g1", 180)
    sch.label("OE_N", u1x - 12.7, u1y + 12.7, "u1/g2", 180)
    sch.label("V5BUF", u1x, u1y - 20.32, "u1/vcc")
    sch.label("GND", u1x, u1y + 20.32, "u1/gnd")

    # U2: 5 V LDO feeding ONLY the buffer. The 74HCT541 recommended supply is
    # 4.5-5.5 V, so it must not sit directly on a 6 V servo pack.
    u2x, u2y = 165.0, 140.0
    sch.component(
        ap2204, "U2", "AP2204K-5.0",
        "Package_TO_SOT_SMD:SOT-23-5",
        AP2204_DATASHEET,
        "5 V 150 mA LDO: regulates VSERVO down to the 74HCT541 logic rail",
        ["1", "2", "3", "5"], u2x, u2y,
        fields={"Manufacturer": "Diodes Incorporated", "MPN": "AP2204K-5.0TRG1"},
    )
    sch.label("VSERVO", u2x - 7.62, u2y - 2.54, "u2/vin", 180)
    sch.label("VSERVO", u2x - 7.62, u2y, "u2/en", 180)
    sch.label("GND", u2x, u2y + 7.62, "u2/gnd")
    sch.label("V5BUF", u2x + 7.62, u2y - 2.54, "u2/vout")

    # Output-enable jumper: bridged = enabled; cut to force outputs hi-Z.
    jp1x, jp1y = 150.0, 110.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "OUTPUT ENABLE", SJ2, "",
        "Bridged: ~OE1/~OE2 grounded, outputs enabled. Cut: R17 pulls enables high, outputs hi-Z",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("OE_N", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("GND", jp1x + 5.08, jp1y, "jp1/b")

    # Servo supply input.
    j3x, j3y = 190.0, 30.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "VSERVO IN 5-6V", MKDS2,
        "", "Servo supply input: 1 VSERVO (5-6 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VSERVO", j3x - 5.08, j3y, "j3/vservo", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # Eight servo headers, standard SIG / V+ / GND order.
    for channel in range(8):
        ref = f"J{4 + channel}"
        jx = 170.0 if channel < 4 else 195.0
        jy = 50.0 + 17.5 * (channel % 4)
        sch.component(
            "Connector_Generic:Conn_01x03", ref, f"SERVO {channel + 1}", SERVO_HDR,
            "", f"Servo channel {channel + 1}: 1 SIG, 2 VSERVO, 3 GND (standard servo order)",
            ["1", "2", "3"], jx, jy,
            fields={"Manufacturer": "generic", "MPN": "TBD: 1x3 2.54 mm pin header"},
        )
        sch.label(f"SRV{channel + 1}", jx - 5.08, jy - 2.54, f"{ref.lower()}/sig", 180)
        sch.label("VSERVO", jx - 5.08, jy, f"{ref.lower()}/vservo", 180)
        sch.label("GND", jx - 5.08, jy + 2.54, f"{ref.lower()}/gnd", 180)

    sch.text("SERIES RESISTORS, ENABLE PULL-UP, DECOUPLING", 20, 128, 2.5, "support-heading", True)
    xs = [30, 44, 58, 72, 86, 100, 114, 128]
    for channel in range(8):
        sch.passive(
            "Device:R", f"R{channel + 1}", "100R", R0603, xs[channel], 140,
            f"BUF{channel + 1}", f"SRV{channel + 1}",
            description=f"Series damping/protection on servo channel {channel + 1} signal",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    sch.passive(
        "Device:R", "R17", "10k", R0603, 142, 140, "V5BUF", "OE_N",
        description=(
            "Enable pull-up: with JP1 cut, ~OE1/~OE2 rise to V5BUF and outputs go hi-Z. "
            "Tied to V5BUF (not VSERVO) so the enable input never exceeds the 74HCT541 "
            "input abs-max of VCC+0.5 V"
        ),
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 158, "V5BUF", "GND",
        description="74HCT541 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    for index in range(3):
        sch.passive(
            "Device:C", f"C{index + 2}", "10uF 25V X5R", C0805, 44 + 14 * index, 158,
            "VSERVO", "GND",
            description="VSERVO bulk reservoir for servo stall/step transients",
            fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
        )
    sch.passive(
        "Device:C", "C5", "1uF 25V X7R", C0603, 156, 158, "VSERVO", "GND",
        description="AP2204K input capacitor (datasheet minimum 1 uF ceramic)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71E105KA12D"},
    )
    sch.passive(
        "Device:C", "C6", "1uF 25V X7R", C0603, 170, 158, "V5BUF", "GND",
        description="AP2204K output capacitor (datasheet minimum 1 uF ceramic for stability)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71E105KA12D"},
    )

    sch.power_flag("#FLG01", "3V3", 100, 158)
    sch.power_flag("#FLG02", "GND", 114, 158)
    sch.power_flag("#FLG03", "VSERVO", 128, 158)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL HOST-DRIVEN)\n"
        "1 PWM1   2 PWM2   3 PWM3   4 PWM4   5 GND   6 3V3\n"
        "7 PWM5   8 PWM6   9 PWM7   10 PWM8  11 GND  12 3V3\n"
        "Servo headers J4-J11: 1 SIG, 2 VSERVO, 3 GND. Servo power on J3 only.\n"
        "Rails: VSERVO 5-6 V (servos, J3) | V5BUF 5 V from U2 (74HCT541 only) | 3V3 (PMOD).",
        20, 180, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#5 8-channel RC servo bank, level L2",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
