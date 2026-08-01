# AruviX sensor module product line

A family of ~50 small sensor PCBs that plug into the AruviX ECP5 board (and any
other PMOD host), designed as a graded curriculum for learning FPGA
programming. Each module teaches a specific digital interface or signal-
processing technique, from single-wire GPIO up to parallel video capture.

Status: **schematic capture complete for 46/50.** The shared generators
live in `../pmod-common/`. Directory naming: `axs-<catalog##>-<sensor>`.

**46 of 50 module schematics are generated, ERC clean (0 errors /
0 warnings with `--severity-all`), and netlist-membership-verified.** Every
directory regenerates deterministically from its `generate_design.py`. The
four remaining catalog entries are blocked on verified custom footprints —
see `DEFERRED.md` (#14 UV, #41 SGP40, #48/#49 thermal arrays), which also
records the nine part substitutions and their rationale.

| Cat # | Module | Interface class |
| --- | --- | --- |
| 1 | `axs-001-buttons/` | GPIO |
| 2 | `axs-002-hall-reed/` | GPIO |
| 3 | `axs-003-pir/` | GPIO (carrier) |
| 4 | `axs-004-vibration/` | GPIO + comparator |
| 5 | `axs-005-encoder/` | GPIO quadrature |
| 6 | `axs-006-ds18b20/` | 1-Wire |
| 7 | `axs-007-sht31/` | I2C — **PCB laid out, DRC clean** |
| 8 | `axs-008-bmp280/` | I2C |
| 9 | `axs-009-bme280/` | I2C |
| 10 | `axs-010-max31865/` | SPI (PT100 RTD, 2/3/4-wire jumpers) |
| 11 | `axs-011-photodiode/` | GPIO + comparator |
| 12 | `axs-012-ambient-light/` | I2C (APDS-9301) |
| 13 | `axs-013-color/` | I2C (APDS-9251) |
| 15 | `axs-015-apds9960/` | I2C + INT (gesture) |
| 16 | `axs-016-adxl343/` | SPI |
| 17 | `axs-017-lsm6dsm/` | SPI (6-axis IMU) |
| 18 | `axs-018-icm20602/` | SPI (high-rate IMU) |
| 19 | `axs-019-lis3mdl/` | I2C (magnetometer) |
| 20 | `axs-020-tlv493d/` | I2C (3D hall / rotary) |
| 21 | `axs-021-ultrasonic/` | pulse timing (carrier) |
| 22 | `axs-022-ir-reflective/` | GPIO (line-sensor pair) |
| 23 | `axs-023-vl53l1x/` | I2C + INT (ToF) |
| 24 | `axs-024-lidar/` | UART (carrier, ext 5 V) |
| 25 | `axs-025-mmwave/` | UART + GPIO (carrier) |
| 26 | `axs-026-sound-trigger/` | GPIO + analog (MAX9814) |
| 27 | `axs-027-pdm-mic/` | PDM |
| 28 | `axs-028-ics43434/` | I2S |
| 29 | `axs-029-stereo-mics/` | I2S stereo pair |
| 30 | `axs-030-piezo/` | SPI ADC (ADS7042) |
| 31 | `axs-031-mcp3008/` | SPI ADC, 8-ch |
| 32 | `axs-032-ads1115/` | I2C ADC, 16-bit |
| 33 | `axs-033-sigma-delta/` | comparator + RC (fabric ADC lab) |
| 34 | `axs-034-ina219/` | I2C (current/power) |
| 35 | `axs-035-max31855/` | SPI read-only (thermocouple) |
| 36 | `axs-036-hx711/` | bit-bang serial (load cell) |
| 37 | `axs-037-fsr/` | SPI ADC (force) |
| 38 | `axs-038-touch/` | GPIO (TTP223, custom symbol) |
| 39 | `axs-039-flow/` | GPIO pulse (carrier) |
| 40 | `axs-040-soil/` | SPI ADC (carrier) |
| 42 | `axs-042-scd40/` | I2C (true-NDIR CO2) |
| 43 | `axs-043-eco2/` | I2C (CCS811) |
| 44 | `axs-044-particulate/` | UART (carrier, ext 5 V) |
| 45 | `axs-045-gas/` | SPI ADC + GPIO (carrier, ext 5 V) |
| 46 | `axs-046-gps/` | UART + PPS (carrier) |
| 47 | `axs-047-rfid/` | SPI (carrier) |
| 50 | `axs-050-camera/` | 8-bit DVP, dual PMOD (carrier) |

Authoring conventions for new modules live in `../pmod-common/AUTHORING.md`;
verified Pmod-spec facts (pin-1 orientation, 0.9" dual-socket pitch,
interface type numbers) are in `../pmod-common/PMOD-SPEC-NOTES.md`.
Carrier boards that host 5 V plug-ins (#24, #44, #45) take the 5 V from an
external screw terminal — the PMOD 3.3 V rail is never used for heaters or
5 V modules, and module-driven lines are clamped or level-safe.

PCB layout: `../pmod-common/sensor_pcb_lib.py` plus
`axs-007-sht31/generate_pcb.py` produce the first complete board (20 × 25 mm,
2-layer, DRC clean with schematic parity). The J1 placement recipe
(rotation 270, body face flush with the bottom edge, odd/even pad
translation) matches Pmod spec 1.2.0 Figure 2 — verified, see
`../pmod-common/PMOD-SPEC-NOTES.md`.

## Why this fits the platform

- The AruviX ECP5 rev-A already provides two standard 12-pin PMOD host sockets
  at fixed 3.3 V (see `../aruvix-ecp5/expansion-plan.md`). Modules that follow
  the Digilent Pmod Interface Specification 1.2 work on AruviX and on every
  commercial FPGA dev board (Digilent, Lattice, ULX3S with adapter), which
  widens the customer base beyond our own board.
- The ECP5 has **no on-chip ADC**. Analog-output sensors therefore carry a
  small SPI or I2C ADC on the module itself. This is a feature, not a
  workaround: it keeps every module a *digital-interface* lesson, and one
  dedicated module teaches building a sigma-delta ADC inside the FPGA.

## Common module standard

Every module in the line shares the same template so that designing #2 through
#50 is mostly library work:

- **Connector:** 12-pin right-angle PMOD plug (2×6, 2.54 mm), 3.3 V only.
  Pin mapping follows Pmod spec 1.2 types: GPIO (Type 1/1A), SPI (Type 2/2A),
  I2C (Type 6), UART (Type 3/3A). Dual-row modules may use both rows.
- **PCB:** shared outline family — 20 × 25 mm single-sensor, 20 × 40 mm for
  larger sensors (camera, particulate, load-cell amp). 2-layer, 0603 passives,
  per the assembly standard in `../README.md`.
- **Silkscreen:** module name, interface type, pin-1 marker, and a
  level badge (L1–L5, see learning path) on the front.
- **Per-module directory contents** (extends the `boards/` convention):

```text
sensor-modules/<module>/
├── README.md            # Sensor theory, register map summary, wiring
├── <module>.kicad_pro/sch/pcb
├── bom/
├── fab/
└── hdl/                 # Verilog driver core + testbench + top-level demo
```

- **HDL deliverable is mandatory.** A module is not "released" until it ships
  a reusable Verilog controller, a self-checking testbench, and a demo that
  runs on the AruviX ECP5 through the open-source flow (Yosys → nextpnr-ecp5 →
  ecppack). Long-term, each driver also gets an AruviOS userspace example.

## Learning path (levels)

| Level | Skill taught | Interface examples |
| --- | --- | --- |
| L1 | GPIO in/out, debouncing, edge detection | switches, PIR, hall, tilt |
| L2 | Precise timing, counters, pulse measurement | ultrasonic, 1-Wire, WS2812, servo/encoder |
| L3 | Serial protocol FSMs | I2C, SPI, UART controllers |
| L4 | Streaming data + filtering | PDM/I2S audio, high-rate IMU, CIC/FIR filters |
| L5 | High-bandwidth capture + DSP | parallel camera, thermal imaging, radar, FFT |

## Catalog — 50 modules in 10 categories

### 1. Starter / discrete digital (L1–L2)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 1 | Button & switch pack | tactile + slide + tilt ball | GPIO | L1 |
| 2 | Reed/magnetic switch | reed + hall switch (AH1815) | GPIO | L1 |
| 3 | PIR motion | AS312/AM312 | GPIO | L1 |
| 4 | Vibration/knock | SW-420 + comparator | GPIO | L1 |
| 5 | Quadrature rotary encoder | EC11 with detent | GPIO ×3 | L2 |

### 2. Environment — temperature, humidity, pressure (L2–L3)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 6 | 1-Wire temperature | DS18B20 | 1-Wire | L2 |
| 7 | Temp/humidity | SHT31 | I2C | L3 |
| 8 | Barometric pressure | BMP390 | I2C/SPI | L3 |
| 9 | Combined T/H/P | BME280 | I2C/SPI | L3 |
| 10 | Precision RTD front end | PT100 + MAX31865 | SPI | L3 |

### 3. Light and optical (L1–L3)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 11 | Photodiode + comparator | photodiode, LM393 | GPIO | L1 |
| 12 | Ambient light | BH1750 | I2C | L3 |
| 13 | RGB color sensor | TCS34725 | I2C | L3 |
| 14 | UV index | LTR390 | I2C | L3 |
| 15 | Gesture/proximity/RGB | APDS-9960 | I2C + INT | L3 |

### 4. Motion — IMU and magnetic (L3–L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 16 | 3-axis accelerometer | ADXL343 (ADXL345-compatible) | I2C/SPI | L3 |
| 17 | 6-axis IMU | LSM6DSO | I2C/SPI | L3 |
| 18 | High-rate 6-axis IMU | ICM-42688-P (FIFO streaming) | SPI | L4 |
| 19 | 3-axis magnetometer | LIS3MDL | I2C/SPI | L3 |
| 20 | Magnetic rotary position | AS5600 | I2C + PWM | L3 |

### 5. Distance and ranging (L2–L5)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 21 | Ultrasonic ranger | RCWL-9610-class, 3.3 V | trigger/echo pulse | L2 |
| 22 | IR reflective/line pair | ITR9909 ×2 + comparator | GPIO | L1 |
| 23 | Time-of-flight laser | VL53L1X | I2C | L3 |
| 24 | UART lidar | TFmini-S | UART | L3 |
| 25 | 24 GHz mmWave presence | LD2410 | UART + GPIO | L4 |

### 6. Sound and audio (L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 26 | Sound-level trigger | MEMS mic + comparator | GPIO | L1 |
| 27 | PDM microphone | MP34DT06 (build CIC filter) | PDM | L4 |
| 28 | I2S microphone | INMP441/ICS-43434 | I2S | L4 |
| 29 | Stereo I2S mic pair | 2× ICS-43434 (beamforming intro) | I2S | L4 |
| 30 | Piezo contact mic + ADC | piezo disc + ADS7042 | SPI | L4 |

### 7. Analog front ends and electrical measurement (L3–L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 31 | 8-ch 10-bit ADC breakout | MCP3008 + potentiometer + LDR | SPI | L3 |
| 32 | 16-bit precision ADC | ADS1115 + screw terminals | I2C | L3 |
| 33 | Sigma-delta ADC lab | LVDS comparator + RC (ADC built in FPGA fabric) | GPIO | L4 |
| 34 | Current/voltage/power monitor | INA219 | I2C | L3 |
| 35 | Thermocouple front end | MAX31855 (type K) | SPI | L3 |

### 8. Force, weight, and flow (L2–L3)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 36 | Load-cell amplifier | HX711 (custom 2-wire serial) | GPIO serial | L2 |
| 37 | Force-sensitive resistor | FSR + ADS7042 | SPI | L3 |
| 38 | Water/liquid level | capacitive pad + TTP223 | GPIO | L1 |
| 39 | Flow meter | hall turbine (pulse counting) | GPIO | L2 |
| 40 | Soil moisture | capacitive probe + ADC | SPI | L3 |

### 9. Air quality and gas (L3)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 41 | VOC index | SGP40 | I2C | L3 |
| 42 | CO2 (true NDIR) | SCD40 | I2C | L3 |
| 43 | eCO2/TVOC | ENS160 | I2C | L3 |
| 44 | Particulate matter | PMS5003 socket module | UART | L3 |
| 45 | Combustible-gas analog | MQ-2 + ADC (5 V heater from PMOD VU option) | SPI | L3 |

### 10. Advanced capture and identity (L3–L5)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 46 | GPS/GNSS | ATGM336H or u-blox MAX-M10 (NMEA parsing) | UART + PPS | L3 |
| 47 | RFID/NFC reader | RC522 | SPI | L3 |
| 48 | 8×8 thermal array | AMG8833 | I2C | L4 |
| 49 | 32×24 thermal camera | MLX90640 | I2C (fast) | L5 |
| 50 | Parallel DVP camera | OV7670 (dual-row PMOD, both sockets) | 8-bit parallel + I2C(SCCB) | L5 |

## Rollout phases

- **Phase 0 — infrastructure (before any sensor):** shared KiCad template
  project (PMOD plug footprint, outline family, title block), shared HDL
  library (`i2c_master`, `spi_master`, `uart`, `pulse_timer`, `pdm_cic`
  cores with testbenches), and a "sensor module design checklist".
- **Phase 1 — pilot, 6 modules, one per protocol class:** #1 (GPIO),
  #21 (pulse timing), #7 (I2C), #16 (SPI), #46 (UART), #6 (1-Wire).
  Panelize together for one cheap fab+assembly order; shake out the template.
- **Phase 2 — fill L1–L3 (~25 modules):** everything I2C/SPI/UART is
  near-copy-paste hardware after Phase 1; effort shifts to HDL + docs.
- **Phase 3 — L4/L5 flagships:** PDM/I2S audio, high-rate IMU, sigma-delta
  lab, thermal cameras, OV7670. These are the marketing showpieces that
  demonstrate why an FPGA beats a microcontroller.

## Design rules specific to this line

- 3.3 V only at the connector. Sensors needing 5 V (MQ-series heaters) or
  1.8 V get module-side regulation; never expose non-3.3 V logic to the host.
- Series resistors (~100 Ω) on every signal pin driven by the sensor side,
  per common PMOD practice, to survive miswiring.
- Every I2C module: fixed 4.7 kΩ pull-ups with a solder-jumper to disconnect
  when chaining modules.
- Interrupt/data-ready pins are always brought to a PMOD pin — teaching
  event-driven design is the point.
- Panelize small modules in shared fab orders to amortize setup cost.

## Open decisions

- Whether to add a Grove/Qwiic adapter module so the line also serves the
  MCU-hobbyist market.
- Whether L5 camera modules justify a higher-bandwidth connector on a future
  ECP5 rev (dual-PMOD spacing must be fixed on rev A for #50 to work).
- Branding/numbering scheme (suggest `AXS-###` = AruviX Sensor).
