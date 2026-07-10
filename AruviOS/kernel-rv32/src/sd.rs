//! SD-card driver (SPI mode) for the AruviX SoC, layered on `spi.rs`.
//!
//! Brings a card up with the standard SPI-mode handshake and reads 512-byte
//! blocks:
//!   1. 80 idle clocks with CS high (card enters SPI mode)
//!   2. CMD0  GO_IDLE_STATE            -> R1 = 0x01
//!   3. CMD8  SEND_IF_COND (0x1AA)     -> R7 (SDv2, voltage/pattern echo)
//!   4. ACMD41 (CMD55 + CMD41, HCS)    -> loop until R1 = 0x00 (ready)
//!   5. CMD58 READ_OCR                 -> CCS bit: SDHC (block) vs SDSC (byte) addr
//!   6. CMD17 READ_SINGLE_BLOCK        -> R1, token 0xFE, 512 data bytes, 2 CRC
//!
//! Deliberately minimal (no write, no multi-block) — enough to read a boot image
//! or filesystem off a real card. SDHC block addressing is assumed for reads.

use crate::spi;

/// Send a 6-byte SPI command (CS already asserted); return the R1 response.
fn send_cmd(idx: u8, arg: u32, crc: u8) -> u8 {
    spi::xfer(0x40 | idx);
    spi::xfer((arg >> 24) as u8);
    spi::xfer((arg >> 16) as u8);
    spi::xfer((arg >> 8) as u8);
    spi::xfer(arg as u8);
    spi::xfer(crc);
    // R1 arrives within a few bytes; its top bit is 0.
    let mut r = 0xFF;
    for _ in 0..8 {
        r = spi::xfer(0xFF);
        if r & 0x80 == 0 {
            break;
        }
    }
    r
}

/// Initialize the card. Returns Ok(true) for SDHC/SDXC (block addressing),
/// Ok(false) for a standard-capacity card, or Err(()) if init fails.
pub fn init() -> Result<bool, ()> {
    // 80 clocks with CS de-asserted so the card enters SPI mode.
    spi::cs(false);
    for _ in 0..10 {
        spi::xfer(0xFF);
    }

    spi::cs(true);

    // CMD0: go idle (needs a valid CRC).
    let mut r = 0xFF;
    for _ in 0..10 {
        r = send_cmd(0, 0, 0x95);
        if r == 0x01 {
            break;
        }
    }
    if r != 0x01 {
        spi::cs(false);
        return Err(());
    }

    // CMD8: check voltage range / SDv2 (needs a valid CRC); consume the R7 trailer.
    let _ = send_cmd(8, 0x0000_01AA, 0x87);
    let mut r7 = [0u8; 4];
    for b in r7.iter_mut() {
        *b = spi::xfer(0xFF);
    }

    // ACMD41 with HCS: repeat CMD55+CMD41 until the card leaves idle.
    let mut ready = false;
    for _ in 0..1000 {
        let _ = send_cmd(55, 0, 0xFF);
        if send_cmd(41, 0x4000_0000, 0xFF) == 0x00 {
            ready = true;
            break;
        }
    }
    if !ready {
        spi::cs(false);
        return Err(());
    }

    // CMD58: read OCR, check the CCS bit (bit 30) for block vs byte addressing.
    let r58 = send_cmd(58, 0, 0xFF);
    let mut ocr = [0u8; 4];
    for b in ocr.iter_mut() {
        *b = spi::xfer(0xFF);
    }
    spi::cs(false);
    spi::xfer(0xFF); // trailing clocks to release the bus

    if r58 != 0x00 {
        return Err(());
    }
    Ok((ocr[0] & 0x40) != 0) // CCS
}

/// Read one 512-byte block at `lba` (block address) into `buf` (>= 512 bytes).
pub fn read_block(lba: u32, buf: &mut [u8]) -> bool {
    spi::cs(true);
    if send_cmd(17, lba, 0xFF) != 0x00 {
        spi::cs(false);
        return false;
    }
    // Wait for the data start token (0xFE).
    let mut tok = 0xFF;
    for _ in 0..2000 {
        tok = spi::xfer(0xFF);
        if tok != 0xFF {
            break;
        }
    }
    if tok != 0xFE {
        spi::cs(false);
        return false;
    }
    for b in buf.iter_mut().take(512) {
        *b = spi::xfer(0xFF);
    }
    spi::xfer(0xFF); // discard the 2-byte CRC
    spi::xfer(0xFF);
    spi::cs(false);
    true
}
