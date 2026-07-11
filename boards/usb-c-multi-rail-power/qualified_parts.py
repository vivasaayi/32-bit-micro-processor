"""Qualified rev-0.1 assembly metadata shared by schematic and PCB generators.

Keeping manufacturer part numbers here prevents a common hardware-release
failure mode: the schematic BOM and PCB position data silently describing
different build variants.  Optional through-hole prototype connectors remain
explicit DNP items and are intentionally not forced into the core SMT AVL.
"""

from __future__ import annotations


YAGEO_RC_DATASHEET = (
    "https://www.yageo.com/en/Product/Index/"
    "rchip/thick_film_general_purpose/rc"
)


RESISTOR_MPNS: dict[str, str] = {
    "162k 1%": "RC0603FR-07162KL",
    "38.3k 1%": "RC0603FR-0738K3L",
    "140k 1%": "RC0603FR-07140KL",
    "60.4k 1%": "RC0603FR-0760K4L",
    "191k 1%": "RC0603FR-07191KL",
    "9.53k 1%": "RC0603FR-079K53L",
    "10k 1%": "RC0603FR-0710KL",
    "10k": "RC0603FR-0710KL",
    "3.3k": "RC0603FR-073K3L",
    "1M": "RC0603FR-071ML",
    "33.2k 1%": "RC0603FR-0733K2L",
    "100k": "RC0603FR-07100KL",
    "47k": "RC0603FR-0747KL",
    "1.00k 1%": "RC0603FR-071KL",
    "10.0k 1%": "RC0603FR-0710KL",
    "22.1k 1%": "RC0603FR-0722K1L",
    "8.06k 1%": "RC0603FR-078K06L",
    "16.5k 1%": "RC0603FR-0716K5L",
    "23.2k 1%": "RC0603FR-0723K2L",
    "13.0k 1%": "RC0603FR-0713KL",
    "40.2k 1%": "RC0603FR-0740K2L",
    "0R BOOT": "RC0603JR-070RL",
}


CAPACITOR_PARTS: dict[str, tuple[str, str]] = {
    "C1": ("Murata", "GRM31CR71H475KA12L"),
    "C2": ("Murata", "GRM1885C1H331JA01D"),
    "C3": ("Murata", "GRM1885C1H331JA01D"),
    "C5": ("Murata", "GRM31CR71E106KA12L"),
    "C6": ("Murata", "GRM31CR71E106KA12L"),
    "C7": ("Panasonic", "25SVPF47M"),
    "C9": ("Murata", "GRM1885C1H472JA01D"),
    "C10": ("Murata", "GRM31CR71H475KA12L"),
    "C11": ("Murata", "GRM31CR71H475KA12L"),
    "C12": ("Murata", "GRM188R71C105KA12D"),
    "C13": ("Murata", "GRM32ER60J107ME20L"),
    "C14": ("Murata", "GRM32ER60J107ME20L"),
    "C15": ("Murata", "GRM32ER60J107ME20L"),
    "C16": ("Murata", "GRM32ER60J107ME20L"),
    "C17": ("Murata", "GRM31CR71H475KA12L"),
    "C18": ("Murata", "GRM31CR71H475KA12L"),
    "C19": ("Murata", "GRM188R71C105KA12D"),
    "C20": ("Murata", "GRM32ER60J107ME20L"),
    "C21": ("Murata", "GRM32ER60J107ME20L"),
    "C22": ("Murata", "GRM31CR71H475KA12L"),
    "C23": ("Murata", "GRM31CR71H475KA12L"),
    "C24": ("Murata", "GRM188R71C105KA12D"),
    "C25": ("Murata", "GRM32ER71A476ME15L"),
    "C26": ("Murata", "GRM32ER71A476ME15L"),
    "C27": ("Murata", "GRM31CR71H475KA12L"),
    "C28": ("Murata", "GRM31CR71H475KA12L"),
    "C29": ("Murata", "GRM188R71C105KA12D"),
    "C30": ("Murata", "GRM32ER71A476ME15L"),
    "C31": ("Murata", "GRM32ER71A476ME15L"),
    "C32": ("Murata", "GRM188R71H103KA01D"),
    "C33": ("Murata", "GRM188R71H103KA01D"),
    "C34": ("Murata", "GRM188R71H103KA01D"),
    "C35": ("Murata", "GRM188R71H103KA01D"),
}


def qualified_fields(reference: str, value: str) -> dict[str, str]:
    """Return BOM/placement fields for a populated core-SMT component."""

    if reference.startswith("R") and value in RESISTOR_MPNS:
        return {
            "Manufacturer": "Yageo",
            "MPN": RESISTOR_MPNS[value],
            "Datasheet": YAGEO_RC_DATASHEET,
        }
    if reference in CAPACITOR_PARTS:
        manufacturer, mpn = CAPACITOR_PARTS[reference]
        return {"Manufacturer": manufacturer, "MPN": mpn}
    if reference == "D2":
        return {
            "Manufacturer": "Vishay",
            "MPN": "SS34-E3/57T",
            "Datasheet": "https://www.vishay.com/docs/88751/ss32.pdf",
        }
    return {}
