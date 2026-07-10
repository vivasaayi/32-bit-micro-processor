//! PS/2 keyboard driver for the AruviX SoC (`AruviCore/io/ps2_kbd.v`).
//!
//! The hardware delivers raw scan-code bytes (set 2) via an MMIO register
//! (`load -> {valid(bit8), scancode}`, the read clears valid). This driver runs
//! the small state machine that set 2 needs: `0xF0` prefixes a key *release*,
//! `0xE0` prefixes an *extended* key, and shift is tracked as a modifier. It maps
//! make codes to ASCII and returns a character only on a key press.
//!
//! The font ROM is uppercase-only, so letters map to UPPERCASE (no shift needed
//! to see them) — a lowercase font is a future extension.

use crate::platform;

static mut BREAK: bool = false; // next code is a key release
static mut EXT: bool = false; // next code is an extended key
static mut SHIFT: bool = false; // (tracked; letters are uppercase regardless for now)

/// Read a raw scan code if one is waiting (non-blocking).
fn raw() -> Option<u8> {
    let w = unsafe { (platform::KBD_BASE as *const u32).read_volatile() };
    if w & 0x100 != 0 {
        Some((w & 0xFF) as u8)
    } else {
        None
    }
}

/// Non-blocking: returns an ASCII byte on a key press, else None. Consumes at
/// most one scan code per call (prefixes/releases return None).
pub fn getc() -> Option<u8> {
    let sc = raw()?;
    unsafe {
        if sc == 0xF0 {
            BREAK = true;
            return None;
        }
        if sc == 0xE0 {
            EXT = true;
            return None;
        }
        let brk = BREAK;
        BREAK = false;
        let _ext = EXT;
        EXT = false;

        // Shift make/break just updates the modifier.
        if sc == 0x12 || sc == 0x59 {
            SHIFT = !brk;
            return None;
        }
        if brk {
            return None; // ignore all other key releases
        }
        let ch = translate(sc);
        if ch != 0 {
            Some(ch)
        } else {
            None
        }
    }
}

/// Set-2 make code -> ASCII (uppercase letters; 0 = unmapped).
fn translate(sc: u8) -> u8 {
    match sc {
        0x1C => b'A', 0x32 => b'B', 0x21 => b'C', 0x23 => b'D',
        0x24 => b'E', 0x2B => b'F', 0x34 => b'G', 0x33 => b'H',
        0x43 => b'I', 0x3B => b'J', 0x42 => b'K', 0x4B => b'L',
        0x3A => b'M', 0x31 => b'N', 0x44 => b'O', 0x4D => b'P',
        0x15 => b'Q', 0x2D => b'R', 0x1B => b'S', 0x2C => b'T',
        0x3C => b'U', 0x2A => b'V', 0x1D => b'W', 0x22 => b'X',
        0x35 => b'Y', 0x1A => b'Z',
        0x45 => b'0', 0x16 => b'1', 0x1E => b'2', 0x26 => b'3',
        0x25 => b'4', 0x2E => b'5', 0x36 => b'6', 0x3D => b'7',
        0x3E => b'8', 0x46 => b'9',
        0x29 => b' ', 0x5A => b'\n', 0x66 => 0x08, // space, enter, backspace
        0x76 => 0x1B, // Escape
        _ => 0,
    }
}
