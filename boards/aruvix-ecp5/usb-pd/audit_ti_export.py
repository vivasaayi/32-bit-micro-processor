#!/usr/bin/env python3
"""Audit a TPS25751A TI GUI export against the Rev-A USB-C PD profile."""

from __future__ import annotations

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path


EEPROM_SIZE = 64 * 1024
FULL_FLASH_LOW_REGION_OFFSET = b"\x00\x08"
NS = {"vif": "http://usb.org/VendorInfoFile.xsd"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export_dir", type=Path, help="TI GUI export directory")
    return parser.parse_args()


def only_match(export_dir: Path, suffix: str) -> Path:
    matches = sorted(export_dir.glob(f"*{suffix}"))
    if len(matches) != 1:
        raise SystemExit(
            f"error: expected exactly one *{suffix} in {export_dir}, found {len(matches)}"
        )
    return matches[0]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def vif_text(root: ET.Element, tag: str) -> str:
    element = root.find(f".//vif:{tag}", NS)
    if element is None:
        raise SystemExit(f"error: missing VIF field {tag}")
    return element.text or ""


def vif_value(root: ET.Element, tag: str) -> str:
    element = root.find(f".//vif:{tag}", NS)
    if element is None:
        raise SystemExit(f"error: missing VIF field {tag}")
    return element.attrib.get("value", "")


def require(label: str, actual: str, expected: str) -> None:
    if actual != expected:
        raise SystemExit(f"error: {label}: expected {expected!r}, observed {actual!r}")
    print(f"ok: {label}: {actual}")


def warn(label: str, actual: str, expected: str) -> None:
    if actual != expected:
        print(f"warn: {label}: expected {expected!r}, observed {actual!r}")
    else:
        print(f"ok: {label}: {actual}")


def main() -> int:
    args = parse_args()
    export_dir = args.export_dir
    if not export_dir.is_dir():
        raise SystemExit(f"error: not a directory: {export_dir}")

    raw_json_path = only_match(export_dir, "_raw.json")
    vif_path = only_match(export_dir, "_vif.xml")
    full_flash_path = only_match(export_dir, "_fullFlash.bin")

    raw = json.loads(raw_json_path.read_text())
    questionnaire = raw.get("questionnaire", {})
    require("raw.device", questionnaire.get("device", ""), "TPS25751A")
    require("raw.toolBuildVersion", questionnaire.get("toolBuildVersion", ""), "2.0.0")
    warn("raw.vendorId", questionnaire.get("vendorId", ""), "0000")
    require("raw.productId", questionnaire.get("productId", ""), "0000")

    image = full_flash_path.read_bytes()
    if not image:
        raise SystemExit("error: full-flash image is empty")
    if len(image) > EEPROM_SIZE:
        raise SystemExit(
            f"error: full-flash image is {len(image)} bytes; U10 capacity is {EEPROM_SIZE}"
        )
    if not image.startswith(FULL_FLASH_LOW_REGION_OFFSET):
        raise SystemExit("error: full-flash image does not start with 00 08")
    print(f"ok: fullFlash.bytes: {len(image)}")
    print(f"ok: fullFlash.sha256: {sha256(image)}")

    root = ET.parse(vif_path).getroot()
    require("VIF PD_Port_Type", vif_text(root, "PD_Port_Type"), "Consumer Only")
    require("VIF Type_C_State_Machine", vif_text(root, "Type_C_State_Machine"), "SNK")
    require("VIF BC_1_2_Support", vif_text(root, "BC_1_2_Support"), "None")
    require("VIF Type_C_Can_Act_As_Host", vif_value(root, "Type_C_Can_Act_As_Host"), "false")
    require("VIF Type_C_Can_Act_As_Device", vif_value(root, "Type_C_Can_Act_As_Device"), "true")
    require("VIF Device_Speed", vif_text(root, "Device_Speed"), "USB 2")
    require("VIF PD_Power_As_Source", vif_text(root, "PD_Power_As_Source"), "0 mW")
    require("VIF Num_Src_PDOs", vif_value(root, "Num_Src_PDOs"), "0")
    require("VIF PD_Power_As_Sink", vif_value(root, "PD_Power_As_Sink"), "15000")
    require("VIF EPR_Supported_As_Snk", vif_value(root, "EPR_Supported_As_Snk"), "false")
    require("VIF Num_Snk_PDOs", vif_value(root, "Num_Snk_PDOs"), "1")
    require("VIF Snk_PDO_Op_Current", vif_text(root, "Snk_PDO_Op_Current"), "3000 mA")
    require("VIF Snk_PDO_Voltage", vif_text(root, "Snk_PDO_Voltage"), "5000 mV")
    require("VIF Data_Capable_As_USB_Host_SOP", vif_value(root, "Data_Capable_As_USB_Host_SOP"), "false")
    require("VIF Data_Capable_As_USB_Device_SOP", vif_value(root, "Data_Capable_As_USB_Device_SOP"), "true")
    warn("VIF USB_VID_SOP", vif_text(root, "USB_VID_SOP"), "0x0")
    require("VIF PID_SOP", vif_text(root, "PID_SOP"), "0x0")
    warn("VIF Accepts_PR_Swap_As_Src", vif_value(root, "Accepts_PR_Swap_As_Src"), "false")
    require("VIF Accepts_PR_Swap_As_Snk", vif_value(root, "Accepts_PR_Swap_As_Snk"), "false")
    warn("VIF Requests_PR_Swap_As_Src", vif_value(root, "Requests_PR_Swap_As_Src"), "false")
    require("VIF Requests_PR_Swap_As_Snk", vif_value(root, "Requests_PR_Swap_As_Snk"), "false")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
