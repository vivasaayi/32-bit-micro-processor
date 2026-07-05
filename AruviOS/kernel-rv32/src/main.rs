//! AruviOS RV32 Kernel — Main Entry Point
//!
//! This is the Rust entry point for the AruviOS kernel running on RISC-V 32-bit.
//! The boot assembly (_entry in boot.S) sets up the stack, zeroes BSS, then
//! calls kmain().
//!
//! Platform support:
//!   - QEMU virt (default): NS16550A UART at 0x10000000
//!   - AruviX hardware:     Custom UART at 0xF0000000

#![no_std]
#![no_main]

mod demos;
mod fs;
mod gfx;
#[cfg(feature = "aruvix-soc")]
mod kbd;
mod proc;
#[cfg(feature = "aruvix-soc")]
mod sd;
mod shell;
#[cfg(feature = "aruvix-soc")]
mod spi;
mod task;
mod uart;
#[cfg(feature = "aruvix-soc")]
mod video;

use core::panic::PanicInfo;

// Include the boot assembly — this provides _entry, the true entry point
core::arch::global_asm!(include_str!("boot.S"));
// Trap handler + program context switch (ecall syscalls, enter/exit_program)
core::arch::global_asm!(include_str!("trap.S"));

// ─── Platform Constants ─────────────────────────────────────────────────────

/// QEMU virt machine: NS16550A UART at 0x10000000
#[cfg(feature = "qemu-virt")]
pub mod platform {
    pub const UART_BASE: usize = 0x1000_0000;
    pub const PLATFORM_NAME: &str = "QEMU virt (riscv32)";
}

/// AruviX custom processor: UART at 0xF0000000 (I/O space)
#[cfg(feature = "aruvix-hw")]
pub mod platform {
    pub const UART_BASE: usize = 0xF000_0000;
    pub const PLATFORM_NAME: &str = "AruviX RISC Processor";
}

/// AruviX synthesizable SoC (fpga/aruvix_soc.v on ECP5). This is the *real*
/// silicon target: the RV32IM core + block RAM + the memory-mapped peripherals
/// we built up in RTL. Memory map (see fpga/aruvix_soc.v):
///   0x10000000  UART  (+0 TX: store byte / load {31'b0,busy};  +4 RX: load {23'b0,valid,byte})
///   0x10001000  GPIO/LED
///   0x10002000  machine timer (mtime/mtimecmp)
/// Program RAM is 128 KB at 0x0, entry 0x8000 (see src/linker-soc.ld).
#[cfg(feature = "aruvix-soc")]
pub mod platform {
    pub const UART_BASE: usize = 0x1000_0000;
    pub const GPIO_BASE: usize = 0x1000_1000;
    pub const TIMER_BASE: usize = 0x1000_2000;
    pub const SPI_BASE: usize = 0x1000_3000;
    pub const VRAM_BASE: usize = 0x1000_4000;  // text video: byte per cell (row*80+col)
    pub const KBD_BASE: usize = 0x1000_6000;   // PS/2 keyboard: load -> {valid, scancode}
    pub const SCROLL_BASE: usize = 0x1000_7000; // text video hardware-scroll row
    pub const PLATFORM_NAME: &str = "AruviX SoC (ECP5)";
}

// ─── Kernel Entry ───────────────────────────────────────────────────────────

/// Rust kernel entry point. Called by boot assembly after stack + BSS setup.
#[no_mangle]
pub extern "C" fn kmain() -> ! {
    // Initialize UART for serial output
    uart::init();

    // Print boot banner
    uart::puts("\n");
    uart::puts("========================================\n");
    uart::puts("  AruviX HobbyOS (RV32) \n");
    uart::puts("  Platform: ");
    uart::puts(platform::PLATFORM_NAME);
    uart::puts("\n");
    uart::puts("========================================\n");
    uart::puts("\n");

    // Show memory info
    uart::puts("[boot] Kernel running in M-mode\n");
    uart::puts("[boot] UART initialized at 0x");
    uart::put_hex(platform::UART_BASE as u32);
    uart::puts("\n");
    uart::puts("[boot] Stack set up, BSS zeroed\n");
    uart::puts("\n");

    // Start the interactive shell
    uart::puts("Type 'help' for available commands.\n\n");
    shell::repl();
}

// ─── Panic Handler ──────────────────────────────────────────────────────────

#[panic_handler]
fn panic(info: &PanicInfo) -> ! {
    uart::puts("\n!!! KERNEL PANIC !!!\n");

    if let Some(location) = info.location() {
        uart::puts("  at ");
        uart::puts(location.file());
        uart::puts(":");
        uart::put_dec(location.line());
        uart::puts("\n");
    }

    // Halt forever
    loop {
        // WFI — wait for interrupt (reduces power, acts as a hint to stop)
        unsafe { core::arch::asm!("wfi") };
    }
}
