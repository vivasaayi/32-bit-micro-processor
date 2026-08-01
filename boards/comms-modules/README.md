# AruviX communication module product line

The fourth module line: connectivity between an AruviX system and the outside
world. The sensor line reads, the actuator line moves, the I/O line interacts
with a human — this line puts the project on a network. It spans the
pragmatic path (offloaded controllers that just work) and the flagship path
(build the MAC/protocol engine in fabric).

Status: **schematic capture complete — all 8 modules ERC 0/0 (--severity-all),
netlist-membership verified; Ethernet designs cross-checked against the
WIZnet reference schematic and Microchip LAN8720A checklist.** Directory naming: `axc-<catalog##>-<function>`
(AXC = AruviX Comms). All primary part picks verified against the stock
KiCad 9 libraries; exceptions in the deferred section.

## Line-specific design rules

- Same PMOD/3.3 V/outline/HDL standard as the other lines
  (`../sensor-modules/README.md`).
- RF modules (LoRa, nRF24, ESP32) keep the antenna area clear of ground
  pour and respect the module vendor's keep-out; antenna side faces away
  from the PMOD plug.
- Every radio brings its IRQ/data-ready pin to a PMOD pin, per the platform
  interrupt rule.
- Modules that can draw current spikes (ESP32 WiFi TX ≈ 350 mA) carry local
  bulk capacitance and note the budget against the host PMOD 3.3 V rail
  limit in their README; if the rail can't support it, the module takes an
  optional external 3.3–5 V input.
- Paired lesson rule: where an offloaded controller exists (W5500), the
  fabric-built equivalent (LAN8720 + soft MAC) is the follow-on lesson, and
  both use the same upper-layer HDL/AruviOS interfaces so students can swap.

## Catalog — 8 modules

| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 1 | SPI Ethernet | W5500 (offloaded TCP/IP) + MagJack | SPI + INT | L3 |
| 2 | Ethernet PHY | LAN8720A (RMII) + MagJack | RMII (50 MHz) | L5 |
| 3 | WiFi/BLE co-processor | ESP32-C3-MINI-1 | UART (AT firmware) + EN/BOOT | L3 |
| 4 | LoRa radio | RFM95W (SX1276, 868/915 MHz) | SPI + DIO IRQs | L3 |
| 5 | 2.4 GHz packet radio | nRF24L01+ module socket (2×4 header) | SPI + CE/IRQ | L3 |
| 6 | Crypto element | ATECC608 | I2C | L3 |
| 7 | USB-UART console | FT232RL or CP2102 + USB-C receptacle | UART + RTS/CTS | L1 |
| 8 | USB low-speed soft-host lab | USB-A socket + resistors/ESD only | 2× GPIO (D+/D−) | L5 |

Notes per module:

- **#1 vs #2 is the line's core teaching pair.** W5500 gets a student to a
  working web server in a weekend; LAN8720 is the graduate course — MAC,
  ARP, ICMP, UDP built in fabric, then a real network stack in AruviOS.
  The ECP5 generates the 50 MHz RMII reference clock from a PLL.
- **#3**: the FPGA stays the brain; the ESP32 is a modem (AT command set
  over UART). Also doubles as the platform's path to MQTT/cloud demos.
  Later lesson: replace AT firmware with esp-hosted for SPI throughput.
- **#5**: socket carrier for the ubiquitous nRF24L01+ breakout (generic
  2×4 header, no custom footprint). Cheap two-way robot remote — pairs
  with the joystick module (`axo-013`) and the actuator line.
- **#6**: secure boot / signing / authenticated telemetry lessons; pairs
  with #1–#4 for a security mini-curriculum (and with the deferred
  fingerprint carrier in the sensor-line backlog).
- **#7**: every AruviOS session needs a console; owning this board makes
  kits self-contained instead of assuming a random USB dongle. USB-C
  receptacle with 5.1 k CC pull-downs, reusing the usb-c-5v-breakout
  experience.
- **#8**: the famous "USB in pure fabric" project — bit-bang USB 1.1
  low-speed host with nothing but resistors, enough to read a keyboard or
  mouse. Zero-cost hardware, maximum bragging rights; the PS/2 module
  (`axo-016`) is the warm-up.

## Suggested student projects

- Web-served sensor dashboard: any sensor module + #1, HTTP in AruviOS.
- LoRa field sensor: SCD40/BME280 + #4 + battery board, months on a charge.
- Radio-controlled robot: joystick + #5 on one host, #5 + motor drivers on
  the robot.
- Signed telemetry: #6 signs readings before #3 publishes via MQTT.
- Fabric ping: answer ICMP echo entirely in Verilog through #2 — no CPU.

## Rollout phases

- **Phase A — pragmatic connectivity:** #7 (console, ships with every kit),
  #1 (W5500), #3 (ESP32). Gets projects online with modest HDL.
- **Phase B — radios:** #4, #5, #6.
- **Phase C — flagships:** #2 (soft MAC), #8 (soft USB host), sequenced
  with AruviOS network-stack work.

## HDL library additions

`rmii_mac` (tx/rx + CRC32), `arp_icmp_udp` offload cores, `spi_w5500`
driver + socket API shim, `lora_phy` driver, `nrf24_ctrl`, `usb_ls_host`
(bit-banged SIE), `atecc_i2c` with wake pulse handling. Same
testbench/release bar as the other lines; network cores get packet-level
golden-model testbenches.

## Deferred / substitution notes

| Item | Blocker | Path |
| --- | --- | --- |
| CC1101 / sub-GHz ASK-OOK (433 MHz remotes) | No stock KiCad assets | RFM95 covers sub-GHz; revisit if garage-door-protocol lessons are wanted |
| MAX3421E full USB host | No stock assets | #8 covers low-speed host in fabric; full-/high-speed USB is a future host-board (ULPI PHY) feature, not a PMOD module |
| KSZ8081 (alternative PHY) | Stock assets exist | LAN8720A chosen for breakout ubiquity and lower price; revisit at layout if supply flips |
| ESP32-C3-MINI-1 (#3) | No stock symbol | Use ESP32-C3-WROOM-02 (stock, same C3 silicon, mature AT firmware); ESP32-C6-MINI-1 is also stock if WiFi 6 is wanted |

## Footprint verification (2026-07-12)

Every catalog part is now verified to the footprint level in the stock
libraries: W5500 (LQFP-48), LAN8720A (VQFN-24), ATECC608B (SOIC-8),
FT232RL (SSOP-28), CP2102N (QFN-28), Hanrun HR911105A MagJack,
ESP32-C3-WROOM-02, nRF24 socket (PinSocket 2x04), USB-A THT receptacles.
One note: the RFM95W symbol ships without a default footprint — assign
`RF_Module:HOPERF_RFM9XW_SMD` explicitly at capture. **Zero blockers: the
whole line is buildable stock-only.**

## Open decisions

- Whether #1 and #2 share one MagJack footprint/BOM (same jack, different
  controller side) to amortize the RJ45 sourcing.
- ESP32 module (#3): plain AT UART only on rev 1, or route the SPI pins too
  so esp-hosted is a firmware-only upgrade later.
- Whether the RMII 50 MHz clock topology (host PLL out vs. PHY oscillator)
  is fixed by the module or left as a solder-jumper choice — affects which
  PMOD pin must be clock-capable on the host.
