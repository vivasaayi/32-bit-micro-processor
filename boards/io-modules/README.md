# AruviX output & human-interface module product line

The third module line, closing the loop the other two leave open: the sensor
line (`../sensor-modules/`) teaches *reading* the world and the actuator line
(`../actuator-modules/`) teaches *moving* it — this line teaches *showing*,
*sounding*, *storing*, and *talking to a human*. It covers everything the
classic Arduino "37-in-1" kits offer on the output/interaction side, done
properly at 3.3 V PMOD with mandatory HDL.

Status: **schematic capture complete — all 19 modules ERC 0/0 (--severity-all),
netlist-membership verified.** Notable: axo-016 PS/2 ships as a pigtail-adapter
carrier (no Mini-DIN-6 footprint exists in the stock libraries — tracked in
`../BACKLOG.md`). Directory naming: `axo-<catalog##>-<function>`
(AXO = AruviX Output/interaction). All part picks verified against the stock
KiCad 9 libraries per the platform rule; exceptions are in the deferred
section.

## Why this line matters most for students

With a keyboard module, a display module, and a storage module, the AruviX
ECP5 stops being a peripheral of a laptop and becomes a **standalone
computer**: PS/2 keyboard in, VGA/LCD out, microSD for AruviOS storage. That
end-state — "the OS you wrote, running on the CPU you wrote, on the board you
built, with its own screen and keyboard" — is the strongest story the whole
platform can tell, and every module here is a step toward it.

It is also the instant-gratification line: blinking bars, scanned digits, and
buzzer melodies are the experiments beginners actually start with, and they
teach multiplexing, timing, and refresh — natural FPGA territory.

## Line-specific design rules

- Same PMOD/3.3 V/outline/HDL standard as the sensor line
  (`../sensor-modules/README.md`), including the 100 Ω series-resistor and
  I2C pull-up jumper rules.
- Display modules that need 5 V (LCD1602 backlight, MAX7219) regulate or
  buffer on-module; logic to the host stays 3.3 V (74AHCT/74LVC buffers,
  stock).
- Anything with a refresh loop (7-seg scan, matrix, VGA) must expose its
  timing generator as a reusable HDL core — refresh and video timing are the
  curriculum, not a nuisance.
- Human-input modules debounce in HDL, not RC-only — reuse the `debounce`
  core from sensor Phase 0.

## Catalog — 19 modules in 5 categories

### 1. LEDs and segment displays (L1–L3)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 1 | LED bar + traffic light | 10-seg bar graph + discrete R/Y/G | GPIO | L1 |
| 2 | 4-digit 7-segment, direct scan | CA56-12 4-digit common-anode | GPIO ×12 (multiplex) | L2 |
| 3 | Shift-register lab | 2× 74HC595 + 7-seg + LEDs | serial shift (roll your own SPI) | L2 |
| 4 | 8×8 LED matrix | MAX7219 | SPI | L3 |

#2 teaches display multiplexing with nothing between the FPGA and the
segments; #3 teaches what SPI *is* by bit-banging a shift chain first; #4
then shows the same job done by a dedicated controller.

### 2. Character and graphic displays (L3–L5)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 5 | Character LCD | LCD1602 (HD44780, 4-bit mode), stock WC1602A | parallel 4-bit + E/RS | L3 |
| 6 | OLED graphic | SSD1306 128×64 | I2C (or SPI variant) | L3 |
| 7 | VGA output | resistor-ladder DAC + DSUB-15, dual-row PMOD | RGB + HSYNC/VSYNC | L4 |
| 8 | SPI TFT carrier | socket for common ST7735 1.8" module | SPI + DC/RST | L4 |

#7 is the classic FPGA rite of passage (video timing from scratch, 640×480
@ 25.175 MHz ≈ the ECP5's 25 MHz with stock tolerance; character generator →
framebuffer progression). #8 follows the socketed-carrier pattern from
sensor #21/#46 since ST7735 has no stock assets.

### 3. Sound output (L2–L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 9 | Buzzer pack | active buzzer + passive piezo | GPIO / PWM | L2 |
| 10 | Analog waveform DAC | MCP4725 (I2C) + MCP4822 (SPI) on one board | I2C + SPI | L3 |
| 11 | I2S audio out | MAX98357A class-D amp + speaker terminal | I2S | L4 |

#9 is melodies and alarms (PWM frequency lesson); #10 is the DDS/waveform
lab (sine tables, phase accumulators — and the counterpart to the sensor
line's ADC modules); #11 completes the audio path the I2S mics (#27–29)
started: record → filter in fabric → play back.

### 4. Human input (L1–L3)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 12 | Matrix keypad interface | header + ESD for 4×4 membrane keypad | row/col scan GPIO | L2 |
| 13 | Analog joystick carrier | socket for common XY thumbstick breakout + ADS7042-class ADC | SPI + button GPIO | L3 |
| 14 | IR remote link | TSDP341xx receiver + IR LED emitter | demodulated GPIO | L3 |
| 15 | Potentiometer + slider bank | 2× rotary + 1× slide pot + ADC | SPI | L3 |
| 16 | PS/2 keyboard/mouse | mini-DIN-6 + level shift (stock) | PS/2 clock/data | L3 |

#14 covers NEC protocol decode *and* encode (remote-control a robot from the
actuator line). #16 is a keystone for the standalone-computer goal: PS/2 is
open-collector 5 V and slow — ideal first "real peripheral" for AruviOS.

### 5. Storage and time (L3–L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 17 | microSD card | stock hinged/push socket, SPI mode | SPI | L4 |
| 18 | RTC + coin cell | DS3231 (TCXO) + CR2032 holder | I2C | L3 |
| 19 | Memory sampler | 24LC256 I2C EEPROM + W25Q64 SPI NOR flash | I2C + SPI | L3 |

#17 (SPI-mode SD + FAT16/32 reader in HDL, then an AruviOS block driver) is
the storage keystone. #19 contrasts byte-writable EEPROM with page/sector
NOR flash — directly relevant since the ECP5 boots from the same W25Q-class
flash. #18 adds BCD, alarms, and battery-backed state.

## Suggested student projects this line unlocks

- **Digital clock:** RTC + 4-digit 7-seg + buzzer alarm + encoder to set.
- **Music player:** microSD (WAV) → I2S amp, keypad transport controls.
- **Pong / breakout:** VGA + joystick — pure-fabric video game.
- **Data logger:** any sensor module → RTC timestamp → microSD CSV.
- **IR-remote robot:** IR receiver + actuator-line motor driver.
- **Standalone AruviX computer:** PS/2 keyboard + VGA terminal + microSD
  running AruviOS — the platform capstone.

## Rollout phases

- **Phase A — instant gratification (with sensor Phase 1):** #1, #2, #9 —
  L1/L2 boards that make the first lab sessions rewarding; trivial hardware,
  panel filler.
- **Phase B — the classics:** #3, #4, #5, #12, #14, #18, #19.
- **Phase C — the computer:** #7 (VGA), #16 (PS/2), #17 (microSD), #6, #10.
  Sequenced with AruviOS driver work so each board ships with an OS demo.
- **Phase D — polish:** #8, #11, #13, #15.

## HDL library additions

`seg7_scan` (N-digit multiplexer + hex decoder), `vga_timing` (parameterized
mode generator) + `chargen` (font ROM terminal), `ps2_rx/tx`, `sd_spi` +
`fat_reader`, `nec_ir_rx/tx`, `dds_core` (phase accumulator + sine ROM),
`i2s_tx`, `keypad_scan`. Same testbench/release bar as the other lines.

## Deferred / substitution notes

| Item | Blocker | Path |
| --- | --- | --- |
| ST7735 TFT (#8) | No stock assets | Socketed carrier for the ubiquitous 1.8" breakout (same pattern as sensor #21/#46) |
| Thumbstick (#13) | No stock footprint for SKRH/COM-09032 joysticks | Socketed carrier for the common breakout; fully SMT version needs a verified custom footprint |
| TM1637 4-digit driver | No stock assets | Not needed — #2 (direct scan) and #3 (74HC595) teach the same content better |
| HDMI/DVI out | Depends on ECP5 rev-A SERDES/TMDS pin planning, not a PMOD module | Revisit as a host-board feature, not a module |

## Open decisions

- VGA (#7) needs a dual-row PMOD or both sockets (12 signals: 4R+4G+4B is too
  many for one row) — decide the color depth (3/3/2 single-socket vs 4/4/4
  dual) before rev-A PMOD spacing is frozen, same constraint as camera #50.
- Whether #17 should also expose 4-bit SD mode pins for a later high-speed
  lesson, or stay SPI-only.
- Whether to fold #15 (pots) into #13 (joystick) as one "analog input fun"
  board.
