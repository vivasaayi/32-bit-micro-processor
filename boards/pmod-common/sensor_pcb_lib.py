#!/usr/bin/env python3
"""Shared pcbnew helpers for AruviX sensor-module (AXS) PCB generation.

Run module generate_pcb.py scripts with KiCad's bundled Python so the pcbnew
module matches the installed KiCad (10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py

Shared geometry for the module family:
- 2-layer board, 20 x 25 mm default outline (origin at top-left).
- PMOD plug (right-angle 2x06 header) centred on the bottom edge, pins
  hanging over the edge toward the host socket.
- GND zones on both copper layers; other nets routed explicitly.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pcbnew

KICAD_FOOTPRINTS = Path(
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
)


def mm(value: float) -> int:
    return pcbnew.FromMM(value)


def point(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


class ModulePcb:
    """A 2-layer AXS module board with the shared design rules applied."""

    def __init__(
        self,
        project: str,
        out: Path,
        title: str,
        rev: str,
        *,
        origin: tuple[float, float] = (100.0, 100.0),
        size: tuple[float, float] = (20.0, 25.0),
    ) -> None:
        self.project = project
        self.out = out
        self.origin = origin
        self.size = size
        # Same identity scheme as sensor_module_lib.SchematicBuilder so the
        # footprints link to the generated schematic symbols for parity DRC.
        self.root_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/{project}/root"))

        board = pcbnew.BOARD()
        board.SetCopperLayerCount(2)
        board.SetFileName(str(out))
        board.GetTitleBlock().SetTitle(title)
        board.GetTitleBlock().SetCompany("AruviX Platform")
        board.GetTitleBlock().SetRevision(rev)
        settings = board.GetDesignSettings()
        settings.m_TrackMinWidth = mm(0.15)
        settings.m_ViasMinSize = mm(0.45)
        settings.m_ViasMinDrill = mm(0.20)
        settings.m_MinThroughDrill = mm(0.20)
        settings.m_ViasMinAnnularWidth = mm(0.10)
        settings.m_HoleClearance = mm(0.15)
        settings.m_HoleToHoleMin = mm(0.15)
        settings.m_MinClearance = mm(0.15)
        settings.m_MinResolvedSpokes = 1
        settings.m_SolderMaskMinWidth = mm(0.10)
        board.GetAllNetClasses()["Default"].SetClearance(mm(0.15))
        board.GetAllNetClasses()["Default"].SetTrackWidth(mm(0.25))
        self.board = board
        self.footprints: dict[str, pcbnew.FOOTPRINT] = {}
        self.nets: dict[str, pcbnew.NETINFO_ITEM] = {}

    # -- identity ------------------------------------------------------------
    def symbol_uuid(self, reference: str) -> str:
        key = reference.lower().replace("#", "flag-")
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/{self.project}/component/{key}"))

    # -- nets ------------------------------------------------------------------
    def add_nets(self, names: dict[str, str]) -> None:
        """names maps short route keys to exported schematic net names."""
        for key, name in names.items():
            net = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(net)
            self.nets[key] = net

    # -- footprints ---------------------------------------------------------
    def add(
        self,
        lib: str,
        name: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        angle: float = 0,
        *,
        lib_path: Path | None = None,
        hide_reference: bool = True,
        silk_to_fab: bool = False,
    ) -> pcbnew.FOOTPRINT:
        path = lib_path or (KICAD_FOOTPRINTS / f"{lib}.pretty")
        footprint = pcbnew.FootprintLoad(str(path), name)
        if footprint is None:
            raise RuntimeError(f"Unable to load {lib}:{name}")
        # FootprintLoad() drops the library nickname; restore it so the
        # schematic-parity check can match lib ids.
        footprint.SetFPIDAsString(f"{lib}:{name}")
        footprint.SetReference(ref)
        footprint.SetValue(value)
        footprint.SetPosition(point(x, y))
        footprint.SetOrientationDegrees(angle)
        if hide_reference:
            footprint.Reference().SetVisible(False)
        if silk_to_fab:
            # For connectors whose silk outline hangs over the board edge.
            for item in footprint.GraphicalItems():
                if item.GetLayer() == pcbnew.F_SilkS:
                    item.SetLayer(pcbnew.F_Fab)
        footprint.SetPath(pcbnew.KIID_PATH(f"/{self.root_uuid}/{self.symbol_uuid(ref)}"))
        self.board.Add(footprint)
        self.footprints[ref] = footprint
        return footprint

    def connect(self, connections: dict[str, dict[str, str]]) -> None:
        """connections maps ref -> {pad number -> net key}."""
        for ref, pads in connections.items():
            for pad in self.footprints[ref].Pads():
                number = pad.GetNumber()
                if number in pads:
                    pad.SetNet(self.nets[pads[number]])

    def set_field(self, ref: str, field: str, value: str) -> None:
        """Set (creating if needed) a footprint field, hidden on F.Fab.

        Used to mirror schematic procurement fields (Manufacturer, MPN,
        Description, ...) so the schematic-parity DRC check passes.
        """
        footprint = self.footprints[ref]
        footprint.SetField(field, value)
        for item in footprint.GetFields():
            if item.GetName() == field and field not in ("Reference", "Value"):
                item.SetVisible(False)
                item.SetLayer(pcbnew.F_Fab)

    def set_fields(self, fields: dict[str, dict[str, str]]) -> None:
        for ref, values in fields.items():
            for field, value in values.items():
                self.set_field(ref, field, value)

    # -- geometry -----------------------------------------------------------
    def outline(self) -> None:
        x0, y0 = self.origin
        x1, y1 = x0 + self.size[0], y0 + self.size[1]
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        for a, b in zip(corners, corners[1:]):
            shape = pcbnew.PCB_SHAPE(self.board)
            shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
            shape.SetLayer(pcbnew.Edge_Cuts)
            shape.SetStart(point(*a))
            shape.SetEnd(point(*b))
            shape.SetWidth(mm(0.05))
            self.board.Add(shape)

    def gnd_zones(self, net_key: str = "GND", margin: float = 0.3) -> None:
        x0, y0 = self.origin
        x1, y1 = x0 + self.size[0], y0 + self.size[1]
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            zone = pcbnew.ZONE(self.board)
            zone.SetLayer(layer)
            zone.SetNet(self.nets[net_key])
            zone.SetLocalClearance(mm(0.25))
            outline = zone.Outline()
            outline.NewOutline()
            for x, y in [
                (x0 + margin, y0 + margin),
                (x1 - margin, y0 + margin),
                (x1 - margin, y1 - margin),
                (x0 + margin, y1 - margin),
            ]:
                outline.Append(point(x, y))
            self.board.Add(zone)

    # -- routing ------------------------------------------------------------
    def pad_xy(self, ref: str, number: str) -> tuple[float, float]:
        for pad in self.footprints[ref].Pads():
            if pad.GetNumber() == number:
                pos = pad.GetPosition()
                return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        raise KeyError(f"{ref}.{number}")

    def track(self, net_key: str, coords, width: float = 0.25, layer=None) -> None:
        layer = pcbnew.F_Cu if layer is None else layer
        for start, end in zip(coords, coords[1:]):
            segment = pcbnew.PCB_TRACK(self.board)
            segment.SetLayer(layer)
            segment.SetNet(self.nets[net_key])
            segment.SetWidth(mm(width))
            segment.SetStart(point(*start))
            segment.SetEnd(point(*end))
            self.board.Add(segment)

    def connect_pad(self, net_key: str, ref: str, number: str, coords, width: float = 0.25, layer=None) -> None:
        self.track(net_key, [self.pad_xy(ref, number), *coords], width, layer)

    def via(self, net_key: str, x: float, y: float, size: float = 0.6, drill: float = 0.3) -> tuple[float, float]:
        item = pcbnew.PCB_VIA(self.board)
        item.SetPosition(point(x, y))
        item.SetWidth(mm(size))
        item.SetDrill(mm(drill))
        item.SetNet(self.nets[net_key])
        self.board.Add(item)
        return (x, y)

    # -- annotation --------------------------------------------------------------
    def silk(self, text_value: str, x: float, y: float, size: float = 0.8, angle: float = 0, layer=None) -> None:
        text = pcbnew.PCB_TEXT(self.board)
        text.SetText(text_value)
        text.SetLayer(pcbnew.F_SilkS if layer is None else layer)
        text.SetPosition(point(x, y))
        text.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        text.SetTextThickness(mm(0.13))
        text.SetTextAngleDegrees(angle)
        if layer == pcbnew.B_SilkS:
            text.SetMirrored(True)
        self.board.Add(text)

    def dump_pads(self) -> None:
        for ref in sorted(self.footprints):
            fp = self.footprints[ref]
            for pad in fp.Pads():
                pos = pad.GetPosition()
                net = pad.GetNet().GetNetname() if pad.GetNet() else ""
                print(f"{ref}.{pad.GetNumber():>2s}  ({pcbnew.ToMM(pos.x):7.3f}, {pcbnew.ToMM(pos.y):7.3f})  {net}")
            bbox = fp.GetBoundingBox()
            print(f"{ref} bbox x {pcbnew.ToMM(bbox.GetLeft()):.2f}..{pcbnew.ToMM(bbox.GetRight()):.2f} "
                  f"y {pcbnew.ToMM(bbox.GetTop()):.2f}..{pcbnew.ToMM(bbox.GetBottom()):.2f}")

    def save(self) -> None:
        # Zone filling is left to kicad-cli (--refill-zones during DRC and
        # export): the macOS SWIG binding crashes headless in ZONE_FILLER.
        pcbnew.SaveBoard(str(self.out), self.board)
        print(f"Generated {self.out}")
