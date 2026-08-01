#!/usr/bin/env python3
"""Generate the AXO-013 analog joystick carrier PMOD module design.

Catalog entry #13 (L3, SPI + button GPIO) in boards/io-modules/README.md.
The SKRH/COM-09032-class thumbstick has no stock KiCad footprint
(documented deferral), so this is a socketed carrier for the common
5-pin XY thumbstick breakout (KY-023 class): J2 = 1x05 socket, typical
order VCC GND VRx VRy SW - with an order-check warning, since clones
occasionally swap VRx/VRy or GND/VCC.

ADC: Analog_ADC:MCP3202 verified IN STOCK (dual-channel 12-bit SPI SAR,
has DIN), so the single-MCP3202 option is used - the 2x ADS7042
fallback from the catalog is not needed. 1k + 10nF RC low-pass on each
wiper (fc ~ 16 kHz, also the SAR charge reservoir). The stick's SW
(closes to GND) gets a 10k pull-up and, as a module-driven line, 100R
series to PMOD pin 8.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-013-joystick"

MCP3202_DATASHEET = "https://ww1.microchip.com/downloads/en/DeviceDoc/21034F.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-013 Analog Joystick Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #13 - level L3 (SPI ADC + button)",
            "Carrier socket for the common 5-pin XY thumbstick breakout (KY-023 class)",
            "MCP3202 dual 12-bit SPI ADC: CH0 = X, CH1 = Y; SW to PMOD 8 via 10k PU + 100R",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "MCP3202")
    sch.use_symbol("Connector_Generic", "Conn_01x05")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("ANALOG JOYSTICK CARRIER (MCP3202)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Two pots and a button: the stick is two 10k potentiometers (X/Y wipers swing rail-to-rail)\n"
        "plus a stick-click switch to GND. The MCP3202 digitizes both axes over one SPI transaction\n"
        "each (12-bit, VREF = VDD = 3V3). 1k + 10nF per channel low-passes wiper scratch (~16 kHz)\n"
        "and feeds the SAR sample cap. Pong controller, cursor, robot teleop.\n"
        "WARNING: 5-pin thumbstick breakout pin order varies between clones - verify YOUR board's\n"
        "silkscreen (VCC GND VRx VRy SW expected) against the J2 map before plugging in.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2A (SPI + GPIO on the bottom row).
    sch.pmod_plug("J1", 45.72, 75, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: "JOY_SW",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Thumbstick breakout socket, typical order: VCC GND VRx VRy SW.
    j2x, j2y = 120.0, 65.0
    sch.component(
        "Connector_Generic:Conn_01x05", "J2", "JOYSTICK SOCKET (1x5)",
        "Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical", "",
        "Socket for the common 5-pin XY thumbstick breakout",
        ["1", "2", "3", "4", "5"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x5 pin socket 2.54 mm",
            "PlugIn": "KY-023-class XY thumbstick breakout (VCC GND VRx VRy SW)",
        },
    )
    j2_nets = ["3V3", "GND", "VRX_W", "VRY_W", "SW_RAW"]
    for pin, net in enumerate(j2_nets, 1):
        sch.label(net, j2x - 5.08, j2y - 5.08 + 2.54 * (pin - 1), f"j2/{pin}", 180)

    # MCP3202 dual-channel 12-bit SPI ADC.
    u1x, u1y = 190.0, 65.0
    sch.component(
        adc, "U1", "MCP3202", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        MCP3202_DATASHEET,
        "Dual-channel 12-bit SPI SAR ADC, 100 ksps",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP3202-BI/SN"},
    )
    sch.label("JOY_X", u1x - 12.7, u1y - 5.08, "u1/ch0", 180)
    sch.label("JOY_Y", u1x - 12.7, u1y + 5.08, "u1/ch1", 180)
    sch.label("CS_N", u1x + 17.78, u1y - 5.08, "u1/cs")
    sch.label("SCK", u1x + 17.78, u1y - 2.54, "u1/clk")
    sch.label("ADC_DOUT", u1x + 17.78, u1y + 2.54, "u1/dout")
    sch.label("MOSI", u1x + 17.78, u1y + 5.08, "u1/din")
    sch.label("GND", u1x, u1y + 12.7, "u1/vss")
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")

    sch.text("PER-AXIS RC, BUTTON CONDITIONING, SPI SUPPORT, DECOUPLING", 20, 108, 2.5,
             "support-heading", True)
    for i, (axis, raw, cooked) in enumerate((("X", "VRX_W", "JOY_X"),
                                             ("Y", "VRY_W", "JOY_Y"))):
        sch.passive(
            "Device:R", f"R{i + 1}", "1k", R0603, 30 + 28 * i, 122,
            raw, cooked,
            description=f"{axis}-axis RC series element (anti-alias + SAR source impedance)",
            fields=resistor_fields("RC0603FR-071KL"),
        )
        sch.passive(
            "Device:C", f"C{i + 1}", "10nF 50V X7R", C0603, 44 + 28 * i, 122,
            cooked, "GND",
            description=f"{axis}-axis RC shunt: fc = 1/(2*pi*1k*10nF) ~ 16 kHz",
            fields={"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D"},
        )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 86, 122, "3V3", "SW_RAW",
        description="Stick-click pull-up (switch closes to GND; idle high)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 100, 122, "SW_RAW", "JOY_SW",
        description="Series protection on the module-driven button line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 114, 122, "ADC_DOUT", "MISO",
        description="Series protection on the ADC-driven DOUT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R6", "10k", R0603, 128, 122, "3V3", "CS_N",
        description="~CS idle pull-up so an unconfigured host cannot start a conversion",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 142, 122, "3V3", "GND",
        description="MCP3202 VDD/VREF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C4", "1uF 10V X7R", C0603, 156, 122, "3V3", "GND",
        description="Supply bulk decoupling at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 174, 122)
    sch.power_flag("#FLG02", "GND", 188, 122)

    sch.text(
        "PMOD PIN MAP (TYPE 2A SPI)\n"
        "1 ~CS   2 MOSI   3 MISO (via 100R)   4 SCK   5 GND   6 3V3\n"
        "7 NC    8 JOY_SW (stick click, active-low, 10k PU)   9 NC   10 NC   11 GND  12 3V3\n"
        "MCP3202: start bit + SGL + ODD/SIGN select CH0 (X) / CH1 (Y); 12-bit result MSB-first.\n"
        "J2 socket, top down: 1 VCC  2 GND  3 VRx  4 VRy  5 SW.",
        20, 152, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#13 analog joystick carrier, level L3, SPI + button",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
