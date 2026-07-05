//! SPI driver for the AruviX SoC (`AruviCore/io/spi_master.v`).
//!
//! Byte-at-a-time, mode-0 SPI master with two MMIO registers:
//!   CTRL/STATUS (+0): write bit0 = assert chip-select; read bit0 = busy
//!   DATA        (+4): write a byte to start an 8-bit transfer; read the byte
//!                     that was shifted in
//!
//! Enough to talk to a 25-series SPI NOR flash: JEDEC ID and READ (0x03). This
//! is how AruviOS loads a program image off storage (see shell `boot`/`flashrun`).

use crate::platform;

const CTRL: usize = 0x0;
const DATA: usize = 0x4;

const STATUS_BUSY: u32 = 1 << 0;
const CTRL_CS: u32 = 1 << 0;

#[inline]
fn reg(off: usize) -> *mut u32 {
    (platform::SPI_BASE + off) as *mut u32
}

/// Assert (true) or release (false) chip-select.
pub fn cs(assert: bool) {
    unsafe {
        reg(CTRL).write_volatile(if assert { CTRL_CS } else { 0 });
    }
}

/// Full-duplex transfer: shift out `tx`, return the byte shifted in.
pub fn xfer(tx: u8) -> u8 {
    unsafe {
        reg(DATA).write_volatile(tx as u32);
        while reg(CTRL).read_volatile() & STATUS_BUSY != 0 {} // wait for the transfer
        (reg(DATA).read_volatile() & 0xff) as u8
    }
}

/// Read `buf.len()` bytes from NOR flash starting at `addr` (command 0x03).
pub fn flash_read(addr: u32, buf: &mut [u8]) {
    cs(true);
    xfer(0x03); // READ DATA
    xfer((addr >> 16) as u8);
    xfer((addr >> 8) as u8);
    xfer(addr as u8);
    for b in buf.iter_mut() {
        *b = xfer(0x00); // clock a dummy byte out; capture the data byte
    }
    cs(false);
}

/// Read a little-endian u32 from flash offset `addr`.
pub fn flash_read_u32(addr: u32) -> u32 {
    let mut b = [0u8; 4];
    flash_read(addr, &mut b);
    u32::from_le_bytes(b)
}

/// Read the 3-byte JEDEC ID (command 0x9F): (manufacturer, type, capacity).
pub fn jedec_id() -> (u8, u8, u8) {
    cs(true);
    xfer(0x9F);
    let m = xfer(0);
    let t = xfer(0);
    let c = xfer(0);
    cs(false);
    (m, t, c)
}
