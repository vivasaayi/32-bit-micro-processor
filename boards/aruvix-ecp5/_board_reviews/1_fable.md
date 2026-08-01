# AruviX ECP5 rev-A review fixes — library hygiene, ERC noise, ball-map alignment

## Context

A design review of `boards/aruvix-ecp5` (ECP5-5G, USB-C PD sink via TPS25751AD, SFP+ on DCU0) found the electrical design sound — all suspected "critical" issues (VIN_3V3→GND, 0 Ω ADCIN straps, 1.2 V core) were confirmed **correct** against the TPS25751 and ECP5-5G datasheets. What remains is library hygiene, ERC noise, and doc drift. This plan fixes those.

**Key facts verified during planning (they shape the approach):**

- All schematics/symbol libs are 100% generated: running `tools/generate_schematic_skeleton.py` reproduces every checked-in `.kicad_sch`/`.kicad_sym` **byte-for-byte** (proven in scratchpad). So every fix goes into the generator, then regenerate — no hand-editing of generated files.
- The generator reads stock KiCad symbols from a hardcoded macOS path (`/Applications/KiCad/...`), absent here. Proven workaround: reconstruct a stock-library shim from the symbol blocks already embedded in the checked-in schematics (all 25 stock symbols recovered; 3 more via reverse-rename of project-lib copies). The generator runs against the shim and reproduces the repo exactly.
- Stale identities confirmed: base symbol `TVS2200DRV` carries Value `TVS0500DRV` + tvs0500 datasheet + "5Vrwm" description; `PD_EEPROM_24LC512` carries Value `24LC16` + 16Kb identity. Placed instances override correctly (BOM is right); only base symbols lie. Root cause: `generate_usb_power_symbol_library()` (generate_schematic_skeleton.py:365–370) renames only the symbol/unit names, unlike `generate_power_symbol_library()` (lines 259–283) which also re-subs Value/Datasheet/Description.
- Flash U5 uses base symbol `Memory_Flash:W25Q32JVSS` (32 Mbit) valued `W25Q128JVSIQ`. Stock KiCad 10 `Memory_Flash` **does** have `W25Q128JVS` — but it's a derived symbol (`extends "W25Q32JVSS"`), so geometry is identical and naive text extraction can't embed it. Fix: flatten (keep the W25Q32JVSS body, rebrand name + identity properties to W25Q128JVS's, verified from the official GitLab lib: Datasheet `https://www.winbond.com/resource-files/w25q128jv_dtr%20revc%2003272018%20plus.pdf`, Description `128Mbit / 16MiB Serial Flash Memory, Standard/Dual/Quad SPI, 2.7-3.6V, SOIC-8`).
- ERC noise: exactly **197 unassigned I/O balls** (banks 0,1,2,3,6,7 → fpga_banks units 1–7) have no net and no no-connect flag. `fpga_power_connections()` (line 675) only NC-flags `NC`/`RESERVED` functions.
- Ball-map drift: `pinout/u1-ball-map.csv` "Board Net" uses invented names for all supply balls (`VCC_1V2`, `VCCAUX_2V5_FILTERED`, `VCCIO_3V3`, `VCCA0_1V2_FILTERED`, `DNI_UNUSED_DCU0_CH1`, …) while the schematic nets are `+1V2`, `+2V5`, `+3V3`, `DCU0_VCCA_1V2_FILT`, `DCU0_CH1_TX_OPTION`, … (note: the draft said the aux net was `VCCAUX` — it's actually `+2V5`; `VCCAUX` occurrences are pin names). Source: `disposition()` in tools/generate_device.py:340–383. `audit_prelayout.py` only cross-checks signal balls from assignments.csv, so renaming supply rows is safe.

## Changes (in order)

### 1. `tools/generate_schematic_skeleton.py` — all schematic-side fixes

a) **Portability**: make the stock-lib path overridable: `KICAD_SYMBOLS = Path(os.environ.get("KICAD_SYMBOL_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"))` (add `import os`).

b) **Identity-fix helper**: add `rebrand_symbol_block(path, source, target, value, datasheet, description)` = extract + rename symbol/unit names + `re.sub` the first Value/Datasheet/Description properties (same pattern as existing `generate_power_symbol_library`, lines 262–273; optionally refactor that function onto the helper).

c) **EEPROM/TVS** in `generate_usb_power_symbol_library()` (lines 365–370) — replace the bare renames with the helper:
   - `24LC16` → `PD_EEPROM_24LC512`: Value `24LC512`, Datasheet = the DS20001754 Microchip URL (hoist the existing inline string at line 1757 into a module constant and reuse), Description `I2C Serial EEPROM, 512Kb, DIP-8/SOIC-8/TSSOP-8`.
   - `TVS0500DRV` → `TVS2200DRV`: Value `TVS2200DRV`, Datasheet `https://www.ti.com/lit/ds/symlink/tvs2200.pdf`, Description `Flat-Clamp Surge Protection Device. 22Vrwm, WSON-6`.

d) **Flash rebrand**: embed a flattened `Memory_Flash:W25Q128JVS` — rebrand the `W25Q32JVSS` body (name/units → `W25Q128JVS`, identity properties per the stock derived symbol quoted in Context) and use it at the two sites: the `embedded_symbol(...)` call at line 2120 and the `component_instance` lib id at line 1081 (placed Value stays `W25Q128JVSIQ`; footprint/pin offsets unchanged — geometry identical since stock W25Q128JVS extends W25Q32JVSS).

e) **No-connect flags for unused I/O**: in `fpga_power_connections()` extend the fall-through (line 704):
   ```python
   elif function in {"NC", "RESERVED"} or (
       row["Bank"] not in {"50", "51"} and row["Ball"] not in FPGA_SIGNAL_NETS
   ):
       lines.extend(no_connect(pin_x, pin_y, name))
   ```
   Adds exactly 197 `no_connect` markers on fpga_banks units 1–7. Banks 50/51 are deliberately excluded so the 8 expected `pin_not_driven` on unused-SERDES pins stay visible pending the Lattice ruling.

### 2. `tools/generate_device.py` — ball-map net alignment

In `disposition()` (lines 343–362), rename supply-ball "Board Net" values to the real schematic nets (Treatment column unchanged): `VCC→+1V2`, `VCCAUX→+2V5`, `VCCIO*→+3V3`, `VCCA0→DCU0_VCCA_1V2_FILT`, `VCCAUXA0→DCU0_VCCAUXA_2V5_FILT`, `VCCHTX0_D0CH0→DCU0_CH0_TX_1V2_FILT`, `VCCHRX0_D0CH0→DCU0_CH0_RX_1V2_FILT`, `VCCHTX1_D0CH1→DCU0_CH1_TX_OPTION`, `VCCHRX1_D0CH1→DCU0_CH1_RX_OPTION`, `VCCA1→DCU1_VCCA_OPTION`, `VCCAUXA1→DCU1_VCCAUXA_OPTION`, and the four D1 channel balls → `DCU1_CH{0,1}_{TX,RX}_OPTION` (expand the collapsed lines 355–356/361–362 into per-ball mappings, matching `serdes_nets` in generate_schematic_skeleton.py:680–693). Leave the unused-SERDES *data*-ball placeholders (`NC_UNUSED_*`, `DNI_UNUSED_*`) — those balls have no schematic net.

### 3. New `tools/build_symbol_shim.py` — commit the regeneration shim

Reconstructs the stock-KiCad-library subset from blocks embedded in the checked-in schematics (working prototype exists at scratchpad `build_shim.py`): extract each `<Lib>:<Name>` block from `lib_symbols`, un-indent, restore bare names; reverse-rename the four project-rebranded symbols (`PD_EEPROM_24LC512→Memory_EEPROM/24LC16`, `TVS2200DRV→Power_Protection/TVS0500DRV`, `AruviX_Power TPS62A03A→Regulator_Switching/TPS62A01DRL`, and post-fix `Memory_Flash:W25Q128JVS→Memory_Flash/W25Q32JVSS`). Identity values in reversed symbols don't matter — the generator re-subs them. Add a short "regenerating off-Mac" note to `boards/aruvix-ecp5/README.md`.

### 4. Regenerate

```
python3 tools/build_symbol_shim.py . /tmp/.../shim     # from pre-change HEAD state
KICAD_SYMBOL_DIR=<shim> python3 tools/generate_schematic_skeleton.py
python3 tools/generate_device.py --check               # rewrites pinout/u1-ball-map.csv (+lpf/footprint/symbol, unchanged)
```
Rewrites `AruviX_USB_Power.kicad_sym`, `usb_power.kicad_sch`, `config_debug.kicad_sch`, `fpga_banks.kicad_sch`, `pinout/u1-ball-map.csv` (other sheets should be byte-identical).

### 5. Doc notes (review evidence, no electrical change)

- `usb-power-plan.md`: under Layout rules — DRAIN pins (15/30/pad, net `PD_INTERNAL_DRAIN`) need copper-pour thermal treatment per the TI layout table; under Capture and verification gates — C140/C141 are 25 V-rated vs TVS2200 clamp ≈24 V (fine at 5 V nominal; revisit as 35 V at next BOM pass).
- `bom-review.md`: add the 25 V→35 V bulk-cap consideration to the risk-parts table; add a bring-up caution that FT2232H ch A and recovery header J2 share the JTAG bus through 33 Ω — hold the FTDI unpowered/in reset when driving J2 (intent already in `debug-bridge-plan.md`, reference it).

```mermaid
flowchart TD
    S3[3. new tools/build_symbol_shim.py<br/>stock libs from embedded blocks] --> R
    S1[1. generate_schematic_skeleton.py<br/>env override + rebrand helper<br/>EEPROM/TVS/flash identities + 197 no_connects] --> R
    S2[2. generate_device.py<br/>disposition supply-net names] --> D
    R[4a. KICAD_SYMBOL_DIR=shim regenerate<br/>.kicad_sym + .kicad_sch] --> V
    D[4b. generate_device.py --check<br/>u1-ball-map.csv] --> V
    V[git diff review → docs → PR]
```

## Verification

1. **Baseline** (before any edit): build shim, run unmodified generator → `git diff` must be empty (already proven in planning; re-prove on the branch).
2. After edits, `git diff` contains **only**: the two identity fixes in `AruviX_USB_Power.kicad_sym` + embedded copies in `usb_power.kicad_sch`; flash symbol rename + identity in `config_debug.kicad_sch`; 197 `no_connect` blocks in `fpga_banks.kicad_sch`; supply-net renames in `pinout/u1-ball-map.csv`; the tool/doc changes. Nothing else.
3. `python3 tools/generate_device.py --check` and `python3 tools/generate_schematic_skeleton.py` (via shim) exit PASS; second run of each is a no-op (idempotent).
4. Greps: no `TVS0500`/`tvs0500`/`24LC16`/`21703d.pdf`/`W25Q32JVSS` left under `boards/aruvix-ecp5/` outside `tools/build_symbol_shim.py`'s reverse-map.
5. **Deferred to the user's Mac** (no kicad-cli/stock libs in this container — say so in the PR): `kicad-cli sch erc` — expect ~235 → ~38 violations, all deliberate (DNP unused-DCU rails + 8 SERDES `pin_not_driven` pending the Lattice ruling); `tools/audit_prelayout.py` (needs kicad-cli netlist export); regen idempotency against the real stock libraries.

Then commit on a branch and open a PR.

## Out of scope (deliberate)

- Verified-correct items need no change: VIN_3V3→GND (dead-battery sink start per SLVSH93A §8.3.2), ADCIN 0 Ω straps (Table 8-2 decode 7/0), 1.2 V core (LFE5UM5G), CFG straps/pulls, EEPROM 0x50 addressing, diff-pair/bank assignments, LPF↔assignments.csv (26 signals).
- Already-tracked fabrication blockers (power-calculator vs 15 W, PD EEPROM image + readback, Lattice DCU ruling, DCUA loopback, land patterns, stackup) — owned by the project's existing gates; don't duplicate.
- No ERC exclusions for the DNP DCU group — leaving them visible is intentional until the Lattice ruling lands.