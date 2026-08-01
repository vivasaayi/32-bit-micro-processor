#!/usr/bin/env python3
"""Generate the battery-power-input main-line board design.

Robot power foundation from boards/actuator-modules/README.md: 2S/3S hobby
LiPo input (6.4-12.6 V), fuse + reverse-polarity ideal-diode P-FET + TVS,
INA226 high-side battery telemetry on I2C, then two independent Diodes
AP63205WU (5 V / 2 A) and AP63203WU (3.3 V / 2 A) synchronous bucks fed from
the metered net. Screw-terminal outputs: raw VBAT_OUT (motor rails), 5V_OUT,
3V3_OUT.

Main-line board (NOT a PMOD module): uses the shared SchematicBuilder from
boards/pmod-common but never calls pmod_plug.

Datasheet-sourced application values (see README.md for citations):
- AP632xx (Diodes DS41326 Rev 3-2): fsw 1.1 MHz, EN rising 1.18 V / falling
  1.10 V, EN pull-up 1.5 uA off / 5.5 uA on, UVLO divider per Eq.1/Eq.2,
  L = 4.7 uH (AP63205 Table 3), CIN 10 uF, COUT 2x22 uF, CBST 100 nF,
  fixed-output FB ties to VOUT.
- INA226 (TI SBOS547B): +/-81.92 mV full-scale shunt input, VS 2.7-5.5 V,
  bus input 0-36 V, A0=A1=GND -> 0x40, ALERT open-drain.
- Coilcraft XAL7030 (Doc 863): 472 = 4.7 uH Isat 10.1 A, 332 = 3.3 uH
  Isat 12.3 A.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "battery-power-input"

AP632XX_DATASHEET = "https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf"
INA226_DATASHEET = "https://www.ti.com/lit/ds/symlink/ina226.pdf"
DMP4015_DATASHEET = "https://www.diodes.com/datasheet/download/DMP4015SSS.pdf"
DMP4015_FOOTPRINT = "Package_SO:SO-8_3.9x4.9mm_P1.27mm"
XAL7030_DATASHEET = "https://www.coilcraft.com/getmedia/0d05a05e-d55d-4a0c-911d-46bd73686633/xal7030.pdf"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

R0603 = "Resistor_SMD:R_0603_1608Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
MKDS3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal"
MKDS15 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
FUSEHOLDER = "Fuse:Fuseholder_Clip-5x20mm_Keystone_3517_Inline_P23.11x6.76mm_D1.70mm_Horizontal"
QWIIC = "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"
SJ2_OPEN = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
SJ2_BRIDGED = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
LED0603 = "LED_SMD:LED_0603_1608Metric"

# Same custom-symbol pin table as boards/usb-c-pd-trigger (datasheet-verified
# there): SO-8 DMP4015SSS, pins 1-3 source, 4 gate, 5-8 drain.
DMP4015SSS_PINS = [
    ("1", "S", "passive", -15.24, -5.08, 0, False),
    ("2", "S", "passive", -15.24, -5.08, 0, True),
    ("3", "S", "passive", -15.24, -5.08, 0, True),
    ("4", "G", "input", -15.24, 5.08, 0, False),
    ("5", "D", "passive", 15.24, -5.08, 180, False),
    ("6", "D", "passive", 15.24, -5.08, 180, True),
    ("7", "D", "passive", 15.24, -5.08, 180, True),
    ("8", "D", "passive", 15.24, -5.08, 180, True),
]


def _pin(number, name, pin_type, x, y, rotation, hidden=False) -> str:
    hidden_line = "\n\t\t\t\t(hide yes)" if hidden else ""
    return f'''\t\t\t(pin {pin_type} line
\t\t\t\t(at {x} {y} {rotation})
\t\t\t\t(length 5.08){hidden_line}
\t\t\t\t(name "{name}" (effects (font (size 1.016 1.016))))
\t\t\t\t(number "{number}" (effects (font (size 1.016 1.016))))
\t\t\t)'''


def dmp4015_symbol_block(lib_name: str) -> str:
    pin_text = "\n".join(_pin(*pin) for pin in DMP4015SSS_PINS)
    x1, y1, x2, y2 = -10.16, -10.16, 10.16, 10.16
    return f'''\t(symbol "{lib_name}"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "Q" (at {x1} {y1 - 3.81} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "DMP4015SSS" (at {x1 + 10.16} {y1 - 3.81} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{DMP4015_FOOTPRINT}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Datasheet" "{DMP4015_DATASHEET}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Description" "40 V low-resistance P-channel MOSFET" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(symbol "DMP4015SSS_0_1"
\t\t\t(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "DMP4015SSS_1_1"
{pin_text}
\t\t)
\t\t(embedded_fonts no)
\t)'''


def generate_symbol_library() -> None:
    (ROOT / "AruviX_Battery_Power.kicad_sym").write_text(
        "\n".join([
            "(kicad_symbol_lib",
            "\t(version 20251024)",
            '\t(generator "aruvix-generate-design")',
            '\t(generator_version "10.0")',
            dmp4015_symbol_block("DMP4015SSS"),
            ")",
            "",
        ]),
        encoding="utf-8",
    )
    (ROOT / "sym-lib-table").write_text(
        '(sym_lib_table\n  (lib (name "AruviX_Battery_Power")(type "KiCad")'
        '(uri "${KIPRJMOD}/AruviX_Battery_Power.kicad_sym")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def cap_100n() -> dict[str, str]:
    return {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"}


def cap_22u() -> dict[str, str]:
    return {"Manufacturer": "Murata", "MPN": "TBD-confirm: GRM32ER71E226KE15L"}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AruviX Robot Battery Power Input",
        rev="0.1-schematic",
        date="2026-07-14",
        comments=[
            "2S/3S LiPo 6.4-12.6 V in: fuse + ideal-diode P-FET + TVS + INA226 telemetry",
            "AP63205WU 5 V / 2 A and AP63203WU 3.3 V / 2 A bucks fed from the metered net",
            "NOT A BMS: no cell-level protection - host enforces low-voltage policy via INA226",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    sch.use_custom_symbol(dmp4015_symbol_block("AruviX_Battery_Power:DMP4015SSS"))
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "L")
    sch.use_symbol("Device", "LED")
    sch.use_symbol("Device", "Fuse")
    sch.use_symbol("Device", "D_TVS")
    sch.use_symbol("Device", "D_Zener")
    ina226 = sch.use_symbol("Sensor_Energy", "INA226")
    ap63205 = sch.use_symbol("Regulator_Switching", "AP63205WU")
    ap63203 = sch.use_symbol("Regulator_Switching", "AP63203WU")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Connector_Generic", "Conn_01x05")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_2_Open")

    # ------------------------------------------------------------------
    # Section 1: battery input, fuse, reverse protection, clamp, bulk
    # ------------------------------------------------------------------
    sch.text("BATTERY INPUT, FUSE, REVERSE PROTECTION, CLAMP", 20, 20, 2.5,
             "input-heading", True)
    sch.text(
        "2S/3S hobby LiPo, 6.4-12.6 V, on J1 (XT60 pigtail into the screw terminal; no stock XT60 footprint).\n"
        "Q1 ideal-diode orientation: battery on the DRAIN, load on the SOURCE, gate to GND. Correct polarity:\n"
        "body diode (D->S) conducts, then VGS = -VBAT enhances the channel. Reversed: body diode blocks and\n"
        "VGS >= 0 keeps the channel off. D2 clamps VSG to 10 V for 3S packs (DMP4015SSS VGS max +/-20 V).",
        20, 34, 1.25, "input-note",
    )

    j1x, j1y = 35.0, 64.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J1", "BATT IN 2S/3S LIPO", MKDS3,
        "", "Battery input: 1 BATT+ (6.4-12.6 V), 2 GND. XT60 pigtail lands here.",
        ["1", "2"], j1x, j1y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "MKDS 3/2-5,08 (1711022)"},
    )
    sch.label("BATT_P", j1x - 5.08, j1y, "j1/batt", 180)
    sch.label("GND", j1x - 5.08, j1y + 2.54, "j1/gnd", 180)

    sch.passive(
        "Device:Fuse", "F1", "5A FAST 5x20", FUSEHOLDER, 55, 64,
        "BATT_P", "VBAT_FUSED",
        description="Main battery fuse in 5x20 clip holder (2x Keystone 3517 clips)",
        fields={"Manufacturer": "Littelfuse + Keystone",
                "MPN": "TBD: 0217005.MXP fuse + 2x Keystone 3517 clips"},
    )

    q1x, q1y = 90.0, 64.0
    sch.component(
        "AruviX_Battery_Power:DMP4015SSS", "Q1", "DMP4015SSS-13",
        DMP4015_FOOTPRINT, DMP4015_DATASHEET,
        "Reverse-polarity ideal-diode P-FET: drain to battery, source to load, gate to GND",
        [pin[0] for pin in DMP4015SSS_PINS], q1x, q1y,
        fields={"Manufacturer": "Diodes Incorporated", "MPN": "DMP4015SSS-13"},
    )
    sch.label("VBAT_P", q1x - 15.24, q1y + 5.08, "q1/source", 180)
    sch.label("Q1_GATE", q1x - 15.24, q1y - 5.08, "q1/gate", 180)
    sch.label("VBAT_FUSED", q1x + 15.24, q1y + 5.08, "q1/drain")

    sch.passive(
        "Device:D_Zener", "D2", "BZT52H-C10", "Diode_SMD:D_SOD-123F",
        120, 64, "VBAT_P", "Q1_GATE", angle=270,
        description="10 V gate-source clamp for Q1 (cathode to source)",
        fields={"Manufacturer": "Nexperia", "MPN": "BZT52H-C10,115"},
    )
    sch.passive(
        "Device:R", "R2", "100k", R0603, 132, 64, "Q1_GATE", "GND",
        description="Q1 gate pull-down: enhances the FET on correct polarity",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    sch.passive(
        "Device:D_TVS", "D1", "SMBJ16A", "Diode_SMD:D_SMB",
        146, 64, "VBAT_P", "GND", angle=270,
        description="16 V standoff unidirectional TVS across the protected rail (pin 1 = cathode = VBAT_P)",
        fields={"Manufacturer": "Littelfuse", "MPN": "SMBJ16A"},
    )
    sch.passive(
        "Device:C", "C1", "22uF 25V X7R", C1210, 158, 64, "VBAT_P", "GND",
        description="Battery-rail bulk reservoir", fields=cap_22u(),
    )
    sch.passive(
        "Device:C", "C2", "22uF 25V X7R", C1210, 170, 64, "VBAT_P", "GND",
        description="Battery-rail bulk reservoir", fields=cap_22u(),
    )
    sch.passive(
        "Device:C", "C3", "100nF 50V X7R", C0603, 182, 64, "VBAT_P", "GND",
        description="Battery-rail high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )

    # ------------------------------------------------------------------
    # Section 2: INA226 high-side telemetry on the main feed
    # ------------------------------------------------------------------
    sch.text("INA226 BATTERY TELEMETRY (I2C 0x40)", 220, 20, 2.5,
             "telemetry-heading", True)
    sch.text(
        "10 mOhm shunt: 81.92 mV full scale / 10 mOhm = 8.19 A range; current LSB 0.25 mA.\n"
        "At the 5 A fuse rating the shunt drops 50 mV and dissipates 0.25 W in a 3 W 2512 part.\n"
        "EVERYTHING downstream (VBAT_OUT terminal and both bucks) is metered.\n"
        "A0 = A1 = GND -> address 0x40. ALERT is open-drain, pulled to 3V3_OUT by R3.",
        220, 36, 1.25, "telemetry-note",
    )

    sch.passive(
        "Device:R", "R1", "10mR 1% 3W", R2512, 220, 64, "VBAT_P", "VBAT_OUT",
        description="INA226 current shunt, 2512 3 W metal strip",
        fields={"Manufacturer": "Vishay", "MPN": "TBD-confirm: WSLP2512R0100FEA"},
    )

    u1x, u1y = 254.0, 64.0
    sch.component(
        ina226, "U1", "INA226", "Package_SO:TSSOP-10_3x3mm_P0.5mm",
        INA226_DATASHEET,
        "36 V high-side current/power monitor, I2C, alert",
        [str(pin) for pin in range(1, 11)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "INA226AIDGSR"},
    )
    sch.label("VBAT_OUT", u1x - 10.16, u1y - 7.62, "u1/vbus", 180)
    sch.label("VBAT_P", u1x - 10.16, u1y + 2.54, "u1/vin+", 180)
    sch.label("VBAT_OUT", u1x - 10.16, u1y + 5.08, "u1/vin-", 180)
    sch.label("GND", u1x + 10.16, u1y - 7.62, "u1/a1")
    sch.label("GND", u1x + 10.16, u1y - 5.08, "u1/a0")
    sch.label("SDA", u1x + 10.16, u1y, "u1/sda")
    sch.label("SCL", u1x + 10.16, u1y + 2.54, "u1/scl")
    sch.label("I2C_ALERT", u1x + 10.16, u1y + 7.62, "u1/alert")
    sch.label("3V3_OUT", u1x, u1y - 12.7, "u1/vs")
    sch.label("GND", u1x, u1y + 12.7, "u1/gnd")

    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 280, 64, "3V3_OUT", "GND",
        description="U1 VS decoupling", fields=cap_100n(),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 292, 64, "3V3_OUT", "I2C_ALERT",
        description="INA226 ALERT open-drain pull-up",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "4.7k", R0603, 304, 64, "3V3_OUT", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R5", "4.7k", R0603, 316, 64, "3V3_OUT", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )

    jp1x, jp1y = 340.0, 58.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2_BRIDGED, "",
        "Cut to remove the SDA pull-up when the host bus already has them",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 340.0, 68.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2_BRIDGED, "",
        "Cut to remove the SCL pull-up when the host bus already has them",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    # Telemetry out: Qwiic (JST-SH, GND / 3V3 / SDA / SCL) + 1x05 pin header.
    j5x, j5y = 380.0, 58.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J5", "QWIIC I2C OUT", QWIIC,
        "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf",
        "Qwiic/STEMMA QT telemetry out: 1 GND, 2 3V3, 3 SDA, 4 SCL",
        ["1", "2", "3", "4"], j5x, j5y,
        fields={"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)"},
    )
    sch.label("GND", j5x - 5.08, j5y - 2.54, "j5/gnd", 180)
    sch.label("3V3_OUT", j5x - 5.08, j5y, "j5/3v3", 180)
    sch.label("SDA", j5x - 5.08, j5y + 2.54, "j5/sda", 180)
    sch.label("SCL", j5x - 5.08, j5y + 5.08, "j5/scl", 180)

    j6x, j6y = 380.0, 86.0
    sch.component(
        "Connector_Generic:Conn_01x05", "J6", "TELEMETRY HEADER",
        "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", "",
        "Optional telemetry header: 1 GND, 2 3V3, 3 SDA, 4 SCL, 5 ALERT",
        ["1", "2", "3", "4", "5"], j6x, j6y, dnp=True,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x05 2.54 mm pin header"},
    )
    sch.label("GND", j6x - 5.08, j6y - 5.08, "j6/gnd", 180)
    sch.label("3V3_OUT", j6x - 5.08, j6y - 2.54, "j6/3v3", 180)
    sch.label("SDA", j6x - 5.08, j6y, "j6/sda", 180)
    sch.label("SCL", j6x - 5.08, j6y + 2.54, "j6/scl", 180)
    sch.label("I2C_ALERT", j6x - 5.08, j6y + 5.08, "j6/alert", 180)

    # Raw metered battery output for robot-power-dist / motor rails.
    j2x, j2y = 380.0, 120.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "VBAT OUT (MOTOR RAIL)", MKDS3,
        "", "Metered raw battery out: 1 VBAT_OUT, 2 GND. Live below buck UVLO.",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "MKDS 3/2-5,08 (1711022)"},
    )
    sch.label("VBAT_OUT", j2x - 5.08, j2y, "j2/vbat", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # ------------------------------------------------------------------
    # Section 3: 5 V buck (AP63205WU)
    # ------------------------------------------------------------------
    sch.text("5 V / 2 A BUCK - AP63205WU", 20, 130, 2.5, "buck5-heading", True)
    sch.text(
        "Diodes DS41326 Table 3 values: L = 4.7 uH, CIN = 10 uF, COUT = 2x22 uF, CBST = 100 nF.\n"
        "fsw 1.1 MHz. Ripple at 12.6 V in: dIL = 5*(12.6-5)/(12.6*1.1M*4.7u) = 0.58 A; peak 2.3 A\n"
        "vs XAL7030-472 Isat 10.1 A. FB ties to VOUT on fixed-output parts.",
        20, 144, 1.25, "buck5-note",
    )

    u2x, u2y = 55.0, 175.0
    sch.component(
        ap63205, "U2", "AP63205WU-7", "Package_TO_SOT_SMD:TSOT-23-6",
        AP632XX_DATASHEET, "3.8-32 V in, 5 V / 2 A synchronous buck",
        ["1", "2", "3", "4", "5", "6"], u2x, u2y,
        fields={"Manufacturer": "Diodes Incorporated", "MPN": "AP63205WU-7"},
    )
    sch.label("VBAT_OUT", u2x - 10.16, u2y - 2.54, "u2/in", 180)
    sch.label("EN_5V", u2x - 10.16, u2y + 2.54, "u2/en", 180)
    sch.label("SW_5V", u2x + 10.16, u2y - 2.54, "u2/sw")
    sch.label("BST_5V", u2x + 10.16, u2y, "u2/bst")
    sch.label("5V_OUT", u2x + 10.16, u2y + 2.54, "u2/fb")
    sch.label("GND", u2x, u2y + 7.62, "u2/gnd")

    sch.passive(
        "Device:C", "C9", "100nF 50V X7R", C0603, 82, 175, "BST_5V", "SW_5V",
        description="Bootstrap capacitor (datasheet section 13)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )
    sch.passive(
        "Device:L", "L1", "4.7uH XAL7030", "Inductor_SMD:L_Coilcraft_XAL7030-472",
        96, 175, "SW_5V", "5V_OUT",
        datasheet=XAL7030_DATASHEET,
        description="4.7 uH 10.1 A Isat shielded power inductor",
        fields={"Manufacturer": "Coilcraft", "MPN": "XAL7030-472MEC"},
    )
    sch.passive(
        "Device:C", "C5", "10uF 25V X5R", C0805, 30, 205, "VBAT_OUT", "GND",
        description="U2 input capacitor", fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C6", "100nF 50V X7R", C0603, 42, 205, "VBAT_OUT", "GND",
        description="U2 input high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )
    sch.passive(
        "Device:C", "C7", "22uF 25V X7R", C1210, 54, 205, "5V_OUT", "GND",
        description="U2 output capacitor", fields=cap_22u(),
    )
    sch.passive(
        "Device:C", "C8", "22uF 25V X7R", C1210, 66, 205, "5V_OUT", "GND",
        description="U2 output capacitor", fields=cap_22u(),
    )

    # UVLO divider for U2 (datasheet Eq.1/Eq.2; math in the text block below).
    sch.passive(
        "Device:R", "R6", "46.4k 1%", R0603, 84, 205, "VBAT_P", "EN_5V",
        description="UVLO divider top (R5 in datasheet Fig.22)",
        fields=resistor_fields("RC0603FR-0746K4L"),
    )
    sch.passive(
        "Device:R", "R7", "11.3k 1%", R0603, 96, 205, "EN_5V", "GND",
        description="UVLO divider bottom: 2S trip ON 5.96 V / OFF 5.36 V",
        fields=resistor_fields("RC0603FR-0711K3L"),
    )
    jp3x, jp3y = 112.0, 201.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP3", "3S UVLO 9V", SJ2_OPEN, "",
        "Bridge for 3S packs: parallels R8 into the divider, trip ON 9.00 V / OFF 8.20 V",
        ["1", "2"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("EN_5V", jp3x - 5.08, jp3y, "jp3/a", 180)
    sch.label("EN5_3S", jp3x + 5.08, jp3y, "jp3/b")
    sch.passive(
        "Device:R", "R8", "18k 1%", R0603, 124, 205, "EN5_3S", "GND",
        description="3S UVLO parallel resistor (behind JP3)",
        fields=resistor_fields("RC0603FR-0718KL"),
    )

    sch.passive(
        "Device:R", "R12", "1k", R0603, 140, 205, "5V_OUT", "LED5_A",
        description="5 V power-good LED resistor (~3 mA)",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:LED", "D3", "5V GREEN", LED0603, 152, 205, "LED5_A", "GND",
        angle=90, description="5 V rail indicator (AP632xx has no PG pin)",
        fields={"Manufacturer": "Kingbright", "MPN": "APT1608SGC"},
    )

    j3x, j3y = 176.0, 175.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "5V OUT", MKDS15,
        "", "5 V / 2 A output: 1 5V_OUT, 2 GND",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "MKDS 1,5/2-5,08 (1715022)"},
    )
    sch.label("5V_OUT", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # ------------------------------------------------------------------
    # Section 4: 3.3 V buck (AP63203WU)
    # ------------------------------------------------------------------
    sch.text("3.3 V / 2 A BUCK - AP63203WU", 220, 130, 2.5, "buck3-heading", True)
    sch.text(
        "Diodes DS41326 Table 2 recommends 3.9 uH; nearest stock Coilcraft XAL7030 is 3.3 uH\n"
        "(-332, Isat 12.3 A). Ripple at 12.6 V in: dIL = 3.3*(12.6-3.3)/(12.6*1.1M*3.3u) = 0.67 A\n"
        "(34% of 2 A, inside the 30-50% datasheet window); peak 2.34 A.",
        220, 144, 1.25, "buck3-note",
    )

    u3x, u3y = 255.0, 175.0
    sch.component(
        ap63203, "U3", "AP63203WU-7", "Package_TO_SOT_SMD:TSOT-23-6",
        AP632XX_DATASHEET, "3.8-32 V in, 3.3 V / 2 A synchronous buck",
        ["1", "2", "3", "4", "5", "6"], u3x, u3y,
        fields={"Manufacturer": "Diodes Incorporated", "MPN": "AP63203WU-7"},
    )
    sch.label("VBAT_OUT", u3x - 10.16, u3y - 2.54, "u3/in", 180)
    sch.label("EN_3V3", u3x - 10.16, u3y + 2.54, "u3/en", 180)
    sch.label("SW_3V3", u3x + 10.16, u3y - 2.54, "u3/sw")
    sch.label("BST_3V3", u3x + 10.16, u3y, "u3/bst")
    sch.label("3V3_OUT", u3x + 10.16, u3y + 2.54, "u3/fb")
    sch.label("GND", u3x, u3y + 7.62, "u3/gnd")

    sch.passive(
        "Device:C", "C14", "100nF 50V X7R", C0603, 282, 175, "BST_3V3", "SW_3V3",
        description="Bootstrap capacitor (datasheet section 13)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )
    sch.passive(
        "Device:L", "L2", "3.3uH XAL7030", "Inductor_SMD:L_Coilcraft_XAL7030-332",
        296, 175, "SW_3V3", "3V3_OUT",
        datasheet=XAL7030_DATASHEET,
        description="3.3 uH 12.3 A Isat shielded power inductor",
        fields={"Manufacturer": "Coilcraft", "MPN": "XAL7030-332MEC"},
    )
    sch.passive(
        "Device:C", "C10", "10uF 25V X5R", C0805, 230, 205, "VBAT_OUT", "GND",
        description="U3 input capacitor", fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C11", "100nF 50V X7R", C0603, 242, 205, "VBAT_OUT", "GND",
        description="U3 input high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )
    sch.passive(
        "Device:C", "C12", "22uF 25V X7R", C1210, 254, 205, "3V3_OUT", "GND",
        description="U3 output capacitor", fields=cap_22u(),
    )
    sch.passive(
        "Device:C", "C13", "22uF 25V X7R", C1210, 266, 205, "3V3_OUT", "GND",
        description="U3 output capacitor", fields=cap_22u(),
    )

    sch.passive(
        "Device:R", "R9", "46.4k 1%", R0603, 284, 205, "VBAT_P", "EN_3V3",
        description="UVLO divider top (R5 in datasheet Fig.22)",
        fields=resistor_fields("RC0603FR-0746K4L"),
    )
    sch.passive(
        "Device:R", "R10", "11.3k 1%", R0603, 296, 205, "EN_3V3", "GND",
        description="UVLO divider bottom: 2S trip ON 5.96 V / OFF 5.36 V",
        fields=resistor_fields("RC0603FR-0711K3L"),
    )
    jp4x, jp4y = 312.0, 201.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP4", "3S UVLO 9V", SJ2_OPEN, "",
        "Bridge for 3S packs: parallels R11 into the divider, trip ON 9.00 V / OFF 8.20 V",
        ["1", "2"], jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("EN_3V3", jp4x - 5.08, jp4y, "jp4/a", 180)
    sch.label("EN3_3S", jp4x + 5.08, jp4y, "jp4/b")
    sch.passive(
        "Device:R", "R11", "18k 1%", R0603, 324, 205, "EN3_3S", "GND",
        description="3S UVLO parallel resistor (behind JP4)",
        fields=resistor_fields("RC0603FR-0718KL"),
    )

    sch.passive(
        "Device:R", "R13", "470R", R0603, 340, 205, "3V3_OUT", "LED3_A",
        description="3.3 V power-good LED resistor (~2.5 mA)",
        fields=resistor_fields("RC0603FR-07470RL"),
    )
    sch.passive(
        "Device:LED", "D4", "3V3 GREEN", LED0603, 352, 205, "LED3_A", "GND",
        angle=90, description="3.3 V rail indicator (AP632xx has no PG pin)",
        fields={"Manufacturer": "Kingbright", "MPN": "APT1608SGC"},
    )

    j4x, j4y = 380.0, 175.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J4", "3V3 OUT", MKDS15,
        "", "3.3 V / 2 A output: 1 3V3_OUT, 2 GND",
        ["1", "2"], j4x, j4y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "MKDS 1,5/2-5,08 (1715022)"},
    )
    sch.label("3V3_OUT", j4x - 5.08, j4y, "j4/3v3", 180)
    sch.label("GND", j4x - 5.08, j4y + 2.54, "j4/gnd", 180)

    # ------------------------------------------------------------------
    # ERC source markers
    # ------------------------------------------------------------------
    sch.power_flag("#FLG01", "BATT_P", 30, 240)
    sch.power_flag("#FLG02", "GND", 44, 240)
    sch.power_flag("#FLG03", "VBAT_P", 58, 240)
    sch.power_flag("#FLG04", "VBAT_OUT", 72, 240)
    sch.power_flag("#FLG05", "5V_OUT", 86, 240)
    sch.power_flag("#FLG06", "3V3_OUT", 100, 240)

    # ------------------------------------------------------------------
    # Documentation blocks
    # ------------------------------------------------------------------
    sch.text(
        "INPUT-UVLO MATH (Diodes DS41326 Fig.22 / Eq.1-Eq.2; EN rising 1.18 V, falling 1.10 V,\n"
        "EN pull-up 1.5 uA disabled -> 5.5 uA enabled)\n"
        "2S (JP open):    Rtop 46.4k, Rbot 11.3k        -> ON 5.96 V, OFF 5.36 V\n"
        "3S (JP bridged): Rbot' = 11.3k || 18k = 6.94k  -> ON 9.00 V, OFF 8.20 V\n"
        "V_ON  = (1.18/(Rtop||Rbot) - 1.5uA) * Rtop ; V_OFF = (1.10/(Rtop||Rbot) - 5.5uA) * Rtop\n"
        "VBAT_OUT (motor rail) stays LIVE below UVLO - only the 5 V / 3.3 V rails shut down.\n"
        "Divider bias (~21 uA/divider from VBAT_P) is upstream of the shunt and unmetered.",
        20, 258, 1.25, "uvlo-math", True,
    )
    sch.text(
        "TELEMETRY CONNECTORS\n"
        "J5 Qwiic JST-SH (SM04B-SRSS-TB): 1 GND, 2 3V3, 3 SDA, 4 SCL (SparkFun Qwiic order)\n"
        "J6 header (DNP): 1 GND, 2 3V3, 3 SDA, 4 SCL, 5 ALERT\n"
        "JP1/JP2 (bridged) carry the 4.7k bus pull-ups - cut when the host provides them.",
        220, 246, 1.25, "telemetry-map", True,
    )
    sch.text(
        "SAFETY BOUNDARY - THIS BOARD IS NOT A BMS\n"
        "- No cell-level protection: hobby packs with balance chargers assumed.\n"
        "- Low-voltage cutoff is a HOST/fabric responsibility via INA226 readings + ALERT.\n"
        "- The raw VBAT_OUT rail stays live below buck UVLO; fabric owns motor-rail policy.\n"
        "- F1 (5 A fast) is wiring protection, not load management.\n"
        "- Set the JP3/JP4 UVLO jumpers BEFORE first power-up with a 3S pack.",
        220, 272, 1.25, "safety-boundary", True,
    )

    sch.write()
    generate_symbol_library()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "BOARD_ROLE": "Robot battery power input: 2S/3S LiPo -> metered VBAT + 5V + 3V3",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch, {PROJECT}.kicad_pro, and project library")


if __name__ == "__main__":
    main()
