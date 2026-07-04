//! Terminal graphics for AruviOS.
//!
//! A character-cell canvas drawn over the UART with ANSI cursor control. Integer
//! primitives only (no FPU): Bresenham lines and a midpoint circle. Redrawing
//! with the cursor homed each frame produces animation. Works anywhere there's a
//! terminal — QEMU today, the FPGA over its FTDI UART tomorrow.

use crate::uart;

pub const W: usize = 60;
pub const H: usize = 24;

struct Canvas {
    buf: [u8; W * H],
}

use core::cell::UnsafeCell;
struct Global(UnsafeCell<Canvas>);
unsafe impl Sync for Global {}
static CANVAS: Global = Global(UnsafeCell::new(Canvas { buf: [b' '; W * H] }));

#[allow(clippy::mut_from_ref)]
fn canvas() -> &'static mut Canvas {
    unsafe { &mut *CANVAS.0.get() }
}

/// Fill the whole canvas with `ch`.
pub fn clear(ch: u8) {
    canvas().buf.fill(ch);
}

/// Set one cell (silently clipped to the canvas).
pub fn plot(x: i32, y: i32, ch: u8) {
    if x >= 0 && y >= 0 && (x as usize) < W && (y as usize) < H {
        canvas().buf[y as usize * W + x as usize] = ch;
    }
}

/// Bresenham line from (x0,y0) to (x1,y1).
pub fn line(mut x0: i32, mut y0: i32, x1: i32, y1: i32, ch: u8) {
    let dx = (x1 - x0).abs();
    let dy = -(y1 - y0).abs();
    let sx = if x0 < x1 { 1 } else { -1 };
    let sy = if y0 < y1 { 1 } else { -1 };
    let mut err = dx + dy;
    loop {
        plot(x0, y0, ch);
        if x0 == x1 && y0 == y1 {
            break;
        }
        let e2 = 2 * err;
        if e2 >= dy {
            err += dy;
            x0 += sx;
        }
        if e2 <= dx {
            err += dx;
            y0 += sy;
        }
    }
}

/// Axis-aligned rectangle outline.
pub fn rect(x0: i32, y0: i32, x1: i32, y1: i32, ch: u8) {
    line(x0, y0, x1, y0, ch);
    line(x0, y1, x1, y1, ch);
    line(x0, y0, x0, y1, ch);
    line(x1, y0, x1, y1, ch);
}

/// Midpoint circle centered at (cx,cy) with radius r.
pub fn circle(cx: i32, cy: i32, r: i32, ch: u8) {
    let mut x = r;
    let mut y = 0;
    let mut err = 1 - r;
    while x >= y {
        plot(cx + x, cy + y, ch);
        plot(cx - x, cy + y, ch);
        plot(cx + x, cy - y, ch);
        plot(cx - x, cy - y, ch);
        plot(cx + y, cy + x, ch);
        plot(cx - y, cy + x, ch);
        plot(cx + y, cy - x, ch);
        plot(cx - y, cy - x, ch);
        y += 1;
        if err < 0 {
            err += 2 * y + 1;
        } else {
            x -= 1;
            err += 2 * (y - x) + 1;
        }
    }
}

/// Home the cursor and paint the whole canvas.
pub fn render() {
    uart::puts("\x1b[H"); // cursor to top-left (no full clear -> flicker-free)
    let c = canvas();
    for row in 0..H {
        for col in 0..W {
            uart::putc(c.buf[row * W + col]);
        }
        uart::puts("\r\n");
    }
}

/// Clear the terminal and hide the cursor (call once before an animation).
pub fn begin_screen() {
    uart::puts("\x1b[2J\x1b[H\x1b[?25l");
}

/// Show the cursor again (call once after an animation).
pub fn end_screen() {
    uart::puts("\x1b[?25h");
}

/// Crude busy-wait between frames (no timer on this platform).
pub fn delay(n: u32) {
    let mut i: u32 = 0;
    while i < n {
        unsafe { core::ptr::read_volatile(&i) };
        i += 1;
    }
}
