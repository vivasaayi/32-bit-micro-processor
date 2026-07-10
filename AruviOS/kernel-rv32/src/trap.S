# AruviOS trap handler + program context switch.
#
# All code runs in M-mode (no user/supervisor split on this simple core), so a
# user program's `ecall` traps here with mcause = 11 (environment call from M).
# Syscalls (putchar/getchar/…) return to the program via `mret`; `exit` does a
# longjmp back into the shell via exit_program.

.section .text
.align 4
.global _trap_handler
_trap_handler:
    # Save all caller-saved registers on the current (program) stack so the
    # syscall is transparent to the interrupted program.
    addi sp, sp, -64
    sw   ra,  0(sp)
    sw   t0,  4(sp)
    sw   t1,  8(sp)
    sw   t2, 12(sp)
    sw   t3, 16(sp)
    sw   t4, 20(sp)
    sw   t5, 24(sp)
    sw   t6, 28(sp)
    sw   a0, 32(sp)
    sw   a1, 36(sp)
    sw   a2, 40(sp)
    sw   a3, 44(sp)
    sw   a4, 48(sp)
    sw   a5, 52(sp)
    sw   a6, 56(sp)
    sw   a7, 60(sp)

    csrr t0, mcause
    li   t1, 11                 # environment call from M-mode
    bne  t0, t1, _trap_fault

    # ecall: a7 = syscall number. exit() must not return to the program.
    li   t0, 93
    beq  a7, t0, _do_exit
    li   t0, 10
    beq  a7, t0, _do_exit

    # General syscall: ksyscall(num, arg0, arg1, arg2)
    mv   a3, a2
    mv   a2, a1
    mv   a1, a0
    mv   a0, a7
    call ksyscall
    sw   a0, 32(sp)             # syscall return value -> saved a0

    # advance past the ecall instruction
    csrr t0, mepc
    addi t0, t0, 4
    csrw mepc, t0

    lw   ra,  0(sp)
    lw   t0,  4(sp)
    lw   t1,  8(sp)
    lw   t2, 12(sp)
    lw   t3, 16(sp)
    lw   t4, 20(sp)
    lw   t5, 24(sp)
    lw   t6, 28(sp)
    lw   a0, 32(sp)
    lw   a1, 36(sp)
    lw   a2, 40(sp)
    lw   a3, 44(sp)
    lw   a4, 48(sp)
    lw   a5, 52(sp)
    lw   a6, 56(sp)
    lw   a7, 60(sp)
    addi sp, sp, 64
    mret

_do_exit:
    # a0 already holds the program's exit code; abandon this trap frame and the
    # program stack, and unwind to the shell.
    lw   a0, 32(sp)            # exit code (saved a0)
    j    exit_program

_trap_fault:
    # Unexpected exception: hand mcause/mepc to Rust to report, then halt.
    csrr a0, mcause
    csrr a1, mepc
    call ktrap_fault
1:  wfi
    j    1b

# ─── Program context switch ─────────────────────────────────────────────────
# enter_program(entry: a0, user_sp: a1) -> exit_code (a0)
# Saves the shell's callee-saved context, switches to the user stack, and enters
# the program. The program returns control only via exit_program (from exit()).
.section .data
.align 4
g_shell_sp: .word 0

.section .text
.align 4
.global enter_program
enter_program:
    addi sp, sp, -64
    sw   s0,  0(sp)
    sw   s1,  4(sp)
    sw   s2,  8(sp)
    sw   s3, 12(sp)
    sw   s4, 16(sp)
    sw   s5, 20(sp)
    sw   s6, 24(sp)
    sw   s7, 28(sp)
    sw   s8, 32(sp)
    sw   s9, 36(sp)
    sw   s10,40(sp)
    sw   s11,44(sp)
    sw   ra, 60(sp)
    la   t0, g_shell_sp
    sw   sp, 0(t0)             # remember shell sp for exit_program
    mv   sp, a1               # switch to the user stack
    jalr a0                   # enter the program (_start); does not return here
1:  j    1b

.global exit_program
exit_program:
    la   t0, g_shell_sp
    lw   sp, 0(t0)            # back onto the shell stack
    lw   s0,  0(sp)
    lw   s1,  4(sp)
    lw   s2,  8(sp)
    lw   s3, 12(sp)
    lw   s4, 16(sp)
    lw   s5, 20(sp)
    lw   s6, 24(sp)
    lw   s7, 28(sp)
    lw   s8, 32(sp)
    lw   s9, 36(sp)
    lw   s10,40(sp)
    lw   s11,44(sp)
    lw   ra, 60(sp)
    addi sp, sp, 64
    ret                       # return from enter_program with a0 = exit code

# ─── Cooperative task context switch ────────────────────────────────────────
# context_switch(old: *mut Ctx, new: *const Ctx)
# Ctx layout: s0..s11 (0..44), ra (48), sp (52). Saves the current callee-saved
# context into *old and resumes *new. Because it's a normal call, caller-saved
# registers are already dead at the yield point, so only callee-saved + ra + sp
# need saving.
.section .text
.align 4
.global context_switch
context_switch:
    sw   s0,  0(a0)
    sw   s1,  4(a0)
    sw   s2,  8(a0)
    sw   s3, 12(a0)
    sw   s4, 16(a0)
    sw   s5, 20(a0)
    sw   s6, 24(a0)
    sw   s7, 28(a0)
    sw   s8, 32(a0)
    sw   s9, 36(a0)
    sw   s10,40(a0)
    sw   s11,44(a0)
    sw   ra, 48(a0)
    sw   sp, 52(a0)
    lw   s0,  0(a1)
    lw   s1,  4(a1)
    lw   s2,  8(a1)
    lw   s3, 12(a1)
    lw   s4, 16(a1)
    lw   s5, 20(a1)
    lw   s6, 24(a1)
    lw   s7, 28(a1)
    lw   s8, 32(a1)
    lw   s9, 36(a1)
    lw   s10,40(a1)
    lw   s11,44(a1)
    lw   ra, 48(a1)
    lw   sp, 52(a1)
    ret                       # return into the resumed task (its saved ra)
