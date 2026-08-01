#!/usr/bin/env python3
"""Apply reviewed post-autorouter plane stitches and refill the production PCB."""

from __future__ import annotations

import argparse
from pathlib import Path

import pcbnew

from qualified_parts import qualified_fields


HERE = Path(__file__).resolve().parent
DEFAULT_BOARD = HERE / "usb-c-pd-trigger.kicad_pcb"


def mm(value: float) -> int:
    return pcbnew.FromMM(value)


def point(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--board", type=Path, default=DEFAULT_BOARD)
parser.add_argument("--session", type=Path, help="optional Freerouting .ses to import first")
args = parser.parse_args()

board_path = args.board.expanduser().resolve()
board = pcbnew.LoadBoard(str(board_path))
if args.session:
    session = args.session.expanduser().resolve()
    if not pcbnew.ImportSpecctraSES(board, str(session)):
        raise SystemExit(f"Specctra session import failed: {session}")


def net(name: str) -> pcbnew.NETINFO_ITEM:
    item = board.FindNet(name)
    if item is None:
        raise KeyError(name)
    return item


def add_via(net_name: str, x: float, y: float, size: float = 0.60, drill: float = 0.30) -> None:
    target = point(x, y)
    for item in board.GetTracks():
        if (
            isinstance(item, pcbnew.PCB_VIA)
            and item.GetNetname() == net_name
            and item.GetPosition() == target
        ):
            return
    item = pcbnew.PCB_VIA(board)
    item.SetPosition(target)
    item.SetWidth(mm(size))
    item.SetDrill(mm(drill))
    item.SetNet(net(net_name))
    board.Add(item)


def add_track(
    net_name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    width: float,
    layer: int,
) -> None:
    a, b = point(*start), point(*end)
    expected = {(a.x, a.y), (b.x, b.y)}
    for item in board.GetTracks():
        if (
            isinstance(item, pcbnew.PCB_TRACK)
            and not isinstance(item, pcbnew.PCB_VIA)
            and item.GetNetname() == net_name
            and item.GetLayer() == layer
            and {
                (item.GetStart().x, item.GetStart().y),
                (item.GetEnd().x, item.GetEnd().y),
            }
            == expected
        ):
            return
    item = pcbnew.PCB_TRACK(board)
    item.SetStart(a)
    item.SetEnd(b)
    item.SetWidth(mm(width))
    item.SetLayer(layer)
    item.SetNet(net(net_name))
    board.Add(item)


# U1 pin 16 sits on a raw-VBUS top-pour peninsula.  This via lands inside that
# exact polygon and ties it to the reserved In2 raw-VBUS plane.
add_via("/VBUS_RAW", 117.50, 129.50, 0.55, 0.25)

# Two PD_VBUS top-pour peninsulas need their own plane contacts.  The upper
# contact uses a short In2 link to the existing 150/130 mm stitching via.
add_via("/PD_VBUS", 150.00, 127.00, 0.55, 0.25)
add_track("/PD_VBUS", (150.00, 127.00), (150.00, 130.00), 0.50, pcbnew.In2_Cu)
add_via("/PD_VBUS", 156.00, 132.00, 0.55, 0.25)

# The RPW land pattern provides long central IN/OUT bars.  VOUT leaves the
# lower end of pad 6, away from ILM/ITIMER, then changes to the reserved In2
# power layer.  Remove both superseded right-hand candidates when rerunning on
# an intermediate board.
legacy_vias = (
    point(162.70, 134.00),
    point(162.40, 134.00),
    point(160.225, 136.00),
    point(164.00, 136.00),
)
legacy_via_xy = {(p.x, p.y) for p in legacy_vias}
legacy_tracks = {
    frozenset({(mm(160.225), mm(134.00)), (mm(162.70), mm(134.00))}),
    frozenset({(mm(162.70), mm(134.00)), (mm(164.30), mm(134.00))}),
    frozenset({(mm(162.40), mm(134.00)), (mm(164.30), mm(134.00))}),
    frozenset({(mm(160.225), mm(134.00)), (mm(160.225), mm(136.00))}),
    frozenset({(mm(160.225), mm(136.00)), (mm(164.30), mm(136.00))}),
}
to_remove = []
for item in list(board.GetTracks()):
    if item.GetNetname() != "/VOUT":
        continue
    if (
        isinstance(item, pcbnew.PCB_VIA)
        and (item.GetPosition().x, item.GetPosition().y) in legacy_via_xy
    ):
        to_remove.append(item)
    elif (
        isinstance(item, pcbnew.PCB_TRACK)
        and not isinstance(item, pcbnew.PCB_VIA)
        and frozenset(
            {
                (item.GetStart().x, item.GetStart().y),
                (item.GetEnd().x, item.GetEnd().y),
            }
        )
        in legacy_tracks
    ):
        to_remove.append(item)
for item in to_remove:
    board.Remove(item)

add_track("/VOUT", (160.225, 134.00), (160.225, 135.90), 0.25, pcbnew.F_Cu)
add_track("/VOUT", (160.225, 135.90), (160.95, 135.90), 0.70, pcbnew.F_Cu)
add_via("/VOUT", 160.225, 135.90, 0.70, 0.35)
add_via("/VOUT", 160.95, 135.90, 0.70, 0.35)
add_track("/VOUT", (160.225, 135.90), (164.30, 135.90), 0.80, pcbnew.In2_Cu)
add_via("/VOUT", 164.30, 135.90, 0.70, 0.35)

# The seed board carried a redundant GND stitch 0.175 mm off the endpoint of
# R23's ground-pad escape.  The routed endpoint already has a centered stitch.
for item in list(board.GetTracks()):
    if (
        isinstance(item, pcbnew.PCB_VIA)
        and item.GetNetname() == "/GND"
        and item.GetPosition() == point(112.00, 131.00)
    ):
        board.Remove(item)


def synchronize_rpw_footprint() -> None:
    """Replace U2 with the UUID-preserved qualified library copy."""

    old = board.FindFootprintByReference("U2")
    library = HERE / "AruviX_PD_Trigger.pretty"
    name = "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm"
    new = pcbnew.PCB_IO_KICAD_SEXPR().FootprintLoad(str(library), name, True)
    if new is None:
        raise RuntimeError(f"Unable to load qualified footprint {library}:{name}")

    pad_nets = {pad.GetNumber(): pad.GetNet() for pad in old.Pads()}
    new.SetFPIDAsString(f"AruviX_PD_Trigger:{name}")
    new.SetReference(old.GetReference())
    new.SetValue(old.GetValue())
    new.SetPosition(old.GetPosition())
    new.SetOrientation(old.GetOrientation())
    new.SetPath(old.GetPath())
    new.SetDNP(old.IsDNP())
    new.SetAttributes(old.GetAttributes())
    for pad in new.Pads():
        pad.SetNet(pad_nets[pad.GetNumber()])

    board.Remove(old)
    board.Add(new)


synchronize_rpw_footprint()


def synchronize_quiet_analog_resistors() -> None:
    """Apply the reviewed no-silkscreen 0603 land pattern to the dense row."""

    library = HERE / "AruviX_PD_Trigger.pretty"
    name = "R_0603_1608Metric_NoSilk"
    master = pcbnew.PCB_IO_KICAD_SEXPR().FootprintLoad(str(library), name, False)
    if master is None:
        raise RuntimeError(f"Unable to load reviewed footprint {library}:{name}")
    for reference in ("R12", "R14", "R15", "R16", "R18", "R19", "R20", "R21"):
        old = board.FindFootprintByReference(reference)
        new = pcbnew.FOOTPRINT(master)
        pad_nets = {pad.GetNumber(): pad.GetNet() for pad in old.Pads()}
        new.SetFPIDAsString(f"AruviX_PD_Trigger:{name}")
        new.SetReference(reference)
        new.SetValue(old.GetValue())
        new.SetPosition(old.GetPosition())
        new.SetOrientation(old.GetOrientation())
        new.SetPath(old.GetPath())
        new.SetDNP(old.IsDNP())
        new.Reference().SetLayer(pcbnew.F_Fab)
        new.Reference().SetVisible(True)
        new.Value().SetLayer(pcbnew.F_Fab)
        for pad in new.Pads():
            pad.SetNet(pad_nets[pad.GetNumber()])
        board.Remove(old)
        board.Add(new)


def remove_legacy_uvlo_bottom_resistor() -> None:
    """Remove rev-0.1's obsolete divider leg and its short signal stub."""

    footprint = board.FindFootprintByReference("R13")
    if footprint is not None:
        board.Remove(footprint)
    obsolete_segments = {
        frozenset({
            (mm(153.761), mm(120.064)),
            (mm(154.000), mm(119.825)),
        }),
        frozenset({
            (mm(152.6311), mm(120.064)),
            (mm(153.7610), mm(120.064)),
        }),
    }
    for item in list(board.GetTracks()):
        if (
            isinstance(item, pcbnew.PCB_TRACK)
            and not isinstance(item, pcbnew.PCB_VIA)
            and item.GetNetname() == "/EN_UVLO"
            and frozenset({
                (item.GetStart().x, item.GetStart().y),
                (item.GetEnd().x, item.GetEnd().y),
            }) in obsolete_segments
        ):
            board.Remove(item)


remove_legacy_uvlo_bottom_resistor()
synchronize_quiet_analog_resistors()


def synchronize_output_connector() -> None:
    """Replace the prototype terminal with the tape-and-reel core output."""

    old = board.FindFootprintByReference("J4")
    library = Path(
        "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/"
        "Connector_Molex.pretty"
    )
    name = "Molex_Micro-Fit_3.0_43650-0210_1x02-1MP_P3.00mm_Horizontal_PnP"
    new = pcbnew.PCB_IO_KICAD_SEXPR().FootprintLoad(str(library), name, False)
    if new is None:
        raise RuntimeError(f"Unable to load qualified output footprint {library}:{name}")

    pad_nets = {pad.GetNumber(): pad.GetNet() for pad in old.Pads()}
    new.SetFPIDAsString(f"Connector_Molex:{name}")
    new.SetReference("J4")
    new.SetValue("FULL LOAD SMT POWER OUT")
    new.SetPosition(point(199.70, 129.00))
    new.SetOrientationDegrees(270)
    new.SetPath(old.GetPath())
    new.SetDNP(False)
    for field_name, field_value in {
        **qualified_fields("J4", "FULL LOAD SMT POWER OUT"),
        "Datasheet": "https://www.molex.com/en-us/products/part-detail/436500210",
        "Description": "Tape-and-reel Micro-Fit 3.0 full-load output",
        "Warning": "USE 18-20 AWG HARNESS FOR 3A LOAD TESTS",
    }.items():
        new.SetField(field_name, field_value)
        new.GetField(field_name).SetLayer(pcbnew.F_Fab)
        new.GetField(field_name).SetVisible(False)
    for pad in new.Pads():
        if pad.GetNumber() in pad_nets:
            pad.SetNet(pad_nets[pad.GetNumber()])

    board.Remove(old)
    board.Add(new)


def synchronize_procurement_metadata() -> None:
    """Apply the single-source AVL and DNP contract to the routed board."""

    for footprint in board.GetFootprints():
        reference = footprint.GetReference()
        if reference == "C6":
            footprint.SetValue("10uF 50V X7R")
        if reference == "D2":
            footprint.SetValue("B340A")
        if reference == "D5":
            footprint.SetValue("PMEG4010EH")
        if reference == "R12":
            footprint.SetValue("470k 1%")
        if reference == "R14":
            footprint.SetValue("1.74M 1%")
        if reference.startswith("TP") or reference in {"R16", "R21", "D7"}:
            footprint.SetDNP(True)
        for field_name, field_value in qualified_fields(reference, footprint.GetValue()).items():
            footprint.SetField(field_name, field_value)
            field = footprint.GetField(field_name)
            field.SetLayer(pcbnew.F_Fab)
            field.SetVisible(False)


synchronize_output_connector()


def synchronize_cc_testpoints() -> None:
    """Apply the reviewed courtyard-bearing low-capacitance CC probe pads."""

    library = HERE / "AruviX_PD_Trigger.pretty"
    name = "CC_TestPoint_D0.6mm"
    for reference in ("TP5", "TP6"):
        old = board.FindFootprintByReference(reference)
        new = pcbnew.PCB_IO_KICAD_SEXPR().FootprintLoad(str(library), name, False)
        if new is None:
            raise RuntimeError(f"Unable to load reviewed footprint {library}:{name}")
        pad_net = next(iter(old.Pads())).GetNet()
        new.SetFPIDAsString(f"AruviX_PD_Trigger:{name}")
        new.SetReference(reference)
        new.SetValue(old.GetValue())
        new.SetPosition(old.GetPosition())
        new.SetOrientation(old.GetOrientation())
        new.SetPath(old.GetPath())
        new.SetDNP(True)
        new.SetAttributes(old.GetAttributes())
        next(iter(new.Pads())).SetNet(pad_net)
        new.SetField("Description", "Low-capacitance USB-PD CC probe pad")
        board.Remove(old)
        board.Add(new)


synchronize_cc_testpoints()
synchronize_procurement_metadata()

# Remove the superseded escape from the first connector-orientation review.
old_ground_via = point(192.80, 130.50)
old_ground_track = frozenset({(mm(194.58), mm(130.50)), (mm(192.80), mm(130.50))})
for item in list(board.GetTracks()):
    if item.GetNetname() != "/GND":
        continue
    if isinstance(item, pcbnew.PCB_VIA) and item.GetPosition() == old_ground_via:
        board.Remove(item)
    elif (
        isinstance(item, pcbnew.PCB_TRACK)
        and not isinstance(item, pcbnew.PCB_VIA)
        and frozenset({
            (item.GetStart().x, item.GetStart().y),
            (item.GetEnd().x, item.GetEnd().y),
        }) == old_ground_track
    ):
        board.Remove(item)

# Give both SMT power contacts explicit, short transfers to their reserved
# inner-layer planes. This also avoids depending on a narrow thermal spoke.
add_track("/VOUT", (194.58, 127.50), (192.80, 127.50), 0.60, pcbnew.F_Cu)
add_via("/VOUT", 192.80, 127.50, 0.80, 0.40)
add_track("/GND", (194.58, 130.50), (192.80, 130.50), 0.60, pcbnew.F_Cu)
add_via("/GND", 192.80, 130.50, 0.80, 0.40)

pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(str(board_path), board)
print(f"Finalized plane stitching and saved {board_path}")
