# Phase 1 — ULX3S schematic study guide

> **Active target note, 2026-07-10:** use this guide directly for the rev-A
> ECP5/ECP5-5G board. ULX3S is the functional and electrical reference, but the
> new board still gets its own schematic, ball assignments, ERC, layout, and
> DRC review. The CertusPro-NX/LFCPNX work is parked for a later commercial
> board.

The reference design is cloned at `~/work/reference/ulx3s` (github.com/emard/ulx3s,
KiCad legacy format). This guide walks it sheet by sheet in dependency order.
For each sheet: what it does, the real parts on it, the questions to answer
while reading, the rev-A verdict, and a redraw exercise. The redraws + notes
become the learning-platform hardware docs (`docs/hw/`).

**Setup**: `brew install --cask kicad` (KiCad 8/9 opens legacy `.sch` and will
offer to migrate — keep the original untouched, save migrated copies elsewhere).
Open `ulx3s.pro` → the top sheet links all sub-sheets.

**Method per sheet** (repeat for every sheet, ~1–2 evenings each):
1. Read the sheet with the part datasheets open.
2. Answer the questions below in writing (they become `docs/hw/notes-<sheet>.md`).
3. Redraw the block from scratch in a scratch KiCad project — *not* copy-paste;
   the redraw is where the learning happens.
4. Record the rev-A delta (what we keep / change / delete, and why).

---

## Study order & sheet map

Dependency-ordered: power first (everything depends on it), then config, then
I/O. Real components extracted from the sheets are listed so you can pull
datasheets before opening KiCad.

### 1. `power.sch` — the power tree ⭐ KEEP (adapted)

Parts found: **3× TLV62569DBV** (TI 2A buck converters — one per rail:
3.3 V / 2.5 V / 1.1 V), BAT54W + 1N914 diodes (input ORing/protection), 2N7002 +
BC857 (soft power switch around the PWR button), MCP7940NT + 32.768 kHz crystal
(RTC — battery-backed clock).

Questions to answer:
- Trace VBUS (USB 5 V) → each rail. What sets each buck's output voltage
  (feedback divider values)?
- What's the inductor + capacitor per buck, and why those values (datasheet
  "typical application")?
- How does the PWR button do soft on/off through the 2N7002/BC857 pair?
- Which ECP5 supply pins take which rail (VCC=1.1, VCCAUX=2.5, VCCIO banks=3.3)?
  Does ECP5 need sequencing? (Datasheet says tolerant, but read it yourself.)

rev-A verdict: **keep the 3 bucks + protection nearly verbatim** (proven, cheap,
2 A headroom). **Delete** the RTC (MCP7940NT + crystal + battery) — AruviOS has
no wall-clock. Consider replacing the soft-power transistor pair with a plain
slide switch (simpler; decide during redraw).

Exercise: redraw one complete buck (3.3 V rail) with the feedback network and
annotate every component's job.

### 2. `usb.sch` — USB, programming, and the keyboard trick ⭐ KEEP (upgraded)

Parts found: **FT231XQ** (USB-UART), **two micro-USB connectors** (US1 = FTDI;
US2 = the famous "PS/2 keyboard over a USB connector" port), 25 MHz oscillator
(also on this sheet), ESD/protection diodes (3.6 V zeners, STPS2L40AF), 1N914s.

**Finding #1 (important):** ULX3S does *not* use an FT2232H. It uses the
cheaper, UART-only **FT231X**, and does JTAG through its slow async-bitbang mode
(that's why `fujprog` exists). Our plan **upgrades to FT2232H**: channel A =
real MPSSE JTAG (fast, standard `openFPGALoader` path), channel B = the AruviOS
serial console. Costs a few dollars more, needs its own EEPROM (93LC56) —
worth it. Study the FT231X wiring here for the *protection/ESD pattern*, then
redraw with FT2232H using FTDI's reference schematic (datasheet §"applications").
- How is US2 wired to FPGA pins for PS/2? Where are the pullups, what voltage?
  (This is exactly our `ps2_clk/ps2_dat` port.)
- Where does the 25 MHz oscillator connect, and what powers/enables it?

rev-A verdict: **keep** US2-as-PS/2 verbatim; **replace** FT231X with FT2232H +
EEPROM; **keep** the oscillator; USB-C instead of micro-USB for power+data
(needs the two 5.1 k CC pulldowns — the one new thing USB-C adds).

Exercise: draw the FT2232H block (from FTDI's datasheet) wired for JTAG+UART to
an ECP5, with the ULX3S's ESD pattern on the USB lines.

### 3. `flash.sch` — configuration flash ⭐ KEEP (verbatim)

Parts found: **IS25LP128F-JBLE** (128 Mbit SPI NOR — exactly what our plan
assumed), 1N914s.

- Which ECP5 sysCONFIG pins does it use (CCLK, MOSI/MISO, CSn, and the
  PROGRAMN/INITN/DONE trio)? Cross-check with the ECP5 sysCONFIG appendix (TN).
- What do the diodes/pullups on PROGRAMN/DONE do?
- How does the FPGA boot from it (master SPI mode), and how is it programmed
  in-system (through the FPGA via JTAG bridging)?

rev-A verdict: **verbatim** (this is the "flash W25Q128/IS25LP128 → standalone
boot" step of bring-up; note our `boot`-from-flash AruviOS feature uses the SoC
SPI at 0x10003000 — a *different* bus from sysCONFIG. Decide during redraw: one
shared flash with muxing, or config flash on sysCONFIG + microSD as the OS
storage. **Recommended: the latter — zero muxing complexity.**)

Exercise: redraw + write the config-boot sequence (release from PROGRAMN to
DONE) in your own words.

### 4. `gpdi.sch` — the HDMI/DVI output ⭐ KEEP (simplified)

Parts found: **PCA9306D** (I²C level translator), 3.6 V zener ESD parts, and the
FPGA TMDS pin wiring with its series resistors.

**Finding #2:** the PCA9306 is there for the HDMI **DDC** bus (EDID readout /
CEC) — 5 V-tolerant I²C translation. Our SoC never reads EDID; nearly all
monitors display 640×480@60 DVI without DDC. rev-A verdict: **omit the PCA9306**
(keep the footprint unpopulated if nervous). Study here:
- How are the 4 differential pairs formed from plain 3.3 V pins (the "GPDI"
  pseudo-differential trick: series R values, AC-coupling or not, pin pairing)?
- Which FPGA balls are used and why (bank, adjacency)? Compare with our
  `board_r1.lpf` gpdi sites (A16/B16, A14/C14, A12/A13, A17/B18).
- What ESD protection sits on the connector?

Exercise: redraw the connector + one TMDS pair with every resistor annotated;
note the 100 Ω differential routing requirement for layout.

### 5. `wifi.sch` — ESP32 **and the microSD** ✂ SPLIT

Parts found: **ESP32** (delete — Finding from our plan review) — but this sheet
also contains the **microSD socket**, because on the ULX3S the SD card is
*shared* between ESP32 and FPGA.

**Finding #3:** with the ESP32 deleted, the SD socket becomes FPGA-only, which
*simplifies* the wiring: no sharing, no bus fight — just the 4 SPI-mode lines
to our SoC's `sd_clk/sd_cmd/sd_d0/sd_d3` + pullups.
- Which SD pins get pullups and why (SPI-mode spec)?
- How is card power gated/decoupled?

rev-A verdict: **delete ESP32 entirely; extract the microSD circuit** into our
own "storage" sheet, wired only to the FPGA.

Exercise: draw the microSD-in-SPI-mode block standalone (socket, pullups,
decoupling), labeled with our SoC port names.

### 6. `ram.sch` — SDRAM ✂ DELETE

MT48LC16M16A2 SDRAM. We're BRAM-only (128 KB, linker-enforced). Skim for
curiosity (bus width, length-matching implications) but do not redraw. If a
future rev-B wants it, this sheet is the starting point.

### 7. `analog.sch` — ADC ✂ DELETE. `serdes.sch` — PCIe serdes ✂ DELETE.

Skim only. Nothing our platform uses.

### 8. `blinkey.sch` + `gpio.sch` — LEDs, buttons, headers ⭐ KEEP (trimmed)

11 LEDs (we need 8), buttons, 2× CONN_02X20 GPIO headers (we spec 2× PMOD
instead — smaller). Study the LED series-resistor sizing and button
debounce/pullup pattern (our `rst_n_btn` PULLMODE=UP expects a simple
switch-to-GND).

rev-A verdict: 8 LEDs, 2 buttons (reset + user), 2× PMOD.

---

## The rev-A sheet plan (what you'll draw, mapped from the above)

| Our sheet | Source material | Status vs ULX3S |
|---|---|---|
| `power` | power.sch | 3 bucks kept; RTC + soft-power deleted |
| `usb-ftdi` | usb.sch + FTDI datasheet | FT231X → **FT2232H + EEPROM**; USB-C |
| `config-flash` | flash.sch | verbatim (IS25LP128) |
| `fpga-core` | (ECP5 datasheet) | decoupling per rail, all VCC balls, PROGRAMN/DONE, JTAG header |
| `video` | gpdi.sch | TMDS pairs kept; PCA9306/DDC omitted |
| `storage` | wifi.sch (SD part only) | microSD, FPGA-only |
| `keyboard` | usb.sch (US2) | USB-A socket wired PS/2, 3.3 V pullups |
| `ui` | blinkey/gpio.sch | 8 LEDs, 2 buttons, 2× PMOD |

Sheets deleted outright: ram, wifi (ESP32 half), analog, serdes, RTC section of
power. Roughly **half the ULX3S disappears** — that's the de-risking.

## Findings log (kept current as study proceeds)

1. ULX3S uses FT231X + bitbang JTAG, not FT2232H → we deliberately upgrade.
2. gpdi's PCA9306 is DDC/EDID only → omit for rev-A (DVI without DDC).
3. microSD lives on the wifi sheet, shared with ESP32 → becomes FPGA-only,
   simpler than the original.
4. Power sheet carries an RTC (MCP7940NT) → delete; no wall-clock in AruviOS.
5. The 25 MHz oscillator is on usb.sch (not a clock sheet) — sheet organization
   is by *connector region*, not function. Ours will be by function.
