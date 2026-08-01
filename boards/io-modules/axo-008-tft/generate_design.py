#!/usr/bin/env python3
"""Generate the AXO-008 ST7735 SPI TFT carrier PMOD module design.

Catalog entry #8 (L4, SPI + DC/RST) in boards/io-modules/README.md.
ST7735 has no stock KiCad assets (documented deferral), so this is a
socketed carrier for the ubiquitous 1.8" 128x160 SPI TFT breakout - same
pattern as the ultrasonic (axs-021) and GPS (axs-046) carriers. J2 is a
1x08 socket in the most common breakout order (VCC GND CS RESET A0 SDA
SCK LED); breakouts vary, so the schematic and README carry an
order-check warning.

Backlight: the breakout's LED pin goes through 100R to a 3-pad solder
jumper JP1 - default bridged 1-2 = always-on from 3V3; cut and bridge
2-3 = PWM dimming from PMOD pin 9. The display never drives the host
(no MISO), so PMOD pin 3 is NC and the 100R module-driven-line rule has
no lines to apply to (backlight 100R doubles as the LED current limit).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-008-tft"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-008 ST7735 1.8in SPI TFT Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #8 - level L4 (SPI display, framebuffer-less draw)",
            "Carrier socket for the common 1.8in 128x160 ST7735 SPI breakout (3.3 V)",
            "JP1 backlight: default 1-2 = always-on 3V3; bridge 2-3 = PWM from PMOD 9",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x08")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("ST7735 1.8in SPI TFT CARRIER", 20, 18, 2.5, "heading", True)
    sch.text(
        "Write-only SPI display: 128x160 RGB565 at up to ~15 MHz SCK - the FPGA races the beam\n"
        "with no framebuffer chip. PMOD Type 2A, but MISO (pin 3) is NC: the ST7735 read path is\n"
        "not brought out on the common breakout, so all lines are host-driven (no 100R rule lines).\n"
        "WARNING: 1.8in breakout pinouts vary (VCC/GND swapped on some clones) - verify YOUR\n"
        "board's silkscreen against the J2 map below before soldering the socket or plugging in.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2A (SPI + interrupt/reset row).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "TFT_CS",
        2: "MOSI",
        3: None,
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "TFT_DC",
        8: "TFT_RST",
        9: "BL_PWM",
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Breakout socket, typical order: VCC GND CS RESET A0(DC) SDA SCK LED.
    j2x, j2y = 130.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x08", "J2", "ST7735 SOCKET (1x8)",
        "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "",
        "Socket for the common 1.8in ST7735 SPI TFT breakout",
        [str(pin) for pin in range(1, 9)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x8 pin socket 2.54 mm",
            "PlugIn": "1.8in 128x160 ST7735 SPI TFT breakout (3.3 V logic)",
        },
    )
    j2_nets = ["3V3", "GND", "TFT_CS", "TFT_RST", "TFT_DC", "MOSI", "SCK", "LED_PIN"]
    for pin, net in enumerate(j2_nets, 1):
        sch.label(net, j2x - 5.08, j2y - 7.62 + 2.54 * (pin - 1), f"j2/{pin}", 180)

    sch.text("RESET/CS IDLE PULL-UPS, BACKLIGHT SELECT, DECOUPLING", 20, 108, 2.5,
             "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 122, "3V3", "TFT_RST",
        description="~RESET pull-up: display out of reset until the host drives it low",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 122, "3V3", "TFT_CS",
        description="~CS idle pull-up so an unconfigured host cannot clock in garbage",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    # Backlight: 3V3 or PMOD-9 PWM (JP1) -> 100R -> breakout LED pin.
    jpx, jpy = 66.0, 122.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "BL: 3V3 / PWM", SJ3, "",
        "Backlight source select: 1-2 (default) always-on 3V3, 2-3 PWM from PMOD 9",
        ["1", "2", "3"], jpx, jpy, in_bom=False, in_pos=False,
    )
    sch.label("3V3", jpx - 5.08, jpy, "jp1/a", 180)
    sch.label("BL_SRC", jpx, jpy + 3.81, "jp1/c")
    sch.label("BL_PWM", jpx + 5.08, jpy, "jp1/b")
    sch.passive(
        "Device:R", "R3", "100R", R0603, 86, 122, "BL_SRC", "LED_PIN",
        description="Backlight LED series resistor (~20 mA into the breakout's LED pin)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 100, 122, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 114, 122, "3V3", "GND",
        description="Bulk reservoir for display + backlight at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 122)
    sch.power_flag("#FLG02", "GND", 146, 122)

    sch.text(
        "PMOD PIN MAP (TYPE 2A SPI)\n"
        "1 ~CS   2 MOSI(SDA)   3 NC (no MISO - write-only display)   4 SCK   5 GND   6 3V3\n"
        "7 DC (A0: data/command)   8 ~RESET (10k pull-up)   9 BL_PWM (JP1 2-3)   10 NC\n"
        "11 GND  12 3V3\n"
        "J2 socket, top down: 1 VCC  2 GND  3 CS  4 RESET  5 A0/DC  6 SDA  7 SCK  8 LED.",
        20, 152, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#8 ST7735 SPI TFT carrier, level L4, SPI + DC/RST",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
