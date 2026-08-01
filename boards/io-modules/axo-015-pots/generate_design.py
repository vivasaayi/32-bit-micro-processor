#!/usr/bin/env python3
"""Generate the AXO-015 potentiometer + slider bank PMOD module design.

Catalog entry #15 (L3, SPI) in boards/io-modules/README.md. The "analog
input fun" board: two finger-adjustable rotary thumb pots plus a real
slide pot, all digitized by the MCP3008 (proven in axs-031).

Part picks - verified against stock KiCad 9 libraries:
- Rotary: Piher PT-10 vertical (Potentiometer_THT:
  Potentiometer_Piher_PT-10-V10_Vertical, pads 1/2/3), MPN
  PT10MV10-103A2020-S (10k, vertical, shaft-adjustable). Chosen over the
  catalog's TC33X suggestion because the TC33X is a screwdriver trimmer,
  not finger-adjustable.
- Slide: a stock slide-pot footprint DOES exist - Potentiometer_THT:
  Potentiometer_Bourns_PTA2043_Single_Slide (pads 1/2/3 + MP), so no
  third-rotary substitution is needed. MPN PTA2043-2015CPB103 (10k
  linear, 20 mm travel). Symbol Device:R_Potentiometer_MountingPin
  carries the MP pad (tied to GND).

Channels: CH0 = pot 1, CH1 = pot 2, CH2 = slider (each through 1k +
10nF RC); CH3 = spare on J3 (1x02 with GND); CH4-CH7 grounded so unused
SAR inputs never float.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-015-pots"

MCP3008_DATASHEET = "https://ww1.microchip.com/downloads/en/DeviceDoc/21295d.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-015 Potentiometer + Slider Bank PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #15 - level L3 (analog input fun board)",
            "2x Piher PT-10 rotary + 1x Bourns PTA2043 slide pot -> MCP3008 CH0-CH2",
            "CH3 spare on J3; CH4-CH7 grounded; 1k+10nF RC per wiper",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "MCP3008")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "R_Potentiometer")
    sch.use_symbol("Device", "R_Potentiometer_MountingPin")
    sch.use_symbol("Connector_Generic", "Conn_01x02")

    sch.text("POTENTIOMETER + SLIDER BANK (MCP3008)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Three knobs the FPGA can read: two rotary thumb pots and a 20 mm slide pot across the\n"
        "3V3 rail, wipers RC-filtered (1k + 10nF, fc ~ 16 kHz) into MCP3008 CH0-CH2. Mixer\n"
        "faders, synth knobs, RGB color mixing, PID setpoints. CH3 is a spare analog input on\n"
        "J3 (next to a GND return); CH4-CH7 are grounded so no SAR input ever floats.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2 (SPI).
    sch.pmod_plug("J1", 45.72, 72, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # MCP3008 (same wiring as axs-031).
    u1x, u1y = 130.0, 70.0
    sch.component(
        adc, "U1", "MCP3008",
        "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", MCP3008_DATASHEET,
        "8-channel 10-bit SAR ADC, SPI, 200 ksps",
        [str(pin) for pin in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP3008-I/SL"},
    )
    channel_nets = ["POT1", "POT2", "SLIDE", "CH3", "GND", "GND", "GND", "GND"]
    for index, net in enumerate(channel_nets):
        sch.label(net, u1x - 15.24, u1y - 7.62 + 2.54 * index, f"u1/ch{index}", 180)
    sch.label("GND", u1x + 5.08, u1y + 15.24, "u1/dgnd")
    sch.label("GND", u1x - 2.54, u1y + 15.24, "u1/agnd")
    sch.label("CS_N", u1x + 15.24, u1y + 5.08, "u1/cs")
    sch.label("MOSI", u1x + 15.24, u1y + 2.54, "u1/din")
    sch.label("ADC_DOUT", u1x + 15.24, u1y, "u1/dout")
    sch.label("SCK", u1x + 15.24, u1y - 2.54, "u1/clk")
    sch.label("3V3", u1x - 2.54, u1y - 12.7, "u1/vref")
    sch.label("3V3", u1x + 5.08, u1y - 12.7, "u1/vdd")

    # The three pots across the rails.
    for i, (net, mpn) in enumerate((("POT1_W", "PT10MV10-103A2020-S"),
                                    ("POT2_W", "PT10MV10-103A2020-S"))):
        rvx, rvy = 180.0, 52.0 + 20 * i
        sch.component(
            "Device:R_Potentiometer", f"RV{i + 1}", "10k ROTARY",
            "Potentiometer_THT:Potentiometer_Piher_PT-10-V10_Vertical",
            "https://www.piher.net/wp-content/uploads/PT10.pdf",
            f"Rotary thumb pot {i + 1}: full-rail, wiper to CH{i}",
            ["1", "2", "3"], rvx, rvy,
            fields={"Manufacturer": "Piher", "MPN": mpn},
        )
        sch.label("3V3", rvx, rvy - 3.81, f"rv{i + 1}/top")
        sch.label(net, rvx + 3.81, rvy, f"rv{i + 1}/wiper")
        sch.label("GND", rvx, rvy + 3.81, f"rv{i + 1}/bottom")
    rvx, rvy = 180.0, 92.0
    sch.component(
        "Device:R_Potentiometer_MountingPin", "RV3", "10k SLIDE",
        "Potentiometer_THT:Potentiometer_Bourns_PTA2043_Single_Slide",
        "https://www.bourns.com/docs/Product-Datasheets/pta.pdf",
        "Slide pot (20 mm travel): full-rail, wiper to CH2",
        ["1", "2", "3", "MP"], rvx, rvy,
        fields={"Manufacturer": "Bourns", "MPN": "PTA2043-2015CPB103"},
    )
    sch.label("3V3", rvx, rvy - 3.81, "rv3/top")
    sch.label("SLIDE_W", rvx + 3.81, rvy, "rv3/wiper")
    sch.label("GND", rvx, rvy + 3.81, "rv3/bottom")
    sch.label("GND", rvx - 5.08, rvy, "rv3/mp", 180)

    # Spare channel header.
    j3x, j3y = 220.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "CH3 SPARE",
        "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "",
        "Spare analog input: CH3 + GND return",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x2 pin header 2.54 mm"},
    )
    sch.label("CH3", j3x - 5.08, j3y, "j3/1", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/2", 180)

    sch.text("WIPER RC FILTERS, SPI SUPPORT, DECOUPLING", 20, 112, 2.5,
             "support-heading", True)
    for i, (raw, cooked, what) in enumerate((("POT1_W", "POT1", "pot 1"),
                                             ("POT2_W", "POT2", "pot 2"),
                                             ("SLIDE_W", "SLIDE", "slider"))):
        sch.passive(
            "Device:R", f"R{i + 1}", "1k", R0603, 30 + 28 * i, 126,
            raw, cooked,
            description=f"RC series element on the {what} wiper",
            fields=resistor_fields("RC0603FR-071KL"),
        )
        sch.passive(
            "Device:C", f"C{i + 1}", "10nF 50V X7R", C0603, 44 + 28 * i, 126,
            cooked, "GND",
            description=f"RC shunt on the {what} wiper: fc ~ 16 kHz",
            fields={"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D"},
        )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 114, 126, "3V3", "CS_N",
        description="~CS idle pull-up so an unconfigured host cannot start a conversion",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 128, 126, "ADC_DOUT", "MISO",
        description="Series protection on the ADC-driven DOUT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 142, 126, "3V3", "GND",
        description="VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C5", "100nF 16V X7R", C0603, 156, 126, "3V3", "GND",
        description="VREF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C6", "1uF 10V X7R", C0603, 170, 126, "3V3", "GND",
        description="Supply bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 188, 126)
    sch.power_flag("#FLG02", "GND", 202, 126)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI)\n"
        "1 ~CS   2 MOSI   3 MISO (via 100R)   4 SCK   5 GND   6 3V3\n"
        "7-10 NC   11 GND   12 3V3\n"
        "MCP3008 channels: CH0 pot 1, CH1 pot 2, CH2 slider, CH3 spare (J3), CH4-CH7 = GND.\n"
        "VREF = VDD = 3V3: knob position maps linearly to the full 10-bit scale.",
        20, 156, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#15 potentiometer + slider bank, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
