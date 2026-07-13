#!/usr/bin/env python3
"""Generate the AXA-007 STSPIN230 BLDC/FOC driver dual-PMOD module design.

Catalog entry #7 (L5) in boards/actuator-modules/README.md - the actuator
line's flagship, dual-PMOD like axs-050. STSPIN230: 3-phase driver for
1.8-10 V gimbal/drone-class motors. J1 (PMOD A) carries the six phase gate
inputs (the STSPIN230 exposes INxH/INxL per half-bridge - six inputs, not
three; the fabric owns commutation AND dead time) plus EN/nFAULT and STBY.
J3 (PMOD B) carries the current-loop ADC SPI plus the hall inputs.

Current loop: single low-side shunt 0.05R 2512 in the SENSEU/SENSEVW return,
amplified by an INA240A1 (20 V/V, PWM-rejecting, bidirectional around a
3V3/2 mid-rail on REF1/REF2) into an ADS7042 12-bit 1 MSPS SPI ADC.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-007-bldc"

STSPIN230_DS = "https://www.st.com/resource/en/datasheet/stspin230.pdf"
INA240_DS = "https://www.ti.com/lit/ds/symlink/ina240.pdf"
ADS7042_DS = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
MKDS3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-007 STSPIN230 BLDC/FOC Driver Dual-PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #7 - level L5 FLAGSHIP (hall FOC, then sensorless)",
            "Spans TWO adjacent host PMODs: J1 = 6 gate inputs + EN/nFAULT + STBY, J3 = ADC SPI + halls",
            "Motor power VM 1.8-10 V on J2 screw terminal - NEVER through the PMOD",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    stspin = sch.use_symbol("Driver_Motor", "STSPIN230")
    ina = sch.use_symbol("Amplifier_Current", "INA240A1D")
    ads = sch.use_symbol("Analog_ADC", "ADS7042xDCU")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Connector_Generic", "Conn_01x05")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("STSPIN230 BLDC/FOC DRIVER (DUAL PMOD) - LINE FLAGSHIP", 20, 18, 2.5, "heading", True)
    sch.text(
        "The actuator-side counterpart of the OV7670 camera: field-oriented control in fabric.\n"
        "Curriculum: (1) six-step hall commutation from J5, (2) hall-FOC - Clarke/Park, PI\n"
        "current loop closed through the INA240+ADS7042 shunt chain at PWM rate, SVPWM out,\n"
        "(3) sensorless - back-EMF observer replaces the halls. NOTE: the STSPIN230 exposes\n"
        "SIX gate inputs (INxH/INxL per half-bridge, integrated interlock per ST datasheet) -\n"
        "the catalog's 'IN1-3' sketch was wrong; the fabric owns commutation AND dead time.\n"
        "Requires BOTH adjacent host PMODs (0.9 inch centers).",
        20, 30, 1.25, "heading-note",
    )
    sch.text(
        "MOTOR POWER: VM = 1.8-10 V ON J2 ONLY - GIMBAL/DRONE-CLASS SMALL MOTORS.\n"
        "STBY is pulled DOWN 10k (STSPIN230 standby = low): the power stage sleeps\n"
        "until the host drives J1 pin 10 high. EN/nFAULT is open-drain bidirectional:\n"
        "10k pull-up on-module, host may yank it low to kill the bridge; the driver\n"
        "yanks it low on overcurrent/thermal fault - watch it in fabric.",
        20, 56, 1.4, "vm-warning", True,
    )

    # PMOD A: drive. Six gate inputs + EN/nFAULT + STBY.
    sch.pmod_plug("J1", 45.72, 100, {
        1: "INUH",
        2: "INVH",
        3: "INWH",
        4: "EN",
        5: "GND",
        6: "3V3",
        7: "INUL",
        8: "INVL",
        9: "INWL",
        10: "STBY",
        11: "GND",
        12: "3V3",
    }, value="PMOD A: DRIVE")

    # PMOD B: sense. Type 2 SPI positions for the ADC + halls on 7-9.
    sch.pmod_plug("J3", 45.72, 140, {
        1: "CS_N",
        2: None,
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "HALL1",
        8: "HALL2",
        9: "HALL3",
        10: None,
        11: "GND",
        12: "3V3",
    }, value="PMOD B: SENSE")

    # STSPIN230, VQFN-16. Inputs left, phases + sense right, VS top, GND bottom.
    u1x, u1y = 120.0, 60.0
    sch.component(
        stspin, "U1", "STSPIN230",
        "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm",
        STSPIN230_DS,
        "Low-voltage 3-phase motor driver, 1.8-10 V, 1.3 A rms, integrated interlock",
        [str(pin) for pin in range(1, 18)], u1x, u1y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "STSPIN230"},
    )
    sch.label("INUH", u1x - 12.7, u1y - 12.7, "u1/inuh", 180)
    sch.label("INUL", u1x - 12.7, u1y - 10.16, "u1/inul", 180)
    sch.label("INVH", u1x - 12.7, u1y - 5.08, "u1/invh", 180)
    sch.label("INVL", u1x - 12.7, u1y - 2.54, "u1/invl", 180)
    sch.label("INWH", u1x - 12.7, u1y + 2.54, "u1/inwh", 180)
    sch.label("INWL", u1x - 12.7, u1y + 5.08, "u1/inwl", 180)
    sch.label("EN_FLT", u1x - 12.7, u1y + 10.16, "u1/enflt", 180)
    sch.label("STBY", u1x - 12.7, u1y + 12.7, "u1/stby", 180)
    sch.label("OUTU", u1x + 12.7, u1y - 12.7, "u1/outu")
    sch.label("OUTV", u1x + 12.7, u1y - 5.08, "u1/outv")
    sch.label("OUTW", u1x + 12.7, u1y + 2.54, "u1/outw")
    sch.label("SNS_P", u1x + 12.7, u1y + 7.62, "u1/senseu")
    sch.label("SNS_P", u1x + 12.7, u1y + 10.16, "u1/sensevw")
    sch.label("VMOT", u1x, u1y - 17.78, "u1/vs")
    sch.label("GND", u1x, u1y + 17.78, "u1/gnd")  # pins 7 + 17 (pad) stacked
    # Pin 5 is symbol-typed no_connect: nothing to place.

    # Motor power input.
    j2x, j2y = 180.0, 40.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "VM IN 1.8-10V", MKDS2,
        "", "Motor supply input: 1 VM (1.8-10 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VMOT", j2x - 5.08, j2y, "j2/vm", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Phase terminal.
    j4x, j4y = 180.0, 65.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J4", "PHASES (U/V/W)", MKDS3,
        "", "Motor phases: 1 OUTU, 2 OUTV, 3 OUTW",
        ["1", "2", "3"], j4x, j4y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent"},
    )
    sch.label("OUTU", j4x - 5.08, j4y - 2.54, "j4/u", 180)
    sch.label("OUTV", j4x - 5.08, j4y, "j4/v", 180)
    sch.label("OUTW", j4x - 5.08, j4y + 2.54, "j4/w", 180)

    # Hall sensor socket: 3V3 / GND / H1 / H2 / H3.
    j5x, j5y = 180.0, 95.0
    sch.component(
        "Connector_Generic:Conn_01x05", "J5", "HALLS (3V3/GND/H1/H2/H3)",
        "Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical",
        "", "Hall sensor socket: 1 3V3, 2 GND, 3 H1, 4 H2, 5 H3 (open-collector OK)",
        ["1", "2", "3", "4", "5"], j5x, j5y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x5 2.54 mm pin socket"},
    )
    sch.label("3V3", j5x - 5.08, j5y - 5.08, "j5/3v3", 180)
    sch.label("GND", j5x - 5.08, j5y - 2.54, "j5/gnd", 180)
    sch.label("H1_RAW", j5x - 5.08, j5y, "j5/h1", 180)
    sch.label("H2_RAW", j5x - 5.08, j5y + 2.54, "j5/h2", 180)
    sch.label("H3_RAW", j5x - 5.08, j5y + 5.08, "j5/h3", 180)

    # Current sense chain: INA240A1 around the low-side shunt.
    u2x, u2y = 120.0, 140.0
    sch.component(
        ina, "U2", "INA240A1",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        INA240_DS,
        "Bidirectional current-sense amp, 20 V/V, enhanced PWM rejection",
        [str(pin) for pin in range(1, 9)], u2x, u2y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "INA240A1D"},
    )
    sch.label("SNS_P", u2x - 7.62, u2y - 2.54, "u2/inp", 180)
    sch.label("GND", u2x - 7.62, u2y + 2.54, "u2/inn", 180)
    sch.label("3V3", u2x - 2.54, u2y - 7.62, "u2/vplus")
    sch.label("GND", u2x - 2.54, u2y + 7.62, "u2/gnd")  # pins 2 + 4 stacked
    sch.label("VREF_MID", u2x, u2y + 7.62, "u2/ref2")
    sch.label("VREF_MID", u2x + 2.54, u2y + 7.62, "u2/ref1")
    sch.label("INA_OUT", u2x + 7.62, u2y, "u2/out")

    # ADS7042 12-bit 1 MSPS SAR ADC.
    u3x, u3y = 160.0, 140.0
    sch.component(
        ads, "U3", "ADS7042",
        "Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
        ADS7042_DS,
        "12-bit 1 MSPS SPI SAR ADC, single-ended",
        [str(pin) for pin in range(1, 9)], u3x, u3y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR"},
    )
    sch.label("3V3", u3x, u3y - 10.16, "u3/dvdd")
    sch.label("3V3", u3x - 2.54, u3y - 10.16, "u3/avdd")
    sch.label("GND", u3x, u3y + 10.16, "u3/gnd")
    sch.label("INA_OUT", u3x - 15.24, u3y - 2.54, "u3/ainp", 180)
    sch.label("GND", u3x - 15.24, u3y + 2.54, "u3/ainm", 180)
    sch.label("ADC_SDO", u3x + 15.24, u3y - 2.54, "u3/sdo")
    sch.label("SCK", u3x + 15.24, u3y, "u3/sclk")
    sch.label("CS_N", u3x + 15.24, u3y + 2.54, "u3/cs")

    sch.text("SHUNT, MID-RAIL REFERENCE, PULL-UPS, SERIES PROTECTION, DECOUPLING", 20, 165, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R10", "0.05R 1% 2512", R2512, 30, 180, "SNS_P", "GND",
        description="Low-side shunt in the SENSEU/SENSEVW return (50 mV/A into the INA240)",
        fields={"Manufacturer": "Vishay", "MPN": "TBD: WSL2512R0500FEA",
                "Datasheet": "https://www.vishay.com/docs/30100/wsl.pdf"},
    )
    sch.passive(
        "Device:R", "R1", "10k", R0603, 44, 180, "3V3", "EN_FLT",
        description="EN/nFAULT open-drain pull-up (bidirectional enable/fault line)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 58, 180, "EN_FLT", "EN",
        description="Series protection on the driver-driven nFAULT direction of EN",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 72, 180, "STBY", "GND",
        description="STBY pull-down: power stage in standby until the host enables",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    for i, hall in enumerate(("H1", "H2", "H3")):
        sch.passive(
            "Device:R", f"R{4 + i}", "10k", R0603, 86 + 14 * i, 180, "3V3", f"{hall}_RAW",
            description=f"{hall} pull-up (hall outputs are open-collector)",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{7 + i}", "100R", R0603, 128 + 14 * i, 180, f"{hall}_RAW", f"HALL{i + 1}",
            description=f"Series protection on the hall-driven HALL{i + 1} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    sch.passive(
        "Device:R", "R11", "10k", R0603, 30, 195, "3V3", "VREF_MID",
        description="INA240 REF divider top: mid-rail for bidirectional sensing",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R12", "10k", R0603, 44, 195, "VREF_MID", "GND",
        description="INA240 REF divider bottom (zero current reads 3V3/2 = 0x800 ish)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R13", "100R", R0603, 58, 195, "ADC_SDO", "MISO",
        description="Series protection on the ADC-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "10uF 25V X5R", C0805, 72, 195, "VMOT", "GND",
        description="VM bulk reservoir",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 25V X5R", C0805, 86, 195, "VMOT", "GND",
        description="VM bulk reservoir",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 100, 195, "VMOT", "GND",
        description="VM high-frequency decoupling at the driver",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 114, 195, "3V3", "GND",
        description="INA240 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C5", "100nF 16V X7R", C0603, 128, 195, "3V3", "GND",
        description="ADS7042 AVDD/DVDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C6", "100nF 16V X7R", C0603, 142, 195, "VREF_MID", "GND",
        description="Mid-rail reference filter",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C7", "1uF 10V X7R", C0603, 156, 195, "3V3", "GND",
        description="Analog 3V3 bulk for the sense chain",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 172, 195)
    sch.power_flag("#FLG02", "GND", 186, 195)
    sch.power_flag("#FLG03", "VMOT", 200, 195)

    sch.text(
        "PMOD PIN MAPS (HOST VIEWPOINT)\n"
        "J1 DRIVE: 1 INUH  2 INVH  3 INWH  4 EN/nFAULT  5 GND  6 3V3\n"
        "          7 INUL  8 INVL  9 INWL  10 STBY      11 GND 12 3V3\n"
        "J3 SENSE: 1 ~CS   2 NC    3 MISO  4 SCK        5 GND  6 3V3\n"
        "          7 HALL1 8 HALL2 9 HALL3 10 NC        11 GND 12 3V3\n"
        "Current loop: shunt 50 mV/A x INA240 20 V/V = 1 V/A around VREF_MID = 1.65 V;\n"
        "ADS7042 12-bit/3.3 V -> ~1.24 mA/LSB, sample synchronous to the PWM valley.",
        20, 220, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#7 STSPIN230 BLDC/FOC driver, level L5 flagship (dual PMOD)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
