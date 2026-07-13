#!/usr/bin/env python3
"""Generate the AXA-006 TMC2209 stepper driver PMOD module design.

Catalog entry #6 (L3) in boards/actuator-modules/README.md. Trinamic/ADI
TMC2209 soldered (not a socketed step-stick): step/dir motion profiles plus
the single-wire UART configuration lesson. Standalone-legal defaults, UART
optional. Motor power (VS, 4.75-29 V) enters on a screw terminal only.

Datasheet-driven choices (TMC2209 datasheet rev 1.09):
- Charge pump: 22 nF flying cap CPO-CPI, 100 nF VCP->VS.
- 5VOUT: 4.7 uF to GND close to the pin; VCC_IO from PMOD 3V3 + 100 nF.
- Sense: 2x 0.11R 1% 1206 BRA/BRB->GND. VREF strapped to 2.5 V (10k/10k
  from 5VOUT, 100 nF filter) = full analog scale; with vsense=0 that is
  I_rms(max) = (325 mV / 0.13R) / sqrt(2) = 1.77 A - scale down via UART IRUN.
- STDBY: active-high standby input (internal 100k pull-down) -> tied to GND.
- SPREAD tied to GND (stealthChop default), CLK to GND (internal oscillator).
- MS1/MS2: solder-jumpered to GND (UART address 0, 1/8 microstep standalone).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-006-stepper"

TMC2209_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2209_datasheet_rev1.08.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
SJ2B = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-006 TMC2209 Stepper Driver PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #6 - level L3 (step/dir + single-wire UART)",
            "Motor power VS 4.75-29 V on J2 screw terminal - NEVER through the PMOD",
            "ENN pulled up 10k: driver DISABLED until the host drives PMOD 3 low",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    tmc = sch.use_symbol("Driver_Motor", "TMC2209-LA")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("TMC2209 STEPPER DRIVER (SOLDERED, STEP/DIR + UART)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Motion profiles in fabric: step_profile generates trapezoid/S-curve STEP streams while\n"
        "DIR sets sign - then the UART lesson layers on top. The TMC2209 single-wire UART\n"
        "(PDN_UART) carries register access for IRUN/IHOLD, microstep resolution, stealthChop/\n"
        "spreadCycle and StallGuard: host TX drives the wire through R4 1k, host RX senses the\n"
        "wire directly (Trinamic convention: the 1k lets the TMC2209 win the wire during its\n"
        "reply while the idle TX high just leaks through). DIAG flags stall/fault, INDEX marks\n"
        "microstep table position - both are driver-driven and pass 100R per the line rule.",
        20, 30, 1.25, "heading-note",
    )
    sch.text(
        "MOTOR POWER: VS = 4.75-29 V ON J2 ONLY. Grounds join on this module.\n"
        "CURRENT SET: VREF strapped to 2.5 V = full scale 1.77 A rms with 0.11R sense\n"
        "(vsense=0) - REDUCE VIA UART IRUN BEFORE RUNNING SMALL MOTORS.",
        20, 55, 1.4, "vs-warning", True,
    )

    # PMOD: step/dir on 1/2, enable/diag on 3/4, UART pair + index on 7/9/8.
    sch.pmod_plug("J1", 45.72, 95, {
        1: "STEP",
        2: "DIR",
        3: "ENN",
        4: "DIAG",
        5: "GND",
        6: "3V3",
        7: "UART_TX",
        8: "INDEX",
        9: "UART_RX",
        10: None,
        11: "GND",
        12: "3V3",
    })

    # TMC2209-LA, VQFN-28. Control left, bridge/charge-pump right, VS/VCC_IO/VCP
    # top, GND (3/18/pad 29) bottom.
    u1x, u1y = 130.0, 95.0
    sch.component(
        tmc, "U1", "TMC2209-LA",
        "Package_DFN_QFN:VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias",
        TMC2209_DATASHEET,
        "2-phase stepper driver, 2.8 A peak, stealthChop2, single-wire UART, StallGuard4",
        [str(pin) for pin in range(1, 30)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices (Trinamic)", "MPN": "TMC2209-LA-T"},
    )
    # Top rail pins.
    sch.label("VMOT", u1x, u1y - 27.94, "u1/vs")          # pins 22 + 28 stacked
    sch.label("3V3", u1x - 2.54, u1y - 27.94, "u1/vccio")
    sch.label("VCP", u1x + 5.08, u1y - 27.94, "u1/vcp")
    # Bottom: GND pins 3/18/29 stacked; pin 25 is a true NC.
    sch.label("GND", u1x, u1y + 25.4, "u1/gnd")
    sch.no_connect(u1x + 2.54, u1y + 25.4, "u1/nc25")
    # Left-side control pins.
    sch.label("STEP", u1x - 15.24, u1y - 20.32, "u1/step", 180)
    sch.label("DIR", u1x - 15.24, u1y - 17.78, "u1/dir", 180)
    sch.label("GND", u1x - 15.24, u1y - 12.7, "u1/clk", 180)       # CLK: internal osc
    sch.label("PDN_UART", u1x - 15.24, u1y - 7.62, "u1/pdn", 180)
    sch.label("MS1", u1x - 15.24, u1y - 2.54, "u1/ms1", 180)
    sch.label("MS2", u1x - 15.24, u1y, "u1/ms2", 180)
    sch.label("GND", u1x - 15.24, u1y + 2.54, "u1/spread", 180)    # SPREAD: stealthChop
    sch.label("ENN", u1x - 15.24, u1y + 7.62, "u1/enn", 180)
    sch.label("GND", u1x - 15.24, u1y + 10.16, "u1/stdby", 180)    # STDBY high = standby
    sch.label("TMC_DIAG", u1x - 15.24, u1y + 15.24, "u1/diag", 180)
    sch.label("TMC_INDEX", u1x - 15.24, u1y + 17.78, "u1/index", 180)
    # Right-side: charge pump, 5VOUT, VREF, bridge outputs, sense returns.
    sch.label("CPO", u1x + 15.24, u1y - 10.16, "u1/cpo")
    sch.label("CPI", u1x + 15.24, u1y - 5.08, "u1/cpi")
    sch.label("V5OUT", u1x + 15.24, u1y - 20.32, "u1/5vout")
    sch.label("VREF", u1x + 15.24, u1y - 15.24, "u1/vref")
    sch.label("OA1", u1x + 15.24, u1y, "u1/oa1")
    sch.label("OA2", u1x + 15.24, u1y + 2.54, "u1/oa2")
    sch.label("OB1", u1x + 15.24, u1y + 7.62, "u1/ob1")
    sch.label("OB2", u1x + 15.24, u1y + 10.16, "u1/ob2")
    sch.label("SENSE_A", u1x + 15.24, u1y + 15.24, "u1/bra")
    sch.label("SENSE_B", u1x + 15.24, u1y + 17.78, "u1/brb")

    # Motor power input.
    j2x, j2y = 185.0, 45.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "VS IN 4.75-29V", MKDS2,
        "", "Motor supply input: 1 VS (4.75-29 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VMOT", j2x - 5.08, j2y, "j2/vs", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Motor phase terminals.
    j3x, j3y = 185.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "MOTOR A", MKDS2,
        "", "Motor phase A: 1 OA1, 2 OA2",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("OA1", j3x - 5.08, j3y, "j3/oa1", 180)
    sch.label("OA2", j3x - 5.08, j3y + 2.54, "j3/oa2", 180)

    j4x, j4y = 185.0, 95.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J4", "MOTOR B", MKDS2,
        "", "Motor phase B: 1 OB1, 2 OB2",
        ["1", "2"], j4x, j4y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("OB1", j4x - 5.08, j4y, "j4/ob1", 180)
    sch.label("OB2", j4x - 5.08, j4y + 2.54, "j4/ob2", 180)

    sch.text("SENSE, VREF, UART, STRAPS, CHARGE PUMP, DECOUPLING", 20, 140, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 155, "3V3", "ENN",
        description="ENN pull-up: driver disabled until the host drives ENN low",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 155, "TMC_DIAG", "DIAG",
        description="Series protection on the driver-driven DIAG line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 58, 155, "TMC_INDEX", "INDEX",
        description="Series protection on the driver-driven INDEX line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R4", "1k", R0603, 72, 155, "UART_TX", "PDN_UART",
        description="Single-wire UART: host TX through 1k (Trinamic convention)",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 86, 155, "PDN_UART", "UART_RX",
        description="Host RX senses the UART wire (100R per module-driven line rule)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R6", "0.11R 1% 1206", R1206, 100, 155, "SENSE_A", "GND",
        description="Phase A sense resistor (RDSonSense off): sets full-scale current",
        fields={"Manufacturer": "Bourns", "MPN": "TBD: CRL1206-FW-R110ELF",
                "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/CRL.pdf"},
    )
    sch.passive(
        "Device:R", "R7", "0.11R 1% 1206", R1206, 114, 155, "SENSE_B", "GND",
        description="Phase B sense resistor",
        fields={"Manufacturer": "Bourns", "MPN": "TBD: CRL1206-FW-R110ELF",
                "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/CRL.pdf"},
    )
    sch.passive(
        "Device:R", "R8", "10k", R0603, 128, 155, "V5OUT", "VREF",
        description="VREF divider top: 5VOUT/2 = 2.5 V full analog scale",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R9", "10k", R0603, 142, 155, "VREF", "GND",
        description="VREF divider bottom",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    # MS1/MS2 straps: bridged to GND = UART address 0 / 1/8 microstep standalone.
    jp1x, jp1y = 30.0, 168.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "MS1=GND", SJ2B, "",
        "MS1/AD0 strap, bridged to GND (cut + bodge to 3V3 for address/microstep change)",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("MS1", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("GND", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 30.0, 176.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "MS2=GND", SJ2B, "",
        "MS2/AD1 strap, bridged to GND",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("MS2", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("GND", jp2x + 5.08, jp2y, "jp2/b")

    sch.passive(
        "Device:C", "C1", "22uF 35V X7R", C1210, 52, 172, "VMOT", "GND",
        description="VS bulk reservoir (chopper ripple)",
        fields={"Manufacturer": "Murata", "MPN": "TBD: GRM32ER7YA226KA12L - confirm"},
    )
    sch.passive(
        "Device:C", "C2", "22uF 35V X7R", C1210, 66, 172, "VMOT", "GND",
        description="VS bulk reservoir",
        fields={"Manufacturer": "Murata", "MPN": "TBD: GRM32ER7YA226KA12L - confirm"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 50V X7R", C0603, 80, 172, "VMOT", "GND",
        description="VS high-frequency decoupling at the driver",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 50V X7R", C0603, 94, 172, "VCP", "VMOT",
        description="Charge pump reservoir VCP->VS (datasheet standard application)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )
    sch.passive(
        "Device:C", "C5", "22nF 50V X7R", C0603, 108, 172, "CPO", "CPI",
        description="Charge pump flying capacitor CPO-CPI",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H223KA01D"},
    )
    sch.passive(
        "Device:C", "C6", "4.7uF 10V X5R", C0603, 122, 172, "V5OUT", "GND",
        description="5VOUT regulator output capacitor (datasheet: 2.2-4.7 uF)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R61A475KE15D"},
    )
    sch.passive(
        "Device:C", "C7", "100nF 16V X7R", C0603, 136, 172, "VREF", "GND",
        description="VREF filter capacitor",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C8", "100nF 16V X7R", C0603, 150, 172, "3V3", "GND",
        description="VCC_IO decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 164, 172)
    sch.power_flag("#FLG02", "GND", 178, 172)
    sch.power_flag("#FLG03", "VMOT", 192, 172)

    sch.text(
        "PMOD PIN MAP\n"
        "1 STEP   2 DIR    3 ENN (10k pull-up = disabled)   4 DIAG (driver-driven, 100R)\n"
        "5 GND    6 3V3    7 UART_TX (1k into PDN_UART)     8 INDEX (driver-driven, 100R)\n"
        "9 UART_RX (senses PDN_UART via 100R)   10 NC       11 GND   12 3V3\n"
        "Single-wire UART: TX and RX share the PDN_UART wire; the 1k isolates the host\n"
        "driver during the TMC2209 reply. MS1/MS2 strapped GND: UART address 0.",
        20, 196, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#6 TMC2209 stepper driver, level L3",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
