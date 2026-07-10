# microSD SPI storage contract

Rev A connects a removable microSD card directly to the FPGA in SPI mode.
There is no SDIO level translator and no dedicated card-detect FPGA input.

## Connector and power

- J5: Molex `104031-0811`, push-pull microSD connector with detect switch.
- FB9, C127, and C128 create the filtered `SD_3V3_FILT` card rail.
- J5 VSS and shield connect to digital ground.
- The mechanical detect contact is marked no-connect for rev A. Software
  determines card availability from command responses.

The connector is rated for a removable card, but card insertion/removal while
actively transferring data is not supported by the initial firmware.

## SPI mapping

| SPI role | SD contact | FPGA ball | Net |
| --- | --- | --- | --- |
| Chip select | DAT3 | B24 | `SD_D3` |
| MOSI | CMD | D24 | `SD_CMD` |
| MISO | DAT0 | B26 | `SD_D0` |
| Clock | CLK | D23 | `SD_CLK_RAW` through R63 to `SD_CLK` |

R63 is a 33 ohm source-series damping resistor placed beside the FPGA.
R64-R68 are 47 kohm pull-ups for DAT3, CMD, DAT0, DAT1, and DAT2. DAT1 and
DAT2 remain otherwise unused in SPI mode.

D9-D12 are TI `TPD1E05U06DYA` low-capacitance ESD devices on CLK, CMD, DAT0,
and DAT3. Place them close to J5 with short ground returns.

## Layout and bring-up

- Put J5 at a board edge with an unobstructed card insertion envelope.
- Route clock from FPGA to R63 before any other clock copper.
- Keep CLK away from the oscillator, JTAG clock, and SERDES reference clock.
- Verify the Molex footprint, card overhang, keep-out, and detect-switch
  polarity against the current drawing before placement freeze.
- During bring-up, test initialization, block reads, block writes, removal at
  idle, and power cycling with both SDHC and SDXC cards.
