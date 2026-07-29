#!/usr/bin/env python3
"""Generate the AXL-004 protocol breakout / exerciser PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (the "sacrificial first-lab" pass-through exerciser):
- Host PMOD plug J1 on the bottom edge (rot 270), body flush to the edge, the
  6 mm mating pins overhanging toward the host socket. J1 carries 3.3V logic
  only.
- Eight 100R series-protection resistors R1..R8 sit in a row just above the
  plug, one per signal, in the straight path from host SIG to DUT. Their
  physical order is chosen so the eight SIG fan-outs from the plug do not
  cross on F.Cu.
- DUT socket J2 (2x06 vertical) on the top-left; labeled 1x10 probe header J3
  on the far right. Every DUT node lands on both, so a probe (AXL-001) clips
  onto the exact signal reaching the module under test.
- GND pours on both layers carry GND (through-hole/plated pads stitched with
  vias); 3V3 and every SIG/DUT signal routed explicitly. Each DUT net is a
  single horizontal run that spans the board on B.Cu at its own y-lane, tapped
  from the resistor by an F.Cu via; near J2 the far column escapes up the left
  margin. This keeps every horizontal DUT run parallel (no B.Cu crossings) and
  every vertical tap on F.Cu at a unique x (no F.Cu crossings).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-004-breakout"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-004 Protocol Breakout / Exerciser PMOD Module",
    rev="0.1-layout",
    size=(58.0, 44.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SIG1": "/SIG1", "SIG2": "/SIG2", "SIG3": "/SIG3", "SIG4": "/SIG4",
    "SIG5": "/SIG5", "SIG6": "/SIG6", "SIG7": "/SIG7", "SIG8": "/SIG8",
    "DUT1": "/DUT1", "DUT2": "/DUT2", "DUT3": "/DUT3", "DUT4": "/DUT4",
    "DUT5": "/DUT5", "DUT6": "/DUT6", "DUT7": "/DUT7", "DUT8": "/DUT8",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 121.0, 138.5, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_2x06_P2.54mm_Vertical",
        "J2", "PMOD SOCKET (DUT)", 109.0, 107.0, 0, hide_reference=False)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x10_P2.54mm_Vertical",
        "J3", "PROBE HEADER", 150.0, 107.0, 0, hide_reference=False)

# Physical R positions (x) chosen so the SIG fan-out from J1 is monotonic and
# planar on F.Cu.  Order (left->right): R4 R8 R3 R7 R2 R6 R1 R5.
RES_X = {"R1": 136.0, "R2": 130.0, "R3": 124.0, "R4": 118.0,
         "R5": 139.0, "R6": 133.0, "R7": 127.0, "R8": 121.0}
for ref, x in RES_X.items():
    pcb.add("Resistor_SMD", "R_0603_1608Metric", ref, "100R", x, 126.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 female socket 2.54 mm (right-angle for edge mount)",
           "Description": "PMOD socket for the module under test (right-angle preferred at layout; vertical stock fp)"},
    "J3": {"Manufacturer": "generic",
           "MPN": "TBD: 1x10 vertical 2.54 mm male pin header",
           "Description": "Labeled probe row: 1-8 = DUT1-DUT8, 9 = GND, 10 = 3V3"},
})
for i in range(1, 9):
    pcb.set_fields({
        f"R{i}": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL",
                  "Datasheet": YAGEO,
                  "Description": f"Series protection between host SIG{i} and DUT{i} (shorts survive)"},
    })

# --- pad nets --------------------------------------------------------------
# J1/J2 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "SIG1", "3": "SIG2", "5": "SIG3", "7": "SIG4", "9": "GND", "11": "3V3",
        "2": "SIG5", "4": "SIG6", "6": "SIG7", "8": "SIG8", "10": "GND", "12": "3V3",
    },
    "J2": {
        "1": "DUT1", "3": "DUT2", "5": "DUT3", "7": "DUT4", "9": "GND", "11": "3V3",
        "2": "DUT5", "4": "DUT6", "6": "DUT7", "8": "DUT8", "10": "GND", "12": "3V3",
    },
    "J3": {
        "1": "DUT1", "2": "DUT2", "3": "DUT3", "4": "DUT4", "5": "DUT5",
        "6": "DUT6", "7": "DUT7", "8": "DUT8", "9": "GND", "10": "3V3",
    },
    "R1": {"1": "SIG1", "2": "DUT1"},
    "R2": {"1": "SIG2", "2": "DUT2"},
    "R3": {"1": "SIG3", "2": "DUT3"},
    "R4": {"1": "SIG4", "2": "DUT4"},
    "R5": {"1": "SIG5", "2": "DUT5"},
    "R6": {"1": "SIG6", "2": "DUT6"},
    "R7": {"1": "SIG7", "2": "DUT7"},
    "R8": {"1": "SIG8", "2": "DUT8"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

pcb.save()
