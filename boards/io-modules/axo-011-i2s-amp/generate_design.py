#!/usr/bin/env python3
"""Generate the AXO-011 MAX98357A I2S class-D amplifier PMOD module design.

Catalog entry #11 (L4, I2S) in boards/io-modules/README.md. Completes the
audio path the I2S mics (axs-028/029) started: record -> filter in fabric ->
play back. PMOD Type 7 with the host driving the DAC-data slot on pin 2,
exactly per boards/pmod-common/PMOD-SPEC-NOTES.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, embedded_symbol, generate_project_file

PROJECT = "axo-011-i2s-amp"

MAX98357_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
TQFN16 = "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
SJ3_BRIDGED = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
SJ3_OPEN = "Jumper:SolderJumper-3_P1.3mm_Open_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-011 MAX98357A I2S Class-D Amplifier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #11 - level L4 (I2S playback, i2s_tx core)",
            "PMOD Type 7: 1 LRCLK, 2 DIN (DAC data, host-driven), 4 BCLK",
            "3V3-only: ~1.4 W into 4R at 3.3 V (vs ~3.2 W at 5 V) - plenty for the lesson",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # Stock Audio:MAX98357A, with one ERC-type correction: the library types
    # the exposed pad (pin 17) "unspecified", which trips a pin_to_pin warning
    # against the power_in GND pin on the same net. The pad is electrically a
    # passive ground/thermal connection; retype it passive. Geometry untouched.
    amp_block = embedded_symbol("Audio", "MAX98357A")
    assert amp_block.count("(pin unspecified line") == 1  # only the PAD pin
    sch.use_custom_symbol(amp_block.replace("(pin unspecified line", "(pin passive line"))
    amp = "Audio:MAX98357A"
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")
    sch.use_symbol("Jumper", "SolderJumper_3_Open")
    sch.use_symbol("Connector_Generic", "Conn_01x02")

    sch.text("MAX98357A I2S CLASS-D AMPLIFIER", 20, 18, 2.5, "heading", True)
    sch.text(
        "The playback end of the platform's audio path: the host's i2s_tx core streams 16/24/32-bit\n"
        "frames (BCLK up to 12.288 MHz, 8-96 kHz sample rates) and the amp's DAC + class-D bridge\n"
        "drives the speaker directly - no analog signal chain to build. Pairs with axs-028/029 for\n"
        "record -> DSP in fabric -> playback.\n"
        "POWER: runs from PMOD 3V3. A bridged class-D delivers ~1.4 W into 4R at 3.3 V (~3.2 W\n"
        "needs 5 V, per datasheet output-power curves) - loud enough for the lesson, and it keeps\n"
        "the module rail-simple. Keep average draw modest: sustained full-scale sine into 4R\n"
        "exceeds the ~100 mA PMOD guidance; music/speech duty cycles are fine.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 7 I2S: host drives the DAC-data slot (pin 2).
    sch.pmod_plug("J1", 45.72, 85, {
        1: "LRCLK",
        2: "DIN",
        3: None,
        4: "BCLK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # MAX98357A.
    u1x, u1y = 120.0, 70.0
    sch.component(
        amp, "U1", "MAX98357A", TQFN16, MAX98357_DATASHEET,
        "PCM-input class-D mono amplifier, I2S, 3.2 W at 5 V / ~1.4 W at 3.3 V into 4R",
        [str(p) for p in range(1, 18)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices (Maxim)", "MPN": "MAX98357AETE+T"},
    )
    sch.label("DIN", u1x - 12.7, u1y - 7.62, "u1/din", 180)
    sch.label("BCLK", u1x - 12.7, u1y - 5.08, "u1/bclk", 180)
    sch.label("LRCLK", u1x - 12.7, u1y - 2.54, "u1/lrclk", 180)
    sch.label("SD_MODE", u1x - 12.7, u1y + 2.54, "u1/sdmode", 180)
    sch.label("GAIN", u1x - 12.7, u1y + 5.08, "u1/gain", 180)
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")          # pins 7+8 stacked
    sch.label("GND", u1x - 2.54, u1y + 12.7, "u1/gnd")   # pins 3/11/15 stacked
    sch.label("GND", u1x + 2.54, u1y + 12.7, "u1/pad")   # exposed pad to GND
    sch.label("SPK_P", u1x + 12.7, u1y - 7.62, "u1/outp")
    sch.label("SPK_N", u1x + 12.7, u1y - 5.08, "u1/outn")
    # Pins 5/6/12/13 are library-typed no_connect: nothing to place.

    # Speaker terminal: class-D bridge output, BOTH terminals hot (never
    # ground either side, never share speaker returns between modules).
    j2x, j2y = 180.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "SPEAKER 4-8R", MKDS2, "",
        "Speaker output: 1 OUT+ 2 OUT- (bridge-tied load - do NOT ground either terminal)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("SPK_P", j2x - 5.08, j2y, "j2/p", 180)
    sch.label("SPK_N", j2x - 5.08, j2y + 2.54, "j2/n", 180)

    # SD_MODE strap. The pin has an internal 100k pull-down; the datasheet
    # selects channel mode by the DIVIDED voltage a series resistor to VDD
    # produces against it:
    #   < 0.16 V            shutdown
    #   0.16 - 0.77 V       output = (LEFT+RIGHT)/2
    #   0.77 - 1.4 V        output = RIGHT
    #   > 1.4 V             output = LEFT
    # JP1 default 1-2: SD_MODE -> R1 1M -> 3V3 gives 3.3*100k/1.1M = 0.30 V =
    # (L+R)/2 (the mono default we want). Bridge 2-3 instead: SD_MODE to GND =
    # hard shutdown. For RIGHT fit R1=220k (1.03 V); for LEFT fit R1=100k (1.65 V).
    sch.text("SD_MODE AND GAIN STRAPS", 20, 118, 2.5, "strap-heading", True)
    jp1x, jp1y = 40.0, 133.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "SD_MODE", SJ3_BRIDGED, "",
        "1-2 (default): SD_MODE via R1 to 3V3 = (L+R)/2 mono; 2-3: GND = shutdown",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SD_SEL", jp1x - 5.08, jp1y, "jp1/sel", 180)
    sch.label("GND", jp1x + 5.08, jp1y, "jp1/gnd")
    sch.label("SD_MODE", jp1x, jp1y + 3.81, "jp1/common")
    sch.passive(
        "Device:R", "R1", "1M", R0603, 60, 133, "3V3", "SD_SEL",
        description="SD_MODE select: 1M vs internal 100k pull-down = 0.30 V = (L+R)/2; 220k = RIGHT, 100k = LEFT",
        fields=resistor_fields("RC0603FR-071ML"),
    )

    # GAIN_SLOT strap per datasheet gain table:
    #   100k to GND 15 dB | GND 12 dB | OPEN 9 dB (default) | VDD 6 dB | 100k to VDD 3 dB
    # JP2 is an OPEN 3-way jumper: unbridged = 9 dB default; bridge 1-2 for
    # 12 dB, 2-3 for 6 dB (fit a 100k in series by hand for the 15/3 dB corners).
    jp2x, jp2y = 85.0, 133.0
    sch.component(
        "Jumper:SolderJumper_3_Open", "JP2", "GAIN 12/9/6dB", SJ3_OPEN, "",
        "Open (default): GAIN floats = 9 dB; bridge 1-2 GND = 12 dB; bridge 2-3 3V3 = 6 dB",
        ["1", "2", "3"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp2x - 5.08, jp2y, "jp2/gnd", 180)
    sch.label("3V3", jp2x + 5.08, jp2y, "jp2/vdd")
    sch.label("GAIN", jp2x, jp2y + 3.81, "jp2/common")

    # Decoupling: datasheet asks for 10uF + 100nF at VDD (class-D peak currents).
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 115, 133, "3V3", "GND",
        description="VDD decoupling at U1",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 129, 133, "3V3", "GND",
        description="VDD bulk for class-D switching/audio peaks",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 147, 133)
    sch.power_flag("#FLG02", "GND", 161, 133)

    sch.text(
        "PMOD PIN MAP (TYPE 7 I2S, HOST IS CONTROLLER, DAC-DATA SLOT)\n"
        "1 LRCLK   2 DIN (host out)   3 NC (ADC slot unused)   4 BCLK   5 GND   6 3V3\n"
        "7 NC      8 NC               9 NC (no MCLK needed)    10 NC    11 GND  12 3V3\n"
        "MAX98357A auto-detects the clock ratio; standard I2S framing, 16-32 BCLK/channel.\n"
        "With SD_MODE at (L+R)/2 send a normal stereo frame and the amp mixes it to mono.",
        20, 158, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#11 MAX98357A I2S class-D amp, level L4, I2S",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
