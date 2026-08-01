#!/usr/bin/env python3
"""Generate the robot-power-dist board design (main-line board, not a PMOD).

Named in boards/actuator-modules/README.md as a companion power board:
fused motor-rail fan-out with per-channel INA226 current monitoring and a
soft-switch / e-stop master gate. Input is VBAT from battery-power-input/
(6.4-12.6 V, already fused and reverse-protected THERE); the master gate
reuses the axa-012-estop high-side topology scaled up to 2x DMP4015SSS in
parallel (custom symbol per the usb-c-pd-trigger pattern).

Gate network: R1 100k VBAT->PGATE (default OFF), pull-down path
PGATE -> R2 10k -> NC e-stop loop (J2) -> Q3 2N7002 -> GND, EN held low by
R3 10k so an unpowered host = OFF. D1 (BZT52C10) clamps Vsg <= 10 V
(unclamped divider gives 0.909*VBAT = 11.5 V at 12.6 V; DMP4015SSS gate
rating is +/-20 V, the clamp adds margin). Truth table matches axa-012:
loop closed AND EN high = ON; the hardware is combinational, no-auto-relatch
is a fabric contract (latch a GATE_STATUS drop, require a deliberate EN
toggle).

Each channel: VDIST -> 1206 fuse -> 20 mOhm 2512 shunt -> screw terminal.
INA226 full scale: 81.92 mV / 20 mOhm = 4.096 A per channel. INA226 VS pins
run from the 3V3 telemetry rail (VS max 5.5 V - NEVER VDIST); the shunt /
bus inputs are rated to 36 V common mode, so monitoring the battery rail
with a 3.3 V supply is the intended split.

INA226 I2C addresses (datasheet SBOS547B table 6-2, GND/VS strap codes):
U1 A1=GND A0=GND 0x40, U2 A1=GND A0=VS 0x41, U3 A1=VS A0=GND 0x44,
U4 A1=VS A0=VS 0x45.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "robot-power-dist"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
FUSE1206 = "Fuse:Fuse_1206_3216Metric"
SHUNT2512 = "Resistor_SMD:R_2512_6332Metric"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
QWIIC = "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"
HDR104 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
INA226_DATASHEET = "http://www.ti.com/lit/ds/symlink/ina226.pdf"
INA226_FOOTPRINT = "Package_SO:TSSOP-10_3x3mm_P0.5mm"
DMP4015_DATASHEET = "https://www.diodes.com/assets/Datasheets/DMP4015SSS.pdf"
DMP4015_FOOTPRINT = "Package_SO:SO-8_3.9x4.9mm_P1.27mm"
KINGBRIGHT = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"

DMP4015_LIB_ID = "AruviX_Power_Dist:DMP4015SSS"

# Custom symbol pin table copied from boards/usb-c-pd-trigger/generate_design.py
# (DATASHEET_VERIFIED there against the Diodes SO-8 pinout: 1-3 S, 4 G, 5-8 D).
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

# Channel table: reference suffix index, INA226 address, A1 strap, A0 strap.
CHANNELS = [
    (1, "0x40", "GND", "GND"),
    (2, "0x41", "GND", "3V3"),
    (3, "0x44", "3V3", "GND"),
    (4, "0x45", "3V3", "3V3"),
]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def _pin(number: str, name: str, pin_type: str, x: float, y: float,
         rotation: int, hidden: bool = False) -> str:
    hidden_line = "\n\t\t\t\t(hide yes)" if hidden else ""
    return f'''\t\t\t(pin {pin_type} line
\t\t\t\t(at {x} {y} {rotation})
\t\t\t\t(length 5.08){hidden_line}
\t\t\t\t(name "{name}" (effects (font (size 1.016 1.016))))
\t\t\t\t(number "{number}" (effects (font (size 1.016 1.016))))
\t\t\t)'''


def dmp4015_symbol_block(lib_id: str) -> str:
    pins = "\n".join(_pin(*pin) for pin in DMP4015SSS_PINS)
    return f'''\t(symbol "{lib_id}"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "Q" (at -10.16 -13.97 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "DMP4015SSS" (at 0 -13.97 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{DMP4015_FOOTPRINT}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Datasheet" "{DMP4015_DATASHEET}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Description" "40 V low-resistance P-channel MOSFET, SO-8" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(symbol "DMP4015SSS_0_1"
\t\t\t(rectangle (start -10.16 -10.16) (end 10.16 10.16) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "DMP4015SSS_1_1"
{pins}
\t\t)
\t\t(embedded_fonts no)
\t)'''


def generate_symbol_library() -> None:
    """Emit the project-local library so ERC can resolve AruviX_Power_Dist:DMP4015SSS."""
    (ROOT / "AruviX_Power_Dist.kicad_sym").write_text(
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
        '(sym_lib_table\n  (lib (name "AruviX_Power_Dist")(type "KiCad")'
        '(uri "${KIPRJMOD}/AruviX_Power_Dist.kicad_sym")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )


def pfet(sch: SchematicBuilder, reference: str, x: float, y: float) -> None:
    """One paralleled high-side P-FET: S=VBAT, D=VDIST, G=PGATE."""
    sch.component(
        DMP4015_LIB_ID, reference, "DMP4015SSS-13", DMP4015_FOOTPRINT,
        DMP4015_DATASHEET,
        "P-channel MOSFET -40 V -9.1 A, SO-8, high-side master gate (parallel pair)",
        [pin[0] for pin in DMP4015SSS_PINS], x, y,
        fields={"Manufacturer": "Diodes Incorporated", "MPN": "DMP4015SSS-13"},
    )
    sch.label("VBAT", x - 15.24, y + 5.08, f"{reference}/s", 180)
    sch.label("PGATE", x - 15.24, y - 5.08, f"{reference}/g", 180)
    sch.label("VDIST", x + 15.24, y + 5.08, f"{reference}/d")


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AruviX Robot Power Distribution Board",
        rev="0.1-schematic",
        date="2026-07-14",
        comments=[
            "Robot power distribution: VBAT master gate + 4 fused, INA226-monitored channels",
            "Power ON requires: NC e-stop loop closed AND host EN high - anything else = OFF",
            "SAFETY-THEMED POWER GATING - NOT A CERTIFIED SAFETY DEVICE",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    sch.use_custom_symbol(dmp4015_symbol_block(DMP4015_LIB_ID))
    sch.use_symbol("Transistor_FET", "2N7002")
    sch.use_symbol("Sensor_Energy", "INA226")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "Fuse")
    sch.use_symbol("Device", "LED")
    sch.use_symbol("Device", "D_Zener")

    # ------------------------------------------------------------------ text
    sch.text("MASTER GATE (AXA-012 TOPOLOGY, SCALED UP)", 20, 17.78, 2.5,
             "gate-heading", True)
    sch.text(
        "VBAT arrives from battery-power-input/ (6.4-12.6 V, 2S/3S LiPo) ALREADY fused and\n"
        "reverse-protected on that board. Q1+Q2 (2x DMP4015SSS, -40 V, -9.1 A rated each) pass\n"
        "VBAT to VDIST only while the gate is pulled low through the SERIES chain:\n"
        "R2 -> NC e-stop loop (J2) -> Q3 (2N7002) -> GND. Loop closed AND EN high = ON;\n"
        "loop open OR EN low/host unpowered (R3) = OFF. Combinational hardware: the\n"
        "no-auto-relatch rule is a FABRIC contract (latch a GATE_STATUS drop, demand an EN toggle).\n"
        "PARALLEL-FET CAVEAT: Rds(on) (7 mOhm typ / 11 mOhm max at Vgs=-10 V) is not matched\n"
        "between parts, so static sharing is unequal; the positive Rds tempco self-balances but\n"
        "budget ~5 A per FET comfort zone -> ~8 A combined with margin.",
        20, 30.48, 1.25, "gate-note",
    )
    sch.text(
        "NOT A CERTIFIED SAFETY DEVICE. Teaching/prototype power gating: no redundancy, no\n"
        "monitored contacts, no rated stop category. Never make a person's safety depend on it.\n"
        "Pairs with axa-012-estop and the same fabric supervision contract.",
        20, 48.26, 1.4, "safety-warning", True,
    )

    # ----------------------------------------------------------- master gate
    j1x, j1y = 38.1, 63.5
    sch.component(
        "Connector_Generic:Conn_01x02", "J1", "VBAT IN 6.4-12.6V", MKDS2,
        "", "Battery rail input from battery-power-input/ (fused + reverse-protected there): 1 VBAT, 2 GND",
        ["1", "2"], j1x, j1y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VBAT", j1x - 5.08, j1y, "j1/vbat", 180)
    sch.label("GND", j1x - 5.08, j1y + 2.54, "j1/gnd", 180)

    pfet(sch, "Q1", 91.44, 63.5)
    pfet(sch, "Q2", 91.44, 91.44)

    q3x, q3y = 91.44, 116.84
    sch.component(
        "Transistor_FET:2N7002", "Q3", "2N7002", SOT23,
        "https://www.onsemi.com/pdf/datasheet/2n7002-d.pdf",
        "N-channel MOSFET 60 V 115 mA, SOT-23, EN gate switch",
        ["1", "2", "3"], q3x, q3y,
        fields={"Manufacturer": "onsemi", "MPN": "2N7002LT1G"},
    )
    sch.label("EN", q3x - 5.08, q3y, "q3/g", 180)
    sch.label("GND", q3x + 2.54, q3y + 5.08, "q3/s")
    sch.label("LOOP_B", q3x + 2.54, q3y - 5.08, "q3/d")

    j2x, j2y = 152.4, 63.5
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "E-STOP LOOP (NC)", MKDS2,
        "", "Normally-closed e-stop loop: wire an NC mushroom button (or chain) across 1-2; "
        "fit a wire link (jumper) when unused - the board ships OFF until the loop is closed",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("LOOP_A", j2x - 5.08, j2y, "j2/a", 180)
    sch.label("LOOP_B", j2x - 5.08, j2y + 2.54, "j2/b", 180)

    # Gate network + status divider row.
    sch.text("GATE NETWORK, EN PULL-DOWN, GATE_STATUS DIVIDER", 20, 129.54, 2.5,
             "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100k", R0603, 30.48, 140.97, "VBAT", "PGATE",
        description="Gate-source pull-up: master gate OFF unless the pull-down chain conducts",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    d1x, d1y = 45.72, 140.97
    sch.component(
        "Device:D_Zener", "D1", "BZT52C10", "Diode_SMD:D_SOD-123",
        "https://www.diodes.com/assets/Datasheets/ds30084.pdf",
        "Gate-source zener clamp: Vsg <= 10 V (divider alone gives 0.909*VBAT = 11.5 V at 12.6 V)",
        ["1", "2"], d1x, d1y,
        fields={"Manufacturer": "Diodes Inc.", "MPN": "TBD: BZT52C10-7-F"},
    )
    sch.label("VBAT", d1x - 3.81, d1y, "d1/k", 180)
    sch.label("PGATE", d1x + 3.81, d1y, "d1/a")
    sch.passive(
        "Device:R", "R2", "10k", R0603, 60.96, 140.97, "PGATE", "LOOP_A",
        description="Gate series/divider resistor: with R1 sets Vsg = 0.909*VBAT before the clamp",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 76.2, 140.97, "EN", "GND",
        description="EN pull-down: unpowered/unconfigured host = OUTPUT OFF",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R15", "39k", R0603, 118.11, 140.97, "VDIST", "ST_DIV",
        description="GATE_STATUS divider top, sized for 12.6 V (12.6*10/49 = 2.57 V at the tap); "
        "fit 18k for 2S-only systems, 100k for 24 V per axa-012",
        fields=resistor_fields("RC0603FR-0739KL"),
    )
    sch.passive(
        "Device:R", "R16", "10k", R0603, 133.35, 140.97, "ST_DIV", "GND",
        description="GATE_STATUS divider bottom: tap = VDIST*10/49, always < 3.3 V below 16 V rails",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R17", "100R", R0603, 148.59, 140.97, "ST_DIV", "GATE_STATUS",
        description="Series protection on the board-driven GATE_STATUS line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    # ------------------------------------------------------------- channels
    sch.text("DISTRIBUTION CHANNELS: VDIST -> FUSE -> 20 mOhm SHUNT -> OUT", 20,
             157.48, 2.5, "channel-heading", True)
    sch.text(
        "INA226 full scale = 81.92 mV / 20 mOhm = 4.096 A per channel. Fuse ratings are\n"
        "LOAD-SPECIFIC (2 A fitted default): logic/servo rail 2 A, small gear motors 3 A,\n"
        "drive motors up to 5 A (above 4.1 A the INA226 shunt reading saturates first).\n"
        "INA226 VS pins run from 3V3 (VS max 5.5 V) - shunt/bus inputs are 36 V-rated.",
        20, 170.18, 1.25, "channel-note",
    )

    for index, (ch, addr, a1_net, a0_net) in enumerate(CHANNELS):
        cx = 45.72 + 91.44 * index
        vf, vout, led_a = f"VF{ch}", f"VOUT{ch}", f"LED{ch}_A"

        sch.passive(
            "Device:Fuse", f"F{ch}", "2A", FUSE1206, cx - 15.24, 186.69,
            "VDIST", vf,
            description=f"Channel {ch} fuse, 1206 SMD, rating is load-specific (2 A default)",
            fields={"Manufacturer": "Littelfuse",
                    "MPN": "TBD: 0467002.NR (2 A, 1206 form; 0466 NANO2 needs a larger land)"},
        )
        sch.passive(
            "Device:R", f"R{3 + ch}", "20m 1% 1W", SHUNT2512, cx - 15.24, 204.47,
            vf, vout,
            description=f"Channel {ch} current shunt, 2512: 4.096 A full scale at 81.92 mV",
            fields={"Manufacturer": "Vishay",
                    "MPN": "TBD-confirm: WSL2512R0200FEA18",
                    "Datasheet": "https://www.vishay.com/docs/30100/wsl.pdf"},
        )

        ux, uy = cx + 15.24, 210.82
        sch.component(
            "Sensor_Energy:INA226", f"U{ch}", "INA226", INA226_FOOTPRINT,
            INA226_DATASHEET,
            f"Channel {ch} high-side monitor, I2C address {addr} (A1={a1_net}, A0={a0_net})",
            [str(p) for p in range(1, 11)], ux, uy,
            fields={"Manufacturer": "Texas Instruments", "MPN": "INA226AIDGSR"},
        )
        sch.label(a1_net, ux + 10.16, uy - 7.62, f"u{ch}/a1")
        sch.label(a0_net, ux + 10.16, uy - 5.08, f"u{ch}/a0")
        sch.label("PWR_ALERT_N", ux + 10.16, uy + 7.62, f"u{ch}/alert")
        sch.label("SDA", ux + 10.16, uy, f"u{ch}/sda")
        sch.label("SCL", ux + 10.16, uy + 2.54, f"u{ch}/scl")
        sch.label("3V3", ux, uy - 12.7, f"u{ch}/vs")
        sch.label("GND", ux, uy + 12.7, f"u{ch}/gnd")
        sch.label(vout, ux - 10.16, uy - 7.62, f"u{ch}/vbus", 180)
        sch.label(vout, ux - 10.16, uy + 5.08, f"u{ch}/vin-", 180)
        sch.label(vf, ux - 10.16, uy + 2.54, f"u{ch}/vin+", 180)

        sch.passive(
            "Device:C", f"C{ch}", "100nF 16V X7R", C0603, cx - 15.24, 222.25,
            "3V3", "GND",
            description=f"U{ch} VS decoupling",
            fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
        )
        sch.passive(
            "Device:R", f"R{7 + ch}", "4.7k", R0603, cx + 5.08, 238.76,
            vout, led_a,
            description=f"Channel {ch} live-output LED resistor (~2.2 mA at 12.6 V)",
            fields=resistor_fields("RC0603FR-074K7L"),
        )
        sch.passive(
            "Device:LED", f"D{1 + ch}", "CH GREEN", LED0603,
            cx + 17.78, 238.76, led_a, "GND", angle=90,
            description=f"Channel {ch} output-live indicator",
            fields={"Manufacturer": "Kingbright", "MPN": "APT1608SGC",
                    "Datasheet": KINGBRIGHT},
        )

        jx, jy = cx + 43.18, 205.74
        sch.component(
            "Connector_Generic:Conn_01x02", f"J{2 + ch}", f"CH{ch} OUT", MKDS2,
            "", f"Channel {ch} fused, monitored output: 1 VOUT{ch}, 2 GND",
            ["1", "2"], jx, jy,
            fields={"Manufacturer": "Phoenix Contact",
                    "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
        )
        sch.label(vout, jx - 5.08, jy, f"j{2 + ch}/vout", 180)
        sch.label("GND", jx - 5.08, jy + 2.54, f"j{2 + ch}/gnd", 180)

    # ------------------------------------------------------------ telemetry
    sch.text("TELEMETRY: 3V3 + I2C FROM HOST (QWIIC + HEADERS)", 20, 251.46,
             2.5, "telemetry-heading", True)
    sch.text(
        "One shared 4.7k pull-up pair behind bridged jumpers JP1/JP2 (cut when the host chain\n"
        "already provides pull-ups). All four INA226 ALERT outputs are open-drain, wire-OR'd on\n"
        "PWR_ALERT_N with a single 10k pull-up. GATE_STATUS tap = VDIST*10/49 (2.57 V at 12.6 V).",
        20, 261.62, 1.25, "telemetry-note",
    )

    j7x, j7y = 38.1, 275.59
    sch.component(
        "Connector_Generic:Conn_01x04", "J7", "QWIIC", QWIIC,
        "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf",
        "Qwiic / STEMMA QT telemetry: standard order 1 GND, 2 3V3, 3 SDA, 4 SCL",
        ["1", "2", "3", "4"], j7x, j7y,
        fields={"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)"},
    )
    for pin, (net, dy) in enumerate(zip(("GND", "3V3", "SDA", "SCL"),
                                        (-2.54, 0, 2.54, 5.08)), 1):
        sch.label(net, j7x - 5.08, j7y + dy, f"j7/{pin}", 180)

    j8x, j8y = 76.2, 275.59
    sch.component(
        "Connector_Generic:Conn_01x04", "J8", "I2C HEADER", HDR104, "",
        "Telemetry header (duplicate of J7): 1 3V3, 2 GND, 3 SDA, 4 SCL",
        ["1", "2", "3", "4"], j8x, j8y,
        fields={"Manufacturer": "generic",
                "MPN": "TBD: 1x4 2.54 mm male pin header"},
    )
    for pin, (net, dy) in enumerate(zip(("3V3", "GND", "SDA", "SCL"),
                                        (-2.54, 0, 2.54, 5.08)), 1):
        sch.label(net, j8x - 5.08, j8y + dy, f"j8/{pin}", 180)

    j9x, j9y = 114.3, 275.59
    sch.component(
        "Connector_Generic:Conn_01x04", "J9", "CONTROL", HDR104, "",
        "Host control/status: 1 EN (in, 10k pull-down), 2 GATE_STATUS (out, divider), "
        "3 PWR_ALERT_N (open-drain, 10k pull-up), 4 GND",
        ["1", "2", "3", "4"], j9x, j9y,
        fields={"Manufacturer": "generic",
                "MPN": "TBD: 1x4 2.54 mm male pin header"},
    )
    for pin, (net, dy) in enumerate(zip(("EN", "GATE_STATUS", "PWR_ALERT_N", "GND"),
                                        (-2.54, 0, 2.54, 5.08)), 1):
        sch.label(net, j9x - 5.08, j9y + dy, f"j9/{pin}", 180)

    sch.passive(
        "Device:R", "R12", "4.7k", R0603, 152.4, 275.59, "3V3", "SDA_PU",
        description="Shared I2C SDA pull-up (behind JP1)",
        fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R13", "4.7k", R0603, 165.1, 275.59, "3V3", "SCL_PU",
        description="Shared I2C SCL pull-up (behind JP2)",
        fields=resistor_fields("RC0603FR-074K7L"),
    )
    jp1x, jp1y = 186.69, 271.78
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when the host chain provides one",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 186.69, 279.4
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when the host chain provides one",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.passive(
        "Device:R", "R14", "10k", R0603, 214.63, 275.59, "3V3", "PWR_ALERT_N",
        description="Single pull-up for the wire-OR'd open-drain INA226 ALERT line",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C5", "1uF 10V X7R", C0603, 227.33, 275.59, "3V3", "GND",
        description="Telemetry-rail bulk decoupling at the Qwiic entry",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 245.11, 275.59)
    sch.power_flag("#FLG02", "GND", 257.81, 275.59)
    sch.power_flag("#FLG03", "VBAT", 270.51, 275.59)
    sch.power_flag("#FLG04", "VDIST", 283.21, 275.59)

    sch.text(
        "INA226 ADDRESS MAP (A1/A0 straps, datasheet table 6-2)\n"
        "U1 CH1 A1=GND A0=GND 0x40    U2 CH2 A1=GND A0=3V3 0x41\n"
        "U3 CH3 A1=3V3 A0=GND 0x44    U4 CH4 A1=3V3 A0=3V3 0x45",
        245.11, 258.45, 1.15, "addr-map", True,
    )

    sch.write()
    generate_symbol_library()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "POWER_DIST": "VBAT 6.4-12.6 V in, 4x fused+monitored channels, 4.1 A metering FS each",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
