#!/usr/bin/env python3
"""Generate the AXC-005 nRF24L01+ socket-carrier PMOD module design.

Catalog entry #5 (L3, SPI + CE/IRQ) in boards/comms-modules/README.md.
Socket carrier for the ubiquitous nRF24L01+ breakout (standard 2x4 header,
no custom footprint). Big local bulk at the socket: brownout during TX
ramp-up is the classic nRF24 field failure.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-005-nrf24"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXC-005 nRF24L01+ Socket Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #5 - level L3 (SPI + CE/IRQ)",
            "PMOD Type 2A: 1 ~CS(CSN), 2 MOSI, 3 MISO, 4 SCK, 7 IRQ, 8 CE",
            "J2 = standard nRF24 2x4 socket; check breakout orientation before power",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_02x04_Odd_Even")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("nRF24L01+ SOCKET CARRIER (2.4 GHz PACKET RADIO)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Carrier for the classic nRF24L01+ breakout: 2 Mbit ShockBurst packets, auto-ack,\n"
        "6 RX pipes - the cheap two-way robot remote. Pairs with the joystick module (axo-013)\n"
        "and the actuator line. SPI mode 0, <= 8 MHz (10 MHz absolute max).\n"
        "ORIENTATION WARNING: J2 pin 1 is the breakout's GND corner - match the breakout's\n"
        "own 2x4 key/silkscreen before plugging in; a reversed module swaps VCC onto GND.",
        20, 30, 1.25, "heading-note",
    )

    # --- PMOD (Type 2A) ---------------------------------------------------------
    sch.pmod_plug("J1", 45.72, 75, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "IRQ_N",
        8: "CE",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # --- nRF24 socket (standard 2x4: 1 GND, 2 VCC, 3 CE, 4 CSN, 5 SCK, 6 MOSI,
    # 7 MISO, 8 IRQ) --------------------------------------------------------------
    j2x, j2y = 130.0, 75.0
    sch.component(
        "Connector_Generic:Conn_02x04_Odd_Even", "J2", "nRF24 SOCKET (2x4)",
        "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical", "",
        "Socket for an nRF24L01+ breakout: 1 GND, 2 VCC, 3 CE, 4 CSN, 5 SCK, 6 MOSI, 7 MISO, 8 IRQ",
        [str(pin) for pin in range(1, 9)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 2x4 pin socket 2.54 mm",
            "PlugIn": "nRF24L01+ breakout (3.3 V supply, 5 V-tolerant logic NOT assumed)",
        },
    )
    sch.label("GND", j2x - 5.08, j2y - 2.54, "j2/gnd", 180)
    sch.label("3V3", j2x + 7.62, j2y - 2.54, "j2/vcc")
    sch.label("CE", j2x - 5.08, j2y, "j2/ce", 180)
    sch.label("CS_N", j2x + 7.62, j2y, "j2/csn")
    sch.label("SCK", j2x - 5.08, j2y + 2.54, "j2/sck", 180)
    sch.label("MOSI", j2x + 7.62, j2y + 2.54, "j2/mosi")
    sch.label("NRF_MISO", j2x - 5.08, j2y + 5.08, "j2/miso", 180)
    sch.label("NRF_IRQ", j2x + 7.62, j2y + 5.08, "j2/irq")

    # --- support -------------------------------------------------------------------
    sch.text("LINE CONDITIONING AND SOCKET BULK", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "NRF_MISO", "MISO",
        description="Series protection on the module-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 120, "NRF_IRQ", "IRQ_N",
        description="Series protection on the module-driven ~IRQ line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 120, "3V3", "NRF_IRQ",
        description="~IRQ pull-up (active-low interrupt, pulled up on-module per line rule)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 72, 120, "CE", "GND",
        description="CE pull-DOWN: radio stays in standby until the host drives CE high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 120, "3V3", "GND",
        description="Socket HF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 100, 120, "3V3", "GND",
        description="Socket bulk: nRF24 TX ramp brownout is the classic failure",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C3", "10uF 10V X5R", C0805, 114, 120, "3V3", "GND",
        description="Socket bulk (second reservoir)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 120)
    sch.power_flag("#FLG02", "GND", 146, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS (CSN)   2 MOSI   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 ~IRQ        8 CE     9 NC     10 NC   11 GND  12 3V3\n"
        "CE idles low (standby-I); pulse CE >10 us to fire a packet, hold high to listen.\n"
        "RF KEEP-OUT: keep the socket end clear so the breakout's PCB antenna hangs off-board.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#5 nRF24L01+ socket carrier, level L3, SPI + CE/IRQ",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
