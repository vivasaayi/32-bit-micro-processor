//! Text-mode video driver for the AruviX SoC (`AruviCore/io/text_vram.v`).
//!
//! The screen is an 80x60 grid of character cells, memory-mapped one byte per
//! cell (row-major) at `VRAM_BASE`. Writing a glyph code makes it appear on the
//! HDMI/DVI output; the video hardware scans the buffer on its own pixel clock.
//! This lets AruviOS put text on a monitor, not just the serial console.

use crate::platform;

pub const COLS: usize = 80;
pub const ROWS: usize = 60;

#[inline]
fn cell(idx: usize) -> *mut u8 {
    (platform::VRAM_BASE + idx) as *mut u8
}

/// Clear the whole screen to spaces and reset the hardware scroll to 0, so that
/// direct `putc_at`/`puts_at` (physical cells) line up with what's displayed.
pub fn clear() {
    unsafe { SCROLL = 0 };
    set_scroll_reg(0);
    for i in 0..COLS * ROWS {
        unsafe { cell(i).write_volatile(b' ') };
    }
}

/// Write one glyph at (row, col).
pub fn putc_at(row: usize, col: usize, c: u8) {
    if row < ROWS && col < COLS {
        unsafe { cell(row * COLS + col).write_volatile(c) };
    }
}

/// Write a string starting at (row, col), clipped to the row.
pub fn puts_at(row: usize, col: usize, s: &str) {
    let mut c = col;
    for b in s.bytes() {
        if c >= COLS {
            break;
        }
        putc_at(row, c, b);
        c += 1;
    }
}

// ─── Scrolling console with a cursor ────────────────────────────────────────
//
// A hardware-scrolled text console: the screen shows the most recent ROWS lines,
// and scrolling up is a single register write + clearing one line (no data
// movement). The cursor is drawn as a solid block glyph (0x7F).

const CURSOR: u8 = 0x7F;

static mut CUR_ROW: usize = 0; // cursor position in VISIBLE coordinates
static mut CUR_COL: usize = 0;
static mut SCROLL: usize = 0; // hardware-scroll row (displayed top line)

fn set_scroll_reg(row: usize) {
    unsafe { (platform::SCROLL_BASE as *mut u32).write_volatile(row as u32) };
}

/// Write a glyph at VISIBLE (vrow, col), mapping through the current scroll.
fn write_vis(vrow: usize, col: usize, c: u8) {
    let pr = (unsafe { SCROLL } + vrow) % ROWS;
    unsafe { cell(pr * COLS + col).write_volatile(c) };
}

fn scroll_up() {
    unsafe {
        SCROLL = (SCROLL + 1) % ROWS;
        set_scroll_reg(SCROLL);
        // clear the line newly exposed at the bottom (visible row ROWS-1)
        let pr = (SCROLL + (ROWS - 1)) % ROWS;
        for col in 0..COLS {
            cell(pr * COLS + col).write_volatile(b' ');
        }
    }
}

/// Reset the console: scroll 0, cursor home, screen cleared.
pub fn console_reset() {
    unsafe {
        SCROLL = 0;
        CUR_ROW = 0;
        CUR_COL = 0;
    }
    set_scroll_reg(0);
    clear();
    write_vis(0, 0, CURSOR);
}

/// Print one character at the cursor, handling newline, backspace, wrap, scroll.
pub fn cputc(c: u8) {
    // erase the block cursor at the current position first
    unsafe { write_vis(CUR_ROW, CUR_COL, b' ') };
    match c {
        b'\n' => unsafe {
            CUR_COL = 0;
            if CUR_ROW + 1 < ROWS {
                CUR_ROW += 1;
            } else {
                scroll_up();
            }
        },
        0x08 => unsafe {
            if CUR_COL > 0 {
                CUR_COL -= 1;
            }
            write_vis(CUR_ROW, CUR_COL, b' ');
        },
        _ => unsafe {
            write_vis(CUR_ROW, CUR_COL, c);
            CUR_COL += 1;
            if CUR_COL >= COLS {
                CUR_COL = 0;
                if CUR_ROW + 1 < ROWS {
                    CUR_ROW += 1;
                } else {
                    scroll_up();
                }
            }
        },
    }
    unsafe { write_vis(CUR_ROW, CUR_COL, CURSOR) };
}

/// Print a string on the console.
pub fn cputs(s: &str) {
    for b in s.bytes() {
        cputc(b);
    }
}
