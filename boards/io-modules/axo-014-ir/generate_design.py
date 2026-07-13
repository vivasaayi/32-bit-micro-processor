#!/usr/bin/env python3
"""Generate the AXO-014 IR remote link PMOD module design.

Catalog entry #14 (L3, demodulated GPIO) in boards/io-modules/README.md.
Both halves of an IR remote link on one module: a Vishay TSDP34138
38 kHz demodulating receiver (RX) and a TSAL6400 940 nm emitter driven
by an AO3400A low-side N-FET (TX). NEC decode AND encode in fabric
(nec_ir_rx/tx HDL cores).

Receiver output type - VERIFIED: the stock Interface_Optical:TSDP341xx
symbol types pin 1 OUT as `output` (push-pull), matching the TSDP341xx
datasheet's push-pull driver stage (unlike TSOP parts whose active-low
output relies on an internal ~30k pull-up), so NO external pull-up is
fitted; OUT passes the standard 100R series to PMOD 1.

Receiver supply RC - the TSDP341xx datasheet application circuit
recommends an R-C filter in Vs (47R with >= 4.7uF) to suppress supply
disturbances; fitted here as 47R + 10uF (plus 100nF at the pin).

Emitter current math (stated in README): I_F = (3.3 - V_F(TSAL6400,
~1.35 V) - I*Rds(on)(AO3400A, ~30 mOhm)) / 33R ~ 57 mA peak. That is
below the TSAL6400 100 mA continuous rating, so even a stuck-high
IR_TX cannot damage the LED - but the 33R ballast is an 0805 (P_peak =
I^2*R ~ 107 mW exceeds an 0603's 100 mW rating at DC). Normal use is a
38 kHz carrier (50% duty) gated by NEC bursts: average current < 20 mA.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-014-ir"

TSDP_DATASHEET = "https://www.vishay.com/docs/82486/tsdp341.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-014 IR Remote Link PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #14 - level L3 (NEC decode AND encode in fabric)",
            "RX: TSDP34138 38 kHz demodulator, push-pull OUT via 100R; 47R+10uF supply RC",
            "TX: TSAL6400 via AO3400A low-side, 33R ballast, ~57 mA peak (38 kHz carrier only)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    rx = sch.use_symbol("Interface_Optical", "TSDP341xx")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "LED")
    sch.use_symbol("Transistor_FET", "AO3400A")

    sch.text("IR REMOTE LINK: 38 kHz RX + 940 nm TX", 20, 18, 2.5, "heading", True)
    sch.text(
        "The NEC protocol lesson, both directions. RX: the TSDP34138 strips the 38 kHz carrier and\n"
        "hands the FPGA a clean demodulated bitstream (idle high, active low) - decode addresses/\n"
        "commands from any TV remote (nec_ir_rx core). TX: the FPGA generates its own 38 kHz\n"
        "carrier, gates it with NEC bursts (nec_ir_tx core), and blasts the TSAL6400 - remote-\n"
        "control the actuator-line robot. Drive IR_TX with the CARRIER, never DC-high (~57 mA).",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 72, {
        1: "IR_RX",
        2: "IR_TX",
        3: None,
        4: None,
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # --- receiver ------------------------------------------------------------
    u1x, u1y = 125.0, 65.0
    sch.component(
        rx, "U1", "TSDP34138", "OptoDevice:Vishay_MOLD-3Pin", TSDP_DATASHEET,
        "IR receiver for data links, 38 kHz carrier, 940 nm, push-pull output",
        ["1", "2", "3"], u1x, u1y,
        fields={"Manufacturer": "Vishay", "MPN": "TSDP34138"},
    )
    sch.label("IR_OUT", u1x + 10.16, u1y, "u1/out")
    sch.label("IR_VS", u1x + 10.16, u1y - 5.08, "u1/vs")
    sch.label("GND", u1x + 10.16, u1y + 5.08, "u1/gnd")

    sch.text("RX SUPPLY RC (TSDP DATASHEET APP CIRCUIT) + OUTPUT SERIES", 20, 95, 2.5,
             "rx-heading", True)
    sch.passive(
        "Device:R", "R1", "47R", R0603, 30, 110, "3V3", "IR_VS",
        description="Receiver supply RC filter series element (datasheet app circuit)",
        fields=resistor_fields("RC0603FR-0747RL"),
    )
    sch.passive(
        "Device:C", "C1", "10uF 10V X5R", C0805, 44, 110, "IR_VS", "GND",
        description="Receiver supply RC filter bulk (datasheet recommends >= 4.7uF)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 58, 110, "IR_VS", "GND",
        description="Receiver Vs pin decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 72, 110, "IR_OUT", "IR_RX",
        description="Series protection on the receiver-driven (push-pull) output line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    # --- emitter -------------------------------------------------------------
    sch.text("TX: TSAL6400 + AO3400A LOW-SIDE SWITCH", 20, 130, 2.5, "tx-heading", True)
    sch.passive(
        "Device:R", "R3", "33R", R0805, 30, 145, "3V3", "LED_A",
        description="Emitter ballast: (3.3 - 1.35 - Rds*I)/33 ~ 57 mA peak; 0805 for I^2R",
        fields={"Manufacturer": "Yageo", "MPN": "RC0805FR-0733RL", "Datasheet": YAGEO},
    )
    d1x, d1y = 50.0, 145.0
    sch.component(
        "Device:LED", "D1", "TSAL6400", "LED_THT:LED_D5.0mm_IRBlack",
        "https://www.vishay.com/docs/81011/tsal6400.pdf",
        "940 nm 5 mm IR emitter, 100 mA continuous / 200 mA pulse",
        ["1", "2"], d1x, d1y,
        fields={"Manufacturer": "Vishay", "MPN": "TSAL6400"},
    )
    sch.label("LED_K", d1x - 3.81, d1y, "d1/k", 180)
    sch.label("LED_A", d1x + 3.81, d1y, "d1/a")
    q1x, q1y = 70.0, 145.0
    sch.component(
        "Transistor_FET:AO3400A", "Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23",
        "http://www.aosmd.com/pdfs/datasheet/AO3400A.pdf",
        "Emitter low-side switch (N-channel, 5.7 A, ~30 mOhm at 2.5 Vgs)",
        ["1", "2", "3"], q1x, q1y,
        fields={"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3400A"},
    )
    sch.label("IR_TX_G", q1x - 5.08, q1y, "q1/gate", 180)
    sch.label("GND", q1x + 2.54, q1y + 5.08, "q1/source")
    sch.label("LED_K", q1x + 2.54, q1y - 5.08, "q1/drain")
    sch.passive(
        "Device:R", "R4", "1k", R0603, 86, 145, "IR_TX", "IR_TX_G",
        description="Gate series resistor from PMOD 2",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 100, 145, "IR_TX_G", "GND",
        description="Gate pull-down: emitter OFF while the host pin is unconfigured",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    sch.power_flag("#FLG01", "3V3", 118, 145)
    sch.power_flag("#FLG02", "GND", 132, 145)
    # IR_VS is sourced through R1, so it needs its own ERC source marker
    # (same pattern as axs-034's VIN_P).
    sch.power_flag("#FLG03", "IR_VS", 146, 145)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 IR_RX (demodulated, idle high)   2 IR_TX (38 kHz carrier, active high)   3/4 NC\n"
        "5 GND   6 3V3   7-10 NC   11 GND   12 3V3\n"
        "TX duty: NEC = 562.5 us bursts of 38 kHz at 50% carrier duty -> average LED current\n"
        "< 20 mA. Peak 57 mA < 100 mA continuous rating, so no duty limit can damage the part;\n"
        "still gate the carrier, a DC-high IR_TX just wastes 190 mW and blinds the room's RXs.",
        20, 178, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#14 IR remote link, level L3, demodulated GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
