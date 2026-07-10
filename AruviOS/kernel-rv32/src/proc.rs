//! Process/program execution for AruviOS.
//!
//! User programs are compiled by AruviCompiler in `-os` mode: they do I/O with
//! `ecall` syscalls and expect the OS to provide a stack. Each is linked at a
//! fixed load address (`user.ld`), copied there, and entered with a fresh stack.
//! Control returns to the shell when the program calls `exit` (syscall 93).

use crate::uart;

/// Fixed load/link address for user programs. Must match the linker script used
/// to build the program blobs.
///  - QEMU / default: high in virt RAM (`user.ld`, 0x80100000).
///  - AruviX SoC: the 32 KB below the kernel in the 128 KB RAM (`user-soc.ld`,
///    0x1000); the kernel itself lives in [0x8000, 0x20000).
#[cfg(not(feature = "aruvix-soc"))]
pub const USER_LOAD_ADDR: usize = 0x8010_0000;
#[cfg(feature = "aruvix-soc")]
pub const USER_LOAD_ADDR: usize = 0x0000_1000;

/// User-program stack (grows down from the top). Lives in kernel `.bss`.
const USER_STACK_SIZE: usize = 16 * 1024;
static mut USER_STACK: [u8; USER_STACK_SIZE] = [0; USER_STACK_SIZE];

extern "C" {
    fn enter_program(entry: usize, user_sp: usize) -> i32;
}

/// Syscall dispatch, called from the trap handler (`ksyscall(num, a0, a1, a2)`).
#[no_mangle]
pub extern "C" fn ksyscall(num: usize, a0: usize, _a1: usize, _a2: usize) -> usize {
    match num {
        1 => {
            // sys_putchar(a0)
            uart::putc(a0 as u8);
            0
        }
        2 => {
            // sys_getchar() -> byte (blocking)
            loop {
                if let Some(c) = uart::getc() {
                    return c as usize;
                }
            }
        }
        _ => usize::MAX, // unknown syscall
    }
}

/// Reports an unexpected trap (called from the asm fault path), then the caller halts.
#[no_mangle]
pub extern "C" fn ktrap_fault(mcause: usize, mepc: usize) {
    uart::puts("\n[trap] unexpected exception  mcause=0x");
    uart::put_hex(mcause as u32);
    uart::puts("  mepc=0x");
    uart::put_hex(mepc as u32);
    uart::puts("\n");
}

/// Load a program image to its link address and run it; returns the exit code.
pub fn run(image: &[u8]) -> i32 {
    unsafe {
        let dst = USER_LOAD_ADDR as *mut u8;
        core::ptr::copy_nonoverlapping(image.as_ptr(), dst, image.len());
        // (No I-cache on this core / QEMU invalidates on write, so no fence.i.)
        run_at()
    }
}

/// Enter a program that has ALREADY been placed at `USER_LOAD_ADDR` (e.g. loaded
/// there directly from storage), giving it a fresh stack. Returns the exit code.
pub fn run_at() -> i32 {
    unsafe {
        let top = core::ptr::addr_of!(USER_STACK) as usize + USER_STACK_SIZE;
        let sp = top & !15; // 16-byte aligned
        enter_program(USER_LOAD_ADDR, sp)
    }
}
