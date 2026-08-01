#!/usr/bin/env python3
"""Shared KiCad design generator for the AruviX sensor-module (AXS) line.

Adapted from boards/usb-c-pd-trigger/generate_design.py so all ~50 sensor
modules share one schematic emitter instead of carrying a bespoke 900-line
script each. A module's generate_design.py builds a SchematicBuilder,
declares parts and net labels, and calls write().

Conventions shared with the rest of boards/:
- Stable uuid5 identifiers so regeneration produces identical files.
- Net connectivity through labels placed exactly on pin connection points.
- All coordinate offsets must be multiples of the 1.27 mm schematic grid so
  label positions and gridded symbol origins stay coincident.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

COMMON = Path(__file__).resolve().parent
BOARDS = COMMON.parent
SCHEMATIC_GRID = 1.27

KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")
SYMBOLS = KICAD / "symbols"

# PMOD logical pin (1-12) to standard 2x06 odd/even header pin. PMOD numbers
# the top row 1-6 and the bottom row 7-12; a generic 2x06 header zigzags, so
# the top row is the odd pins and the bottom row is the even pins.
PMOD_TO_HEADER = {p: 2 * p - 1 for p in range(1, 7)} | {p: 2 * (p - 6) for p in range(7, 13)}

PMOD_PLUG_FOOTPRINT = (
    "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Horizontal"
)


def extract_symbol_block(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    marker = f'\t(symbol "{name}"'
    start = text.index(marker)
    depth = 0
    quoted = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if escaped:
            escaped = False
            continue
        if char == "\\" and quoted:
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
            continue
        if quoted:
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    raise ValueError(f"could not extract {name} from {path}")


def _property_blocks(block: str) -> dict[str, str]:
    """Map property name -> full balanced '(property ...)' s-expr text."""
    result: dict[str, str] = {}
    for match in re.finditer(r'\t\t\(property "([^"]+)"', block):
        start = match.start() + 2  # skip the leading tabs for balance scan
        depth = 0
        quoted = False
        escaped = False
        for index in range(start, len(block)):
            char = block[index]
            if escaped:
                escaped = False
                continue
            if char == "\\" and quoted:
                escaped = True
                continue
            if char == '"':
                quoted = not quoted
                continue
            if quoted:
                continue
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    result[match.group(1)] = block[match.start():index + 1]
                    break
    return result


def embedded_symbol(library: str, name: str, lib_id: str | None = None) -> str:
    path = SYMBOLS / f"{library}.kicad_sym"
    lib_id = lib_id or f"{library}:{name}"
    block = extract_symbol_block(path, name)
    extends = re.search(r'\(extends "([^"]+)"\)', block)
    if extends:
        # Derived symbol: flatten it the way eeschema does when embedding -
        # parent body and pins, child property blocks (value, position,
        # visibility), plus child-only properties appended before the first
        # unit sub-symbol so the copy matches the library's flattened form.
        parent_name = extends.group(1)
        parent = extract_symbol_block(path, parent_name)
        # Rename BEFORE transplanting: transplanted child blocks already
        # carry the child name, and renaming them again corrupts values when
        # the child name starts with the parent's (ULN2003 -> "ULN2003AA").
        parent = parent.replace(f'"{parent_name}', f'"{name}')
        parent_props = _property_blocks(parent)
        child_props = _property_blocks(block)
        # KiCad's LIB_SYMBOL::Flatten() keeps the PARENT's mandatory field
        # when the derived symbol's value is empty (e.g. MAX3485's empty
        # child Footprint vs its parent's SOIC-8); match that rule.
        mandatory = {"Reference", "Value", "Footprint", "Datasheet", "Description"}
        for prop_name, prop_block in child_props.items():
            if prop_name in parent_props:
                child_value = re.match(
                    r'\t\t\(property "[^"]+"\s+"((?:[^"\\]|\\.)*)"', prop_block
                )
                if (prop_name in mandatory and child_value
                        and child_value.group(1) == ""):
                    continue
                parent = parent.replace(parent_props[prop_name], prop_block, 1)
        extras = [pb for pn, pb in child_props.items() if pn not in parent_props]
        if extras:
            insert_at = parent.index(f'\t\t(symbol "{name}_')
            parent = parent[:insert_at] + "\n".join(extras) + "\n" + parent[insert_at:]
        block = parent
    target_name = lib_id.rsplit(":", 1)[-1]
    if target_name != name:
        block = block.replace(f'"{name}', f'"{target_name}')
    block = block.replace(f'(symbol "{target_name}"', f'(symbol "{lib_id}"', 1)
    return "\n".join("\t" + line for line in block.splitlines())


class SchematicBuilder:
    def __init__(
        self,
        project: str,
        root: Path,
        title: str,
        rev: str,
        date: str,
        comments: list[str],
        paper: str = "A4",
    ) -> None:
        self.project = project
        self.root = root
        self.root_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/{project}/root"))
        self.title = title
        self.rev = rev
        self.date = date
        self.comments = comments
        self.paper = paper
        self.lib_symbols: list[str] = []
        self.lines: list[str] = []

    # -- identity helpers -------------------------------------------------
    def stable_uuid(self, name: str) -> str:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/{self.project}/{name}"))

    @staticmethod
    def grid(value: float) -> float:
        return round(round(value / SCHEMATIC_GRID) * SCHEMATIC_GRID, 4)

    # -- library management ------------------------------------------------
    def use_symbol(self, library: str, name: str, lib_id: str | None = None) -> str:
        lib_id = lib_id or f"{library}:{name}"
        block = embedded_symbol(library, name, lib_id)
        if block not in self.lib_symbols:
            self.lib_symbols.append(block)
        return lib_id

    def use_custom_symbol(self, block: str) -> None:
        if block not in self.lib_symbols:
            self.lib_symbols.append(block)

    # -- schematic items ----------------------------------------------------
    def _property_block(self, name: str, value: str, x: float, y: float, hidden: bool = False) -> list[str]:
        x, y = self.grid(x), self.grid(y)
        hide = "\n\t\t\t(hide yes)" if hidden else ""
        return [
            f'\t\t(property "{name}" "{value}"',
            f"\t\t\t(at {x} {y} 0){hide}",
            "\t\t\t(show_name no)",
            "\t\t\t(do_not_autoplace no)",
            "\t\t\t(effects (font (size 1.27 1.27)))",
            "\t\t)",
        ]

    def component(
        self,
        lib_id: str,
        reference: str,
        value: str,
        footprint: str,
        datasheet: str,
        description: str,
        pins: list[str],
        x: float,
        y: float,
        angle: int = 0,
        *,
        dnp: bool = False,
        in_bom: bool = True,
        in_pos: bool = True,
        fields: dict[str, str] | None = None,
    ) -> None:
        x, y = self.grid(x), self.grid(y)
        key = reference.lower().replace("#", "flag-")
        resolved_fields = dict(fields or {})
        datasheet = resolved_fields.pop("Datasheet", datasheet)
        description = resolved_fields.pop("Description", description)
        lines = [
            "\t(symbol",
            f'\t\t(lib_id "{lib_id}")',
            f"\t\t(at {x} {y} {angle})",
            "\t\t(unit 1)",
            "\t\t(body_style 1)",
            "\t\t(exclude_from_sim no)",
            f"\t\t(in_bom {'yes' if in_bom else 'no'})",
            "\t\t(on_board yes)",
            f"\t\t(in_pos_files {'yes' if in_pos else 'no'})",
            f"\t\t(dnp {'yes' if dnp else 'no'})",
            f'\t\t(uuid "{self.stable_uuid(f"component/{key}")}")',
        ]
        lines.extend(self._property_block("Reference", reference, x + 2.54, y - 5.08))
        lines.extend(self._property_block("Value", value, x + 2.54, y - 2.54))
        lines.extend(self._property_block("Footprint", footprint, x, y, True))
        lines.extend(self._property_block("Datasheet", datasheet, x, y, True))
        lines.extend(self._property_block("Description", description, x, y, True))
        for field_name, field_value in resolved_fields.items():
            lines.extend(self._property_block(field_name, field_value, x, y, True))
        for pin in pins:
            lines.extend([
                f'\t\t(pin "{pin}"',
                f'\t\t\t(uuid "{self.stable_uuid(f"component/{key}/pin-{pin}")}")',
                "\t\t)",
            ])
        lines.extend([
            "\t\t(instances",
            f'\t\t\t(project "{self.project}"',
            f'\t\t\t\t(path "/{self.root_uuid}"',
            f'\t\t\t\t\t(reference "{reference}")',
            "\t\t\t\t\t(unit 1)",
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ])
        self.lines.extend(lines)

    def label(self, value: str, x: float, y: float, name: str, angle: int = 0) -> None:
        x, y = self.grid(x), self.grid(y)
        justify = "right bottom" if angle == 180 else "left bottom"
        self.lines.extend([
            f'\t(label "{value}"',
            f"\t\t(at {x} {y} {angle})",
            "\t\t(effects",
            "\t\t\t(font (size 1.27 1.27))",
            f"\t\t\t(justify {justify})",
            "\t\t)",
            f'\t\t(uuid "{self.stable_uuid(f"label/{name}")}")',
            "\t)",
        ])

    def no_connect(self, x: float, y: float, name: str) -> None:
        self.lines.extend([
            "\t(no_connect",
            f"\t\t(at {self.grid(x)} {self.grid(y)})",
            f'\t\t(uuid "{self.stable_uuid(f"nc/{name}")}")',
            "\t)",
        ])

    def text(self, value: str, x: float, y: float, size: float, name: str, bold: bool = False) -> None:
        escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        bold_line = "\n\t\t\t\t(bold yes)" if bold else ""
        self.lines.extend([
            f'\t(text "{escaped}"',
            "\t\t(exclude_from_sim no)",
            f"\t\t(at {self.grid(x)} {self.grid(y)} 0)",
            "\t\t(effects",
            f"\t\t\t(font (size {size} {size}){bold_line})",
            "\t\t\t(justify left bottom)",
            "\t\t)",
            f'\t\t(uuid "{self.stable_uuid(f"text/{name}")}")',
            "\t)",
        ])

    def passive(
        self,
        lib_id: str,
        reference: str,
        value: str,
        footprint: str,
        x: float,
        y: float,
        top_net: str,
        bottom_net: str,
        *,
        datasheet: str = "",
        description: str = "",
        angle: int = 0,
        dnp: bool = False,
        in_bom: bool = True,
        in_pos: bool = True,
        fields: dict[str, str] | None = None,
    ) -> None:
        if angle not in {0, 90, 270}:
            raise ValueError(f"unsupported passive angle {angle}")
        self.component(
            lib_id, reference, value, footprint, datasheet, description,
            ["1", "2"], x, y, angle, dnp=dnp, in_bom=in_bom,
            in_pos=in_pos, fields=fields,
        )
        self.label(top_net, x, y - 3.81, f"{reference}/top")
        self.label(bottom_net, x, y + 3.81, f"{reference}/bottom")

    def power_flag(self, reference: str, net: str, x: float, y: float) -> None:
        self.use_symbol("power", "PWR_FLAG")
        self.component(
            "power:PWR_FLAG", reference, "PWR_FLAG", "", "", "ERC source marker",
            ["1"], x, y, in_bom=False, in_pos=False,
        )
        self.label(net, x, y, f"{reference}/net")

    def pmod_plug(
        self,
        reference: str,
        x: float,
        y: float,
        nets: dict[int, str | None],
        *,
        value: str = "PMOD PLUG 2x6",
        fields: dict[str, str] | None = None,
    ) -> None:
        """12-pin PMOD plug (right-angle 2x06 male header).

        nets maps PMOD logical pins 1-12 to net names; None marks a PMOD pin
        as unconnected. The odd/even header numbering translation happens
        here so module scripts speak PMOD numbers only.
        """
        missing = [p for p in range(1, 13) if p not in nets]
        if missing:
            raise ValueError(f"PMOD pins without a net or NC entry: {missing}")
        self.use_symbol("Connector_Generic", "Conn_02x06_Odd_Even")
        default_fields = {
            "Manufacturer": "generic",
            "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
        }
        default_fields.update(fields or {})
        self.component(
            "Connector_Generic:Conn_02x06_Odd_Even", reference, value,
            PMOD_PLUG_FOOTPRINT, "", "PMOD peripheral plug (Digilent spec 1.2)",
            [str(p) for p in range(1, 13)], x, y, fields=default_fields,
        )
        # Header symbol geometry: odd pins at x-5.08, even pins at x+7.62,
        # pin pairs (1,2)..(11,12) at local y 5.08 down to -7.62.
        for pmod_pin in range(1, 13):
            header_pin = PMOD_TO_HEADER[pmod_pin]
            row = (header_pin - 1) // 2
            local_y = 5.08 - 2.54 * row
            if header_pin % 2 == 1:
                px, angle = x - 5.08, 180
            else:
                px, angle = x + 7.62, 0
            net = nets[pmod_pin]
            if net is None:
                self.no_connect(px, y - local_y, f"{reference}/pmod-{pmod_pin}")
            else:
                self.label(net, px, y - local_y, f"{reference}/pmod-{pmod_pin}", angle)

    # -- output --------------------------------------------------------------
    def write(self) -> Path:
        schematic = self.root / f"{self.project}.kicad_sch"
        comment_lines = [
            f'\t\t(comment {index} "{comment}")'
            for index, comment in enumerate(self.comments, 1)
        ]
        header = [
            "(kicad_sch",
            "\t(version 20260306)",
            '\t(generator "eeschema")',
            '\t(generator_version "10.0")',
            f'\t(uuid "{self.root_uuid}")',
            f'\t(paper "{self.paper}")',
            "\t(title_block",
            f'\t\t(title "{self.title}")',
            f'\t\t(date "{self.date}")',
            f'\t\t(rev "{self.rev}")',
            '\t\t(company "AruviX Platform")',
            *comment_lines,
            "\t)",
            "\t(lib_symbols",
            *self.lib_symbols,
            "\t)",
        ]
        schematic.write_text(
            "\n".join([*header, *self.lines, "\t(embedded_fonts no)", ")", ""]),
            encoding="utf-8",
        )
        return schematic


def generate_project_file(project: str, root: Path, text_variables: dict[str, str]) -> None:
    template = BOARDS / "usb-c-5v-breakout" / "usb-c-5v-breakout.kicad_pro"
    project_data = json.loads(template.read_text(encoding="utf-8"))
    project_data.setdefault("meta", {})["filename"] = f"{project}.kicad_pro"
    pcb_severities = (
        project_data.setdefault("board", {})
        .setdefault("design_settings", {})
        .setdefault("rule_severities", {})
    )
    pcb_severities["missing_courtyard"] = "warning"
    pcb_severities["track_not_centered_on_via"] = "warning"
    project_data.setdefault("text_variables", {}).clear()
    project_data["text_variables"].update(text_variables)
    (root / f"{project}.kicad_pro").write_text(
        json.dumps(project_data, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
