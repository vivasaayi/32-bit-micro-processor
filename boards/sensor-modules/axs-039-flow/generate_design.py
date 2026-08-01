#!/usr/bin/env python3
"""Generate the AXS-039 liquid-flow meter carrier PMOD module design.

Catalog entry #39 (L2, GPIO) in boards/sensor-modules/README.md. Socketed
carrier (same pattern as axs-046-gps) for a 3-wire hall-effect turbine flow
meter (YF-S201 class): the turbine spins a magnet past a hall sensor whose
open-collector output pulses at a rate proportional to flow.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-039-flow"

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
        title="AXS-039 Liquid Flow Meter Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #39 - level L2 (pulse counting, K-factor)",
            "Carrier socket for a 3-wire hall turbine flow meter (YF-S201 class)",
            "PMOD Type 1: pin 1 FLOW (pulse train, f = K x flow rate), rest NC",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("HALL TURBINE FLOW METER CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: frequency as a measurand. The turbine's hall sensor emits open-collector\n"
        "pulses; count them per gate interval and apply the K-factor to get L/min. J2 pin order is\n"
        "VCC / SIGNAL / GND. CHECK YOUR METER RUNS AT 3.3 V - the classic YF-S201 is specified\n"
        "5-18 V; use a 3.3 V-capable variant or a verified-at-3V3 unit. Never feed 5 V into PMOD.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "FLOW",
        2: None,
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

    # Flow-meter socket: VCC, SIGNAL, GND.
    j2x, j2y = 120.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "FLOW METER SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x03_P2.54mm_Vertical", "",
        "Socket for a 3-wire hall turbine flow meter cable, pin order VCC/SIGNAL/GND",
        ["1", "2", "3"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x3 pin socket 2.54 mm",
            "PlugIn": "YF-S201-class turbine flow meter, 3.3 V-capable variant",
        },
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/vcc", 180)
    sch.label("FLOW_RAW", j2x - 5.08, j2y, "j2/signal", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    sch.text("PULL-UP, SERIES PROTECTION, DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 120, "3V3", "FLOW_RAW",
        description="Pull-up for the meter's open-collector hall output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 120, "FLOW_RAW", "FLOW",
        description="Series protection on the module-driven FLOW line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 120, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 72, 120, "3V3", "GND",
        description="Bulk reservoir at the flow-meter socket (cable inductance + hall switching)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 120)
    sch.power_flag("#FLG02", "GND", 104, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 FLOW   2 NC     3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC    10 NC   11 GND  12 3V3\n"
        "FLOW idles high; the hall output pulls it low once per turbine pole pass.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#39 hall turbine flow meter carrier, level L2, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
