# Rev-A configuration and recovery contract

Rev A boots the `LFE5UM5G-85F-8BG554I` from a Winbond `W25Q128JVSIQ`
128 Mbit, 3.3 V SPI NOR flash in serial Master SPI mode.

## FPGA and flash mapping

| Function | FPGA ball | Flash pin |
| --- | --- | --- |
| Chip select | AB2 `SN/CSN` | 1 `CS#` |
| Data from flash | AD2 `D1/MISO` | 2 `DO/IO1` |
| Write protect / IO2 | AF2 `D2/IO2` | 3 `WP#/IO2` |
| Data to flash | AE2 `D0/MOSI` | 5 `DI/IO0` |
| Clock | AE3 `MCLK/SCK` through 33 Ohm | 6 `CLK` |
| Hold / IO3 / CSSPIN | AA2 `CSSPIN` | 7 `HOLD#/IO3` |

The flash uses the 208 mil SOIC-8 package and is powered from the same 3.3 V
rail as VCCIO8.

## Boot straps and pulls

`CFG[2:0] = 010` selects serial Master SPI:

- CFG2: 499 Ohm pull-down.
- CFG1: 4.7 kOhm pull-up to 3.3 V.
- CFG0: 499 Ohm pull-down.
- PROGRAMN, INITN, DONE: 10 kOhm pull-up to 3.3 V.
- MCLK: 1 kOhm pull-up plus 33 Ohm source-series resistor near the FPGA.
- MOSI, MISO, and IO2: 10 kOhm pull-up.
- CSSPIN/IO3: 4.7 kOhm pull-up.
- Flash CS#: 10 kOhm idle pull-up.
- TDI, TMS, TDO: 4.7 kOhm pull-up; TCK: 4.7 kOhm pull-down.

The PROGRAM pushbutton pulls PROGRAMN low. It must only be used after all FPGA
power rails are stable.

The generated minimum-boot phase-2 trial connects the complete Master-SPI bus,
R40, and all six signal pull resistors. The trial closes 13 ratsnest edges and
passes its exact all-layer clearance audit. CS and MCLK currently cross the
secondary In4.Cu ground pour; In1.Cu remains solid, but return-path review and
canonical-layout promotion are required before fabrication.

The generated minimum-boot phase-3 trial connects CFG[2:0], PROGRAMN, INITN,
DONE, the PROGRAM pushbutton, its GND return, and J2 pin 10. It closes eight
additional ratsnest edges and passes the exact all-layer clearance audit. The
trial moves SW1 from `(167, 126)` mm, where both PROGRAMN pads overlapped U5,
to `(152, 139)` mm. The pull resistors are physically mounted on B.Cu, so their
target stubs are routed on B.Cu. CFG0/INITN use In2.Cu and PROGRAMN/DONE use
In4.Cu provisionally; crosstalk, return-path, and canonical-layout review remain
required before fabrication.

## Recovery header

The direct 2x5 header remains usable without the FT2232H:

| Pin | Signal | Pin | Signal |
| ---: | --- | ---: | --- |
| 1 | +3V3 reference | 2 | GND |
| 3 | TCK | 4 | GND |
| 5 | TDO | 6 | GND |
| 7 | TMS | 8 | GND |
| 9 | TDI | 10 | PROGRAMN |

The bitstream must retain the Master SPI port when background flash access is
required in user mode. Boot validation must cover blank flash, valid image,
CRC failure, PROGRAM-button restart, and direct-JTAG recovery.

## Primary references

- Lattice ECP5/ECP5-5G sysCONFIG User Guide, FPGA-TN-02039-2.5:
  <https://www.latticesemi.com/view_document?document_id=50462>
- Winbond W25Q128JV product documentation:
  <https://www.winbond.com/hq/support/documentation/?__locale=en&category=%2F.categories%2Fresources%2Fdatasheet%2F&family=%2Fproduct%2Fcode-storage-flash-memory%2Fserial-nor-flash%2Findex.html&line=%2Fproduct%2Fcode-storage-flash-memory%2Findex.html&pno=W25Q128JV>
