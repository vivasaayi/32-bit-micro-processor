#!/usr/bin/env python3
"""Generate the AXC-002 LAN8720A RMII Ethernet PHY dual-PMOD module design.

Catalog entry #2 (L5, RMII) in boards/comms-modules/README.md - the fabric
flagship of the W5500/LAN8720 paired lesson: MAC, ARP, ICMP, UDP built in
the FPGA. Two PMOD plugs on 0.9-inch centers (Digilent spec 1.2.0): J1
carries the RMII data group, J3 carries management/clock/control.

REF_CLK topology (line README open decision) is implemented as a solder
jumper: JP1 1-2 (default) feeds the host's 50 MHz from J3 pin 2 into
XTAL1/CLKIN; JP1 2-3 selects the on-board 50 MHz oscillator (DNP by
default), which also reaches J3 pin 2 through R19 (DNP) so the host can
slave to it.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-002-ethernet-phy"

LAN8720A_DATASHEET = (
    "https://ww1.microchip.com/downloads/en/DeviceDoc/00002165B.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def cap_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Murata", "MPN": mpn}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXC-002 LAN8720A RMII Ethernet PHY Dual-PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #2 - level L5 (soft MAC in fabric, RMII)",
            "Dual PMOD on 0.9in centers: J1 = RMII data, J3 = MDIO/REF_CLK/~INT/~RST",
            "REF_CLK: JP1 1-2 host 50 MHz (default) / 2-3 on-board oscillator (DNP)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    phy = sch.use_symbol("Interface_Ethernet", "LAN8720A")
    jack = sch.use_symbol("Connector", "RJ45_Hanrun_HR911105A_Horizontal")
    osc = sch.use_symbol("Oscillator", "ASE-xxxMHz")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "FerriteBead")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("LAN8720A RMII ETHERNET PHY (DUAL PMOD)", 20, 18, 2.5, "heading", True)
    sch.text(
        "The graduate course of the W5500/LAN8720 paired lesson: a bare 10/100 PHY on RMII.\n"
        "Build rmii_mac (tx/rx + CRC32) in fabric, then ARP/ICMP/UDP, then a real stack in\n"
        "AruviOS - same upper-layer interfaces as AXC-001 so students can swap controllers.\n"
        "Requires BOTH adjacent host PMOD sockets (0.9 inch centers, Digilent spec 1.2.0).",
        20, 30, 1.25, "heading-note",
    )

    # --- PMOD A: RMII data group --------------------------------------------
    sch.pmod_plug("J1", 45.72, 60, {
        1: "TXD0",
        2: "TXD1",
        3: "TX_EN",
        4: "RXD0",
        5: "GND",
        6: "3V3",
        7: "RXD1",
        8: "CRS_DV",
        9: "RX_ER",
        10: "MDC",
        11: "GND",
        12: "3V3",
    }, value="PMOD A: RMII DATA")

    # --- PMOD B: management, clock, control -----------------------------------
    sch.pmod_plug("J3", 45.72, 95, {
        1: "MDIO",
        2: "REF_CLK",
        3: "INT_N",
        4: "RST_N",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    }, value="PMOD B: MGMT/CLK")

    # --- PHY -------------------------------------------------------------------
    u1x, u1y = 140.0, 80.0
    sch.component(
        phy, "U1", "LAN8720A",
        "Package_DFN_QFN:VQFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm_ThermalVias",
        LAN8720A_DATASHEET,
        "10/100 Ethernet PHY, RMII, VQFN-24",
        [str(pin) for pin in range(1, 26)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "LAN8720A-CP-TR"},
    )

    def upin(net: str, px: float, py: float, name: str) -> None:
        sch.label(net, u1x + px, u1y - py, name, 180 if px < 0 else 0)

    upin("TXD0", -20.32, 15.24, "u1/txd0")
    upin("TXD1", -20.32, 12.7, "u1/txd1")
    upin("TX_EN", -20.32, 10.16, "u1/txen")
    upin("PHY_RXD0", -20.32, 7.62, "u1/rxd0")
    upin("PHY_RXD1", -20.32, 5.08, "u1/rxd1")
    upin("PHY_RXER", -20.32, 2.54, "u1/rxer")
    upin("PHY_CRS_DV", -20.32, 0.0, "u1/crsdv")
    upin("MDIO", -20.32, -2.54, "u1/mdio")
    upin("MDC", -20.32, -5.08, "u1/mdc")
    upin("RST_N", -20.32, -10.16, "u1/rst")
    upin("PHY_INT_N", -20.32, -12.7, "u1/int")
    upin("PHY_CLKIN", -20.32, -17.78, "u1/xtal1")
    sch.no_connect(u1x - 20.32, u1y + 20.32, "u1/xtal2")
    upin("3V3", -5.08, 30.48, "u1/vddio")
    upin("VDDCR", -2.54, 30.48, "u1/vddcr")
    upin("3V3A", 0.0, 30.48, "u1/vdd1a")
    upin("3V3A", 2.54, 30.48, "u1/vdd2a")
    upin("GND", 0.0, -27.94, "u1/vss")
    upin("TXP", 17.78, 12.7, "u1/txp")
    upin("TXN", 17.78, 10.16, "u1/txn")
    upin("RXP", 17.78, 7.62, "u1/rxp")
    upin("RXN", 17.78, 5.08, "u1/rxn")
    upin("RBIAS", 17.78, -2.54, "u1/rbias")
    upin("REGOFF", 17.78, -7.62, "u1/regoff")
    upin("NINTSEL", 17.78, -10.16, "u1/nintsel")

    # --- MagJack (same HR911105A as AXC-001, shared sourcing) -----------------
    j2x, j2y = 235.0, 70.0
    sch.component(
        jack, "J2", "HR911105A", "Connector_RJ:RJ45_Hanrun_HR911105A_Horizontal",
        "https://www.lcsc.com/datasheet/C12074.pdf",
        "RJ45 MagJack, integrated 10/100 magnetics + LEDs (LEDs unused here)",
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "SH"],
        j2x, j2y,
        fields={"Manufacturer": "Hanrun", "MPN": "HR911105A"},
    )
    sch.label("TXP", j2x - 20.32, j2y - 7.62, "j2/tdp", 180)
    sch.label("3V3A", j2x - 20.32, j2y - 5.08, "j2/tct", 180)
    sch.label("TXN", j2x - 20.32, j2y - 2.54, "j2/tdn", 180)
    sch.label("RXP", j2x - 20.32, j2y, "j2/rdp", 180)
    sch.label("3V3A", j2x - 20.32, j2y + 2.54, "j2/rct", 180)
    sch.label("RXN", j2x - 20.32, j2y + 5.08, "j2/rdn", 180)
    sch.label("GND", j2x + 10.16, j2y + 10.16, "j2/chs")
    sch.label("GND", j2x + 15.24, j2y + 10.16, "j2/sh")
    # Jack LEDs left unconnected: LAN8720A LED1/LED2 double as REGOFF/nINTSEL
    # straps and wiring LEDs to them would fight the strap levels chosen below.
    sch.no_connect(j2x + 22.86, j2y - 7.62, "j2/led12")
    sch.no_connect(j2x + 22.86, j2y - 5.08, "j2/led11")
    sch.no_connect(j2x + 22.86, j2y + 2.54, "j2/led9")
    sch.no_connect(j2x + 22.86, j2y + 5.08, "j2/led10")

    # --- REF_CLK topology -------------------------------------------------------
    jp1x, jp1y = 120.0, 130.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "REF_CLK SOURCE", SJ3, "",
        "1-2 (default): host 50 MHz from J3.2 -> XTAL1/CLKIN; 2-3: on-board oscillator",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("REF_CLK", jp1x - 5.08, jp1y, "jp1/host", 180)
    sch.label("OSC_OUT", jp1x + 5.08, jp1y, "jp1/osc")
    sch.label("PHY_CLKIN", jp1x, jp1y + 3.81, "jp1/common")

    u2x, u2y = 145.0, 130.0
    sch.component(
        osc, "U2", "50MHz OSC (DNP)",
        "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
        "https://abracon.com/Oscillators/ASE.pdf",
        "50 MHz 3.3 V CMOS oscillator, 3.2x2.5 mm; fit only for JP1 2-3 mode",
        ["1", "2", "3", "4"], u2x, u2y, dnp=True,
        fields={"Manufacturer": "Abracon", "MPN": "TBD: ASE-50.000MHZ-LC-T"},
    )
    sch.label("3V3", u2x - 7.62, u2y, "u2/en", 180)
    sch.label("3V3", u2x, u2y - 7.62, "u2/vdd")
    sch.label("GND", u2x, u2y + 7.62, "u2/gnd")
    sch.label("OSC_OUT", u2x + 7.62, u2y, "u2/out")

    sch.text("STRAPS, BIAS, TERMINATION", 20, 115, 2.5, "strap-heading", True)

    strap_rows = [
        ("R6", "10k", 30, "3V3", "PHY_RXD0", "MODE0 strap high (with R7/R8: MODE=111, all-capable autoneg)", "RC0603FR-0710KL"),
        ("R7", "10k", 42, "3V3", "PHY_RXD1", "MODE1 strap high", "RC0603FR-0710KL"),
        ("R8", "10k", 54, "3V3", "PHY_CRS_DV", "MODE2 strap high", "RC0603FR-0710KL"),
        ("R9", "10k", 66, "PHY_RXER", "GND", "PHYAD0 strap low: PHY address 0", "RC0603FR-0710KL"),
        ("R10", "10k", 78, "3V3", "NINTSEL", "nINTSEL strap high: pin 14 is ~INT (not REFCLKO)", "RC0603FR-0710KL"),
        ("R11", "10k", 90, "REGOFF", "GND", "REGOFF strap low: internal 1.2V regulator enabled", "RC0603FR-0710KL"),
        ("R12", "1.5k", 102, "3V3", "MDIO", "MDIO bus pull-up (1.5k per LAN8720A datasheet)", "RC0603FR-071K5L"),
        ("R13", "10k", 114, "3V3", "RST_N", "~RST idle pull-up", "RC0603FR-0710KL"),
        ("R5", "12.1k 1%", 126, "RBIAS", "GND", "RBIAS: exact 12.1k 1% to GND per datasheet", "RC0603FR-0712K1L"),
    ]
    for ref, value, x, top, bottom, desc, mpn in strap_rows:
        sch.passive(
            "Device:R", ref, value, R0603, x, 150, top, bottom,
            description=desc, fields=resistor_fields(mpn),
        )

    term_rows = [
        ("R1", 138, "3V3A", "TXP", "TX+ 49.9R 1% line pull-up (current-mode MDI termination)"),
        ("R2", 150, "3V3A", "TXN", "TX- 49.9R 1% line pull-up"),
        ("R3", 162, "3V3A", "RXP", "RX+ 49.9R 1% line pull-up"),
        ("R4", 174, "3V3A", "RXN", "RX- 49.9R 1% line pull-up"),
    ]
    for ref, x, top, bottom, desc in term_rows:
        sch.passive(
            "Device:R", ref, "49.9R 1%", R0603, x, 150, top, bottom,
            description=desc, fields=resistor_fields("RC0603FR-0749R9L"),
        )

    sch.text("HOST SERIES RESISTORS (PHY-DRIVEN LINES)", 20, 165, 2.5, "series-heading", True)
    series_rows = [
        ("R14", 30, "PHY_RXD0", "RXD0", "RXD0"),
        ("R15", 42, "PHY_RXD1", "RXD1", "RXD1"),
        ("R16", 54, "PHY_CRS_DV", "CRS_DV", "CRS_DV"),
        ("R17", 66, "PHY_RXER", "RX_ER", "RXER"),
        ("R18", 78, "PHY_INT_N", "INT_N", "~INT"),
    ]
    for ref, x, top, bottom, what in series_rows:
        sch.passive(
            "Device:R", ref, "100R", R0603, x, 180, top, bottom,
            description=f"Series protection on the PHY-driven {what} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    sch.passive(
        "Device:R", "R19", "100R", R0603, 90, 180, "OSC_OUT", "REF_CLK",
        description="Oscillator-to-host feed for JP1 2-3 mode; fit together with U2",
        dnp=True, fields=resistor_fields("RC0603FR-07100RL"),
    )

    caps = [
        ("C1", "100nF 16V X7R", 104, "3V3A", "TX center-tap decoupling (place at J2 TCT)", "GRM188R71C104KA01D", C0603),
        ("C2", "100nF 16V X7R", 116, "3V3A", "RX center-tap decoupling (place at J2 RCT)", "GRM188R71C104KA01D", C0603),
        ("C3", "100nF 16V X7R", 128, "3V3", "VDDIO decoupling", "GRM188R71C104KA01D", C0603),
        ("C6", "100nF 16V X7R", 140, "3V3A", "VDD1A decoupling", "GRM188R71C104KA01D", C0603),
        ("C7", "100nF 16V X7R", 152, "3V3A", "VDD2A decoupling", "GRM188R71C104KA01D", C0603),
        ("C8", "10uF 10V X5R", 164, "3V3", "Digital rail bulk", "GRM21BR61A106KE19L", C0805),
        ("C9", "10uF 10V X5R", 176, "3V3A", "Analog rail bulk", "GRM21BR61A106KE19L", C0805),
    ]
    for ref, value, x, net, desc, mpn, fp in caps:
        sch.passive(
            "Device:C", ref, value, fp, x, 180, net, "GND",
            description=desc, fields=cap_fields(mpn),
        )
    sch.passive(
        "Device:C", "C4", "1uF 10V X7R", C0603, 188, 180, "VDDCR", "GND",
        description="VDDCR (internal 1.2V regulator) 1uF per datasheet",
        fields=cap_fields("GRM188R71A105KA61D"),
    )
    sch.passive(
        "Device:C", "C5", "470pF 50V C0G", C0603, 200, 180, "VDDCR", "GND",
        description="VDDCR 470pF per datasheet",
        fields=cap_fields("GRM1885C1H471JA01D"),
    )

    fbx, fby = 212.0, 180.0
    sch.component(
        "Device:FerriteBead", "FB1", "120R@100MHz",
        "Inductor_SMD:L_0603_1608Metric", "",
        "3V3 -> 3V3A analog-rail isolation bead",
        ["1", "2"], fbx, fby,
        fields={"Manufacturer": "Murata", "MPN": "BLM18AG121SN1D"},
    )
    sch.label("3V3", fbx, fby - 3.81, "fb1/top")
    sch.label("3V3A", fbx, fby + 3.81, "fb1/bottom")

    sch.power_flag("#FLG01", "3V3", 224, 180)
    sch.power_flag("#FLG02", "GND", 236, 180)
    sch.power_flag("#FLG03", "3V3A", 248, 180)
    sch.power_flag("#FLG04", "VDDCR", 260, 180)

    sch.text(
        "PMOD PIN MAPS (HOST VIEWPOINT, RMII)\n"
        "J1 (PMOD A): 1 TXD0  2 TXD1  3 TX_EN  4 RXD0  5 GND  6 3V3\n"
        "             7 RXD1  8 CRS_DV  9 RX_ER  10 MDC  11 GND  12 3V3\n"
        "J3 (PMOD B): 1 MDIO  2 REF_CLK (50 MHz)  3 ~INT  4 ~RST  5 GND  6 3V3\n"
        "             7-10 NC  11 GND  12 3V3\n"
        "J3 pin 2 must land on a clock-capable host pin. RMII is sampled at 50 MHz:\n"
        "use the host's high-speed (no series R) PMOD socket if fitted.",
        20, 205, 1.15, "pinmap", True,
    )
    sch.text(
        "REF_CLK TOPOLOGY (JP1)\n"
        "1-2 (default): host FPGA PLL drives 50 MHz on J3.2 -> XTAL1/CLKIN. U2/R19 not fitted.\n"
        "2-3: fit U2 + R19; the oscillator drives XTAL1/CLKIN and, through R19, J3.2 so the\n"
        "host can slave its RMII logic to the module clock. Never bridge both positions.\n"
        "STRAPS: MODE=111 (autoneg all-capable), PHYAD0=0, nINT mode, internal regulator on.\n"
        "Strap levels latch on ~RST rising edge - the 10k straps stay fitted at all times.",
        20, 232, 1.15, "refclk-note",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#2 LAN8720A RMII PHY, level L5, dual PMOD",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
