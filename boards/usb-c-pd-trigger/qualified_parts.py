#!/usr/bin/env python3
"""Single-source procurement metadata for the USB-C PD trigger.

Critical semiconductors and connectors are frozen to exact orderable parts.
Passives are a proposed AVL for prototype assembly; availability and approved
alternates still need to be reconfirmed immediately before an order is placed.
"""

from __future__ import annotations


YAGEO_RC_DATASHEET = (
    "https://www.yageo.com/en/Product/Index/"
    "rchip/thick_film_general_purpose/rc"
)


RESISTOR_MPNS: dict[str, str] = {
    "0R 1%": "RC0603JR-070RL",
    "0R SHIELD LINK": "RC0603JR-070RL",
    "976R 1%": "RC0603FR-07976RL",
    "2.2k": "RC0603FR-072K2L",
    "3.00k 1%": "RC0603FR-073KL",
    "4.7k": "RC0603FR-074K7L",
    "6.04k 1%": "RC0603FR-076K04L",
    "10k": "RC0603FR-0710KL",
    "11.0k 1%": "RC0603FR-0711KL",
    "19.1k 1%": "RC0603FR-0719K1L",
    "21.0k 1%": "RC0603FR-0721KL",
    "33.0k 1%": "RC0603FR-0733KL",
    "47k": "RC0603FR-0747KL",
    "100k": "RC0603FR-07100KL",
    "100k 1%": "RC0603FR-07100KL",
    "187k 1%": "RC0603FR-07187KL",
    "215k 1%": "RC0603FR-07215KL",
    "470k 1%": "RC0603FR-07470KL",
    "900k 1%": "RC0603FR-07900KL",
    "1M": "RC0603FR-071ML",
    "1.74M 1%": "RC0603FR-071M74L",
}


CAPACITOR_PARTS: dict[str, tuple[str, str]] = {
    "C1": ("Murata", "GRM31CR71H225KA88L"),
    "C2": ("Murata", "GRM188R71A105KA61D"),
    "C3": ("Murata", "GRM1885C1H331JA01D"),
    "C4": ("Murata", "GRM1885C1H222JA01D"),
    "C5": ("Murata", "GRM21BR71H105KA12L"),
    "C6": ("Murata", "GRM32ER71H106KA12L"),
    "C8": ("Murata", "GRM1885C1H472JA01D"),
}


PARTS: dict[str, dict[str, str]] = {
    "J1": {
        "Manufacturer": "GCT",
        "MPN": "USB4105-GF-A-120",
        "Qualification": "VERIFIED_MECHANICAL",
        "AssemblyVariant": "CORE_SMT",
    },
    "J2": {
        "Manufacturer": "JST",
        "MPN": "SM12B-SRSS-TB(LF)(SN)",
        "Datasheet": "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf",
        "Qualification": "MANUFACTURER_PART_AND_PACKAGING_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "J4": {
        "Manufacturer": "Molex",
        "MPN": "43650-0210",
        "Qualification": "MANUFACTURER_RATING_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "U1": {
        "Manufacturer": "Hynetek",
        "MPN": "HUSB238A-BB001",
        "Qualification": "DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "U2": {
        "Manufacturer": "Texas Instruments",
        "MPN": "TPS259470ARPWR",
        "Qualification": "DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "Q1": {
        "Manufacturer": "Diodes Incorporated",
        "MPN": "DMP4015SSS-13",
        "Qualification": "DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D1": {
        "Manufacturer": "Texas Instruments",
        "MPN": "TVS2200DRVR",
        "Qualification": "DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D2": {
        "Manufacturer": "Diodes Incorporated",
        "MPN": "B340A-13-F",
        "Datasheet": "https://www.diodes.com/datasheet/download/B340A.pdf",
        "Qualification": "MANUFACTURER_DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D3": {
        "Manufacturer": "Nexperia",
        "MPN": "BZT52H-C10,115",
        "Datasheet": "https://assets.nexperia.com/documents/data-sheet/BZT52H_SER.pdf",
        "Qualification": "MANUFACTURER_PRODUCT_AND_PACKAGE_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D5": {
        "Manufacturer": "Nexperia",
        "MPN": "PMEG4010EH,115",
        "Datasheet": "https://assets.nexperia.com/documents/data-sheet/PMEG4010EH.pdf",
        "Qualification": "MANUFACTURER_PRODUCTION_AND_PACKAGE_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D4": {
        "Manufacturer": "Kingbright",
        "MPN": "APT1608SURCK",
        "Qualification": "MANUFACTURER_DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D6": {
        "Manufacturer": "Kingbright",
        "MPN": "APT1608SGC",
        "Qualification": "MANUFACTURER_DATASHEET_VERIFIED",
        "AssemblyVariant": "CORE_SMT",
    },
    "D7": {
        "Manufacturer": "Kingbright",
        "MPN": "APT1608SURCK",
        "Qualification": "MANUFACTURER_DATASHEET_VERIFIED",
        "AssemblyVariant": "DNP_CORE_SMT",
        "Warning": "DO NOT POPULATE: LEGACY HV FAULT-LED PATH",
    },
    "SW1_HARNESS": {
        "Manufacturer": "Grayhill",
        "MPN": "56A36-01-2-05N",
        "Qualification": "EXPLICIT_NON_SHORTING_VERIFIED",
        "AssemblyVariant": "EXTERNAL_MECHANICAL",
    },
}


def qualified_fields(reference: str, value: str = "") -> dict[str, str]:
    """Return a copy so generators cannot mutate the shared table."""

    fields = dict(PARTS.get(reference, {}))
    if reference.startswith("R") and value in RESISTOR_MPNS:
        fields.update({
            "Manufacturer": "Yageo",
            "MPN": RESISTOR_MPNS[value],
            "Datasheet": YAGEO_RC_DATASHEET,
            "Qualification": "PROPOSED_AVL",
            "AssemblyVariant": (
                "DNP_CORE_SMT" if reference in {"R16", "R21", "R23"} else "CORE_SMT"
            ),
        })
    if reference in CAPACITOR_PARTS:
        manufacturer, mpn = CAPACITOR_PARTS[reference]
        fields.update({
            "Manufacturer": manufacturer,
            "MPN": mpn,
            "Qualification": "MANUFACTURER_VALUE_VERIFIED",
            "AssemblyVariant": "CORE_SMT",
        })
    if reference in {"J3", "J5", "J6"} or reference.startswith("TP"):
        fields.setdefault("AssemblyVariant", "DNP_CORE_SMT")
    if reference == "R16":
        fields["Warning"] = "DO NOT POPULATE: FLT PULL-UP MUST BE <=5V"
    if reference == "R21":
        fields["Warning"] = "DO NOT POPULATE: LEGACY HV FAULT-LED PATH"
    if value and "BREADBOARD" in value:
        fields["Warning"] = "LIGHT LOAD ONLY <=0.5A"
    return fields
