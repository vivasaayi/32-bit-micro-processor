//! AruviOS Shell for RV32
//!
//! Interactive command shell over UART serial.
//! Mirrors the x86_64 kernel shell but uses UART instead of VGA.

use crate::uart;

const MAX_INPUT: usize = 128;

// ─── Built-in Utilities ─────────────────────────────────────────────────────

type UtilityFn = fn(&[&str]);

struct Utility {
    name: &'static str,
    help: &'static str,
    runner: UtilityFn,
}

static UTILITIES: &[Utility] = &[
    Utility {
        name: "echo",
        help: "echo [text] - prints text",
        runner: util_echo,
    },
    Utility {
        name: "sum",
        help: "sum a b - adds two integers",
        runner: util_sum,
    },
    Utility {
        name: "about",
        help: "about - project info",
        runner: util_about,
    },
    Utility {
        name: "mem",
        help: "mem <addr> - read 32-bit word at hex address",
        runner: util_mem,
    },
    Utility {
        name: "memw",
        help: "memw <addr> <val> - write 32-bit word to hex address",
        runner: util_memw,
    },
];

// ─── REPL ───────────────────────────────────────────────────────────────────

/// Run the Read-Eval-Print Loop. Never returns.
pub fn repl() -> ! {
    let mut input = [0u8; MAX_INPUT];

    loop {
        uart::puts("$ ");
        let len = read_line(&mut input);
        let line = core::str::from_utf8(&input[..len]).unwrap_or_default();
        handle_command(line);
    }
}

/// Read a line from UART, echoing characters back.
fn read_line(buf: &mut [u8; MAX_INPUT]) -> usize {
    let mut len = 0;

    loop {
        // Poll UART for input. We busy-poll rather than `wfi`: RX interrupts are
        // not enabled, so `wfi` would halt the hart with nothing to wake it
        // (deadlock on both QEMU and the interrupt-less FPGA SoC).
        let Some(c) = uart::getc() else {
            continue;
        };

        match c {
            b'\r' | b'\n' => {
                uart::puts("\n");
                return len;
            }
            // Backspace (0x08) or DEL (0x7F)
            0x08 | 0x7F => {
                if len > 0 {
                    len -= 1;
                    // Erase character on terminal: backspace, space, backspace
                    uart::putc(0x08);
                    uart::putc(b' ');
                    uart::putc(0x08);
                }
            }
            // Printable ASCII
            0x20..=0x7E => {
                if len < MAX_INPUT - 1 {
                    buf[len] = c;
                    len += 1;
                    uart::putc(c); // Echo
                }
            }
            _ => {} // Ignore control characters
        }
    }
}

// ─── Command Dispatch ───────────────────────────────────────────────────────

fn handle_command(line: &str) {
    let trimmed = line.trim();
    if trimmed.is_empty() {
        return;
    }

    // Split into command + args (max 16 args)
    let mut parts = trimmed.split_whitespace();
    let Some(cmd) = parts.next() else {
        return;
    };

    // Collect args into a fixed-size array (no heap allocation)
    let mut args_buf: [&str; 16] = [""; 16];
    let mut argc = 0;
    for arg in parts {
        if argc < 16 {
            args_buf[argc] = arg;
            argc += 1;
        }
    }
    let args = &args_buf[..argc];

    match cmd {
        "help" => {
            uart::puts("Built-in commands:\n");
            uart::puts("  help              - show this help\n");
            uart::puts("  clear / cls       - clear screen\n");
            uart::puts("  run <name> [args] - run a utility\n");
            uart::puts("\nFile commands (RAM disk):\n");
            uart::puts("  dir               - list files\n");
            uart::puts("  type <f>          - print file contents\n");
            uart::puts("  write <f> <text>  - create/overwrite a file with a line\n");
            uart::puts("  append <f> <text> - add a line to a file\n");
            uart::puts("  del <f>           - delete a file\n");
            uart::puts("  copy <s> <d>      - copy a file\n");
            uart::puts("  rename <o> <n>    - rename a file\n");
            uart::puts("  df                - filesystem usage\n");
            uart::puts("\nPrograms (compiled by AruviCompiler):\n");
            uart::puts("  nqueens           - N-Queens solver (backtracking)\n");
            uart::puts("  tree              - binary search tree (heap/malloc)\n");
            uart::puts("  sort              - insertion sort\n");
            uart::puts("\nDemos:\n");
            uart::puts("  tasks             - cooperative multitasking\n");
            uart::puts("  anim [frames]     - bouncing-ball animation\n");
            uart::puts("\nUtilities (also runnable by name):\n");
            for util in UTILITIES {
                uart::puts("  ");
                uart::puts(util.help);
                uart::puts("\n");
            }
        }
        "run" => {
            if args.is_empty() {
                uart::puts("usage: run <utility> [args]\n");
                return;
            }
            let target = args[0];
            let rest = &args[1..];
            if let Some(util) = UTILITIES.iter().find(|u| u.name == target) {
                (util.runner)(rest);
            } else {
                uart::puts("utility not found: ");
                uart::puts(target);
                uart::puts("\n");
            }
        }
        "clear" | "cls" => {
            // ANSI escape: clear screen + move cursor home
            uart::puts("\x1b[2J\x1b[H");
        }
        // ─── RAM-disk file commands (DOS-style) ───
        "dir" | "ls" => cmd_dir(),
        "type" | "cat" => cmd_type(args),
        "write" => cmd_write(args, false),
        "append" => cmd_write(args, true),
        "del" | "rm" | "erase" => cmd_del(args),
        "copy" | "cp" => cmd_copy(args),
        "rename" | "ren" | "mv" => cmd_rename(args),
        "df" | "free" => cmd_df(),
        // ─── Run a baked-in DSA program compiled by AruviCompiler (-os) ───
        "nqueens" => cmd_run_prog(prog_blobs::NQUEENS, "nqueens"),
        "tree" => cmd_run_prog(prog_blobs::TREE, "tree"),
        "sort" => cmd_run_prog(prog_blobs::SORT, "sort"),
        // ─── SPI flash: identify + boot a program off storage (SoC only) ───
        #[cfg(feature = "aruvix-soc")]
        "spiid" => cmd_spiid(),
        #[cfg(feature = "aruvix-soc")]
        "boot" | "flashrun" => cmd_flashrun(),
        // ─── SD card (SPI mode): init + read a 512-byte block (SoC only) ───
        #[cfg(feature = "aruvix-soc")]
        "sdinit" => cmd_sdinit(),
        #[cfg(feature = "aruvix-soc")]
        "sdread" => cmd_sdread(args),
        // ─── HDMI/DVI text screen (SoC only) ───
        #[cfg(feature = "aruvix-soc")]
        "screen" => cmd_screen(args),
        // ─── Standalone terminal: PS/2 keyboard in, HDMI screen out ───
        #[cfg(feature = "aruvix-soc")]
        "term" => cmd_term(),
        // ─── Scrolling console demo: print N numbered lines ───
        #[cfg(feature = "aruvix-soc")]
        "lines" => cmd_lines(args),
        // ─── Multitasking + graphics demos ───
        "tasks" => crate::demos::demo_tasks(),
        "anim" => {
            let frames = if args.is_empty() { 80 } else { parse_i32(args[0]).unwrap_or(80) as u32 };
            crate::demos::demo_anim(frames);
        }
        _ => {
            // Try direct utility name (convenience — no need for "run" prefix)
            if let Some(util) = UTILITIES.iter().find(|u| u.name == cmd) {
                (util.runner)(args);
            } else {
                uart::puts("unknown command: ");
                uart::puts(cmd);
                uart::puts("\n");
            }
        }
    }
}

// ─── Utility Implementations ────────────────────────────────────────────────

fn util_echo(args: &[&str]) {
    for (i, arg) in args.iter().enumerate() {
        if i > 0 {
            uart::putc(b' ');
        }
        uart::puts(arg);
    }
    uart::puts("\n");
}

fn util_sum(args: &[&str]) {
    if args.len() != 2 {
        uart::puts("usage: sum <a> <b>\n");
        return;
    }

    match (parse_i32(args[0]), parse_i32(args[1])) {
        (Some(a), Some(b)) => {
            uart::puts("= ");
            uart::put_i32(a.wrapping_add(b));
            uart::puts("\n");
        }
        _ => uart::puts("error: expected integer arguments\n"),
    }
}

fn util_about(_: &[&str]) {
    uart::puts("AruviOS - a small RV32IM operating system\n");
    uart::puts("Part of the AruviX platform, built end to end:\n");
    uart::puts("  RISC-V core (Verilog) -> AruviAsm -> AruviCompiler (C) -> AruviOS\n");
    uart::puts("Features: RAM filesystem, ecall syscalls, cooperative\n");
    uart::puts("multitasking, and terminal graphics. Runs on QEMU today and\n");
    uart::puts("targets the ULX3S (Lattice ECP5) FPGA.\n");
    uart::puts("Programs (nqueens/tree/sort) are compiled by AruviCompiler.\n");
}

/// Read a 32-bit word from a memory address (hex).
fn util_mem(args: &[&str]) {
    if args.is_empty() {
        uart::puts("usage: mem <hex_addr>\n");
        return;
    }
    match parse_hex(args[0]) {
        Some(addr) => {
            let val = unsafe { core::ptr::read_volatile(addr as *const u32) };
            uart::puts("0x");
            uart::put_hex(addr);
            uart::puts(" = 0x");
            uart::put_hex(val);
            uart::puts("\n");
        }
        None => uart::puts("error: invalid hex address\n"),
    }
}

/// Write a 32-bit word to a memory address (hex).
fn util_memw(args: &[&str]) {
    if args.len() != 2 {
        uart::puts("usage: memw <hex_addr> <hex_val>\n");
        return;
    }
    match (parse_hex(args[0]), parse_hex(args[1])) {
        (Some(addr), Some(val)) => {
            unsafe { core::ptr::write_volatile(addr as *mut u32, val) };
            uart::puts("wrote 0x");
            uart::put_hex(val);
            uart::puts(" to 0x");
            uart::put_hex(addr);
            uart::puts("\n");
        }
        _ => uart::puts("error: invalid hex value\n"),
    }
}

// ─── File Commands (RAM disk) ───────────────────────────────────────────────

use crate::fs::{self, FsError};

fn fs_err_msg(e: FsError) -> &'static str {
    match e {
        FsError::NotFound => "file not found",
        FsError::Exists => "file already exists",
        FsError::NoSpace => "directory full",
        FsError::TooLarge => "file too large",
        FsError::NameTooLong => "name too long",
    }
}

fn report(res: Result<(), FsError>, ok_msg: &str) {
    match res {
        Ok(()) => {
            uart::puts(ok_msg);
            uart::puts("\n");
        }
        Err(e) => {
            uart::puts("error: ");
            uart::puts(fs_err_msg(e));
            uart::puts("\n");
        }
    }
}

fn put_bytes(data: &[u8]) {
    for &b in data {
        uart::putc(b);
    }
}

fn cmd_dir() {
    let mut any = false;
    fs::fs().for_each(|name, len| {
        any = true;
        put_bytes(name);
        // pad the name column so sizes line up
        for _ in name.len()..(fs::MAX_NAME + 2) {
            uart::putc(b' ');
        }
        uart::put_dec(len as u32);
        uart::puts(" bytes\n");
    });
    if !any {
        uart::puts("(no files)\n");
    }
    let (used, bytes, cap) = fs::fs().stats();
    uart::puts("  ");
    uart::put_dec(used as u32);
    uart::puts(" file(s), ");
    uart::put_dec(bytes as u32);
    uart::puts(" bytes, ");
    uart::put_dec((cap - used) as u32);
    uart::puts(" free slot(s)\n");
}

fn cmd_type(args: &[&str]) {
    if args.is_empty() {
        uart::puts("usage: type <file>\n");
        return;
    }
    match fs::fs().read(args[0].as_bytes()) {
        Some(data) => {
            put_bytes(data);
        }
        None => {
            uart::puts("file not found: ");
            uart::puts(args[0]);
            uart::puts("\n");
        }
    }
}

fn cmd_write(args: &[&str], append: bool) {
    if args.len() < 2 {
        uart::puts("usage: write <file> <text...>\n");
        return;
    }
    // Join the remaining args with spaces and terminate with a newline, so
    // repeated write/append build up readable multi-line files.
    let mut buf = [0u8; fs::MAX_SIZE];
    let mut n = 0;
    for (i, a) in args[1..].iter().enumerate() {
        if i > 0 && n < buf.len() {
            buf[n] = b' ';
            n += 1;
        }
        for &b in a.as_bytes() {
            if n < buf.len() {
                buf[n] = b;
                n += 1;
            }
        }
    }
    if n < buf.len() {
        buf[n] = b'\n';
        n += 1;
    }
    let name = args[0].as_bytes();
    let res = if append {
        fs::fs().append(name, &buf[..n])
    } else {
        fs::fs().write(name, &buf[..n])
    };
    report(res, if append { "appended" } else { "written" });
}

fn cmd_del(args: &[&str]) {
    if args.is_empty() {
        uart::puts("usage: del <file>\n");
        return;
    }
    report(fs::fs().delete(args[0].as_bytes()), "deleted");
}

fn cmd_copy(args: &[&str]) {
    if args.len() != 2 {
        uart::puts("usage: copy <src> <dst>\n");
        return;
    }
    report(fs::fs().copy(args[0].as_bytes(), args[1].as_bytes()), "copied");
}

fn cmd_rename(args: &[&str]) {
    if args.len() != 2 {
        uart::puts("usage: rename <old> <new>\n");
        return;
    }
    report(fs::fs().rename(args[0].as_bytes(), args[1].as_bytes()), "renamed");
}

/// Print the SPI flash JEDEC ID (identify the storage device).
#[cfg(feature = "aruvix-soc")]
fn cmd_spiid() {
    let (m, t, c) = crate::spi::jedec_id();
    uart::puts("SPI flash JEDEC ID: ");
    uart::put_hex(m as u32);
    uart::puts(" ");
    uart::put_hex(t as u32);
    uart::puts(" ");
    uart::put_hex(c as u32);
    uart::puts("\n");
}

/// Boot a program off SPI flash: a 4-byte little-endian length header at offset
/// 0, then the program image (linked at USER_LOAD_ADDR) from offset 4. Loads it
/// straight into RAM and runs it — no baked-in blob. This is boot-from-storage.
#[cfg(feature = "aruvix-soc")]
fn cmd_flashrun() {
    let len = crate::spi::flash_read_u32(0) as usize;
    // Sanity-bound against the 28 KB program window below the kernel (0x1000..0x8000).
    if len == 0 || len > 28 * 1024 {
        uart::puts("boot: bad program length in flash header (0x");
        uart::put_hex(len as u32);
        uart::puts(")\n");
        return;
    }
    uart::puts("[boot] loading ");
    uart::put_dec(len as u32);
    uart::puts(" bytes from SPI flash...\n");
    unsafe {
        let dst = core::slice::from_raw_parts_mut(crate::proc::USER_LOAD_ADDR as *mut u8, len);
        crate::spi::flash_read(4, dst);
    }
    let code = crate::proc::run_at();
    uart::puts("[boot] exit ");
    uart::put_i32(code);
    uart::puts("\n");
}

/// Initialize the SD card and report its addressing mode.
#[cfg(feature = "aruvix-soc")]
fn cmd_sdinit() {
    match crate::sd::init() {
        Ok(true) => uart::puts("SD card ready: SDHC/SDXC (block addressing)\n"),
        Ok(false) => uart::puts("SD card ready: SDSC (byte addressing)\n"),
        Err(()) => uart::puts("SD init failed\n"),
    }
}

/// Read a 512-byte block off the SD card and dump its first 16 bytes (hex+ASCII).
#[cfg(feature = "aruvix-soc")]
fn cmd_sdread(args: &[&str]) {
    let lba = if args.is_empty() {
        0
    } else {
        parse_i32(args[0]).unwrap_or(0) as u32
    };
    if crate::sd::init().is_err() {
        uart::puts("sdread: SD init failed\n");
        return;
    }
    let mut buf = [0u8; 512];
    if !crate::sd::read_block(lba, &mut buf) {
        uart::puts("sdread: read failed\n");
        return;
    }
    const HEX: &[u8; 16] = b"0123456789ABCDEF";
    uart::puts("block ");
    uart::put_dec(lba);
    uart::puts(" [0..16]:");
    for &b in buf.iter().take(16) {
        uart::putc(b' ');
        uart::putc(HEX[(b >> 4) as usize]);
        uart::putc(HEX[(b & 0xF) as usize]);
    }
    uart::puts("  \"");
    for &b in buf.iter().take(16) {
        uart::putc(if (0x20..0x7F).contains(&b) { b } else { b'.' });
    }
    uart::puts("\"\n");
}

/// Draw text on the HDMI/DVI text screen: `screen [text...]` (default: a banner).
#[cfg(feature = "aruvix-soc")]
fn cmd_screen(args: &[&str]) {
    crate::video::clear();
    if args.is_empty() {
        crate::video::puts_at(0, 0, "ARUVIOS");
        crate::video::puts_at(2, 0, "HDMI text video");
    } else {
        let mut col = 0;
        for (i, a) in args.iter().enumerate() {
            if i > 0 {
                crate::video::putc_at(0, col, b' ');
                col += 1;
            }
            crate::video::puts_at(0, col, a);
            col += a.len();
        }
    }
    uart::puts("wrote to the HDMI text screen\n");
}

/// Standalone terminal: read the PS/2 keyboard and echo to the HDMI text screen
/// (and the serial console). Enter exits back to the shell. This makes the SoC a
/// self-contained computer — keyboard in, monitor out, no host required.
#[cfg(feature = "aruvix-soc")]
fn cmd_term() {
    crate::video::console_reset();
    crate::video::cputs("ARUVIOS TERMINAL\n");
    uart::puts("[term] PS/2 keyboard -> HDMI (Enter=newline, Esc=exit)\n");
    loop {
        if let Some(c) = crate::kbd::getc() {
            if c == 0x1B {
                break; // Escape
            }
            crate::video::cputc(c); // full console: newline, wrap, scroll, cursor
            uart::putc(c); // mirror to serial
        }
    }
    uart::puts("\n[term] exit\n");
}

/// Print `n` numbered lines to the scrolling console (default 70) — demonstrates
/// the hardware scroll: the screen ends up showing the most recent ROWS lines.
#[cfg(feature = "aruvix-soc")]
fn cmd_lines(args: &[&str]) {
    let n = if args.is_empty() {
        70
    } else {
        parse_i32(args[0]).unwrap_or(70) as usize
    };
    crate::video::console_reset();
    for i in 0..n {
        crate::video::cputc(b'0' + ((i / 10) % 10) as u8);
        crate::video::cputc(b'0' + (i % 10) as u8);
        crate::video::cputc(b'\n');
    }
    uart::puts("printed numbered lines to the HDMI screen (scrolled)\n");
}

/// Load and run a program image (compiled by AruviCompiler in -os mode).
fn cmd_run_prog(image: &[u8], name: &str) {
    uart::puts("[");
    uart::puts(name);
    uart::puts("] running...\n");
    let code = crate::proc::run(image);
    uart::puts("[");
    uart::puts(name);
    uart::puts("] exit ");
    uart::put_i32(code);
    uart::puts("\n");
}

fn cmd_df() {
    let (used, bytes, cap) = fs::fs().stats();
    uart::puts("RAM disk: ");
    uart::put_dec(used as u32);
    uart::puts("/");
    uart::put_dec(cap as u32);
    uart::puts(" files, ");
    uart::put_dec(bytes as u32);
    uart::puts(" bytes stored (max ");
    uart::put_dec((fs::MAX_FILES * fs::MAX_SIZE) as u32);
    uart::puts(")\n");
}

// ─── Parsing Helpers ────────────────────────────────────────────────────────

fn parse_i32(text: &str) -> Option<i32> {
    let bytes = text.as_bytes();
    if bytes.is_empty() {
        return None;
    }

    let (start, sign) = if bytes[0] == b'-' {
        (1, -1i32)
    } else {
        (0, 1i32)
    };

    if start >= bytes.len() {
        return None;
    }

    let mut acc: i32 = 0;
    for &b in &bytes[start..] {
        if !b.is_ascii_digit() {
            return None;
        }
        acc = acc.checked_mul(10)?;
        acc = acc.checked_add((b - b'0') as i32)?;
    }

    acc.checked_mul(sign)
}

fn parse_hex(text: &str) -> Option<u32> {
    // Strip optional "0x" prefix
    let s = if text.starts_with("0x") || text.starts_with("0X") {
        &text[2..]
    } else {
        text
    };

    if s.is_empty() || s.len() > 8 {
        return None;
    }

    let mut val: u32 = 0;
    for &b in s.as_bytes() {
        let digit = match b {
            b'0'..=b'9' => b - b'0',
            b'a'..=b'f' => b - b'a' + 10,
            b'A'..=b'F' => b - b'A' + 10,
            _ => return None,
        };
        val = val.checked_shl(4)?;
        val |= digit as u32;
    }

    Some(val)
}

// ─── Baked-in DSA program blobs, selected per platform ──────────────────────
// These are absolute-linked (medlow), so the load address must equal the link
// address. QEMU links them high (user.ld @ 0x80100000); the SoC's 128 KB RAM
// can't reach that, so the SoC blobs are linked low (user-soc.ld @ 0x1000) into
// src/progs/soc/. See proc.rs USER_LOAD_ADDR and build_user_progs_soc.sh.
#[cfg(not(feature = "aruvix-soc"))]
mod prog_blobs {
    pub const NQUEENS: &[u8] = include_bytes!("progs/nqueens.bin");
    pub const TREE: &[u8] = include_bytes!("progs/tree.bin");
    pub const SORT: &[u8] = include_bytes!("progs/sort.bin");
}
#[cfg(feature = "aruvix-soc")]
mod prog_blobs {
    pub const NQUEENS: &[u8] = include_bytes!("progs/soc/nqueens.bin");
    pub const TREE: &[u8] = include_bytes!("progs/soc/tree.bin");
    pub const SORT: &[u8] = include_bytes!("progs/soc/sort.bin");
}
