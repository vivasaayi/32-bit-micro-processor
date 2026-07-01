#!/usr/bin/env python3
"""
Generate portable, self-checking RV32IM assembly tests for the cross-check
matrix (GNU / LLVM / AruviAsm assemblers x QEMU / Aruvi Verilog core).

Portability rules (so the SAME source assembles under all three assemblers):
  * one instruction per line (AruviAsm does not split on ';')
  * numeric constants only (AruviAsm does not parse char literals like 'P')
  * only widely-supported mnemonics / pseudo-ops (li, mv, j, call, ret, bne, ...)

Each test computes an "actual" value in a0 and an "expected" value in a1,
then prints "PASS\\n" or "FAIL\\n" over the UART at 0x10000000 and halts with
ebreak (which both QEMU and the Aruvi core treat as program end).

Output: sample_programs/crosscheck/assembly/*.s
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "sample_programs", "crosscheck", "assembly"))

UART = "0x10000000"
MASK32 = (1 << 32) - 1


def sext32(v):
    v &= MASK32
    return v - (1 << 32) if v & (1 << 31) else v


def print_bytes(chars):
    """Emit lines that write the given byte values to the UART (t0 holds UART base)."""
    out = [f"    li   t0, {UART}"]
    for c in chars:
        out.append(f"    li   t1, {c}")
        out.append("    sb   t1, 0(t0)")
    return out


PASS_BYTES = [ord(c) for c in "PASS"] + [10]   # "PASS\n"
FAIL_BYTES = [ord(c) for c in "FAIL"] + [10]   # "FAIL\n"


def wrap(name, body_lines, data_words=0, stack=False):
    """Wrap a test body (which must leave actual in a0, expected in a1).

    If data_words > 0, a zero-initialised word buffer labelled `buf` is appended
    after the code; tests reach it position-independently with `la s0, buf`
    (auipc-based), so the scratch RAM is valid wherever the image is loaded
    (0x8000 on the Aruvi core, 0x80000000 on QEMU).

    If stack=True, sp is initialised to a program-relative stack top (`la sp,
    _stktop`) because sp is 0 at reset on both cores. NOTE: `la` is only
    position-independent under GNU/LLVM; AruviAsm resolves it against a fixed
    base, so la-based tests are expected to diverge in the AruviAsm columns.
    """
    lines = []
    lines.append(f"# {name}: self-checking RV32IM test")
    lines.append(".section .text")
    lines.append(".globl _start")
    lines.append("_start:")
    if stack:
        lines.append("    la   sp, _stktop")
    lines.extend("    " + l if not l.startswith((" ", "#")) else l for l in body_lines)
    lines.append("    bne  a0, a1, fail")
    lines.extend(print_bytes(PASS_BYTES))
    lines.append("    ebreak")
    lines.append("fail:")
    lines.extend(print_bytes(FAIL_BYTES))
    lines.append("    ebreak")
    for i in range(data_words):
        lines.append("buf:" if i == 0 else f"buf{i}:")
        lines.append("    .word 0")
    if stack:
        lines.append(".section .bss")
        lines.append("    .space 512")
        lines.append("_stktop:")
        lines.append("    .space 4")
    lines.append("")
    return "\n".join(lines)


def T(actual_setup, expected):
    """Helper: body that sets a1 = expected after user setup put actual in a0."""
    return actual_setup + [f"li   a1, {expected & MASK32}"]


tests = {}

# ---- immediate arithmetic / logic ----
tests["addi_basic"]     = T(["li a0, 40", "addi a0, a0, 2"], 42)
tests["addi_negative"]  = T(["li a0, 10", "addi a0, a0, -25"], sext32(-15))
tests["add_reg"]        = T(["li t2, 20", "li t3, 22", "add a0, t2, t3"], 42)
tests["sub_reg"]        = T(["li t2, 100", "li t3, 58", "sub a0, t2, t3"], 42)
tests["and_reg"]        = T(["li t2, 0xF0", "li t3, 0x3C", "and a0, t2, t3"], 0x30)
tests["or_reg"]         = T(["li t2, 0xF0", "li t3, 0x0C", "or  a0, t2, t3"], 0xFC)
tests["xor_reg"]        = T(["li t2, 0xFF", "li t3, 0x0F", "xor a0, t2, t3"], 0xF0)
tests["andi_imm"]       = T(["li a0, 0xABCD", "andi a0, a0, 0xFF"], 0xCD)
tests["ori_imm"]        = T(["li a0, 0x10", "ori a0, a0, 0x01"], 0x11)
tests["xori_imm"]       = T(["li a0, 0xFF", "xori a0, a0, 0x0F"], 0xF0)
tests["slli_shift"]     = T(["li a0, 1", "slli a0, a0, 4"], 16)
tests["srli_shift"]     = T(["li a0, 0x80", "srli a0, a0, 3"], 0x10)
tests["srai_shift"]     = T(["li a0, -16", "srai a0, a0, 2"], sext32(-4))
tests["slti_signed"]    = T(["li a0, -1", "slti a0, a0, 0"], 1)
tests["sltiu_unsigned"] = T(["li a0, -1", "sltiu a0, a0, 1"], 0)
tests["lui_upper"]      = T(["lui a0, 0x12345", "srli a0, a0, 12"], 0x12345)

# ---- register shifts / compares ----
tests["sll_reg"]        = T(["li t2, 1", "li t3, 10", "sll a0, t2, t3"], 1024)
tests["srl_reg"]        = T(["li t2, 0x1000", "li t3, 8", "srl a0, t2, t3"], 0x10)
tests["sra_reg"]        = T(["li t2, -256", "li t3, 4", "sra a0, t2, t3"], sext32(-16))
tests["slt_signed"]     = T(["li t2, -5", "li t3, 3", "slt a0, t2, t3"], 1)
tests["sltu_unsigned"]  = T(["li t2, 5", "li t3, 3", "sltu a0, t2, t3"], 0)

# ---- branches (esp. signed vs unsigned, the fixed bug) ----
tests["beq_taken"]      = ["li a0, 0", "li a1, 0", "li t2, 7", "li t3, 7", "beq t2, t3, beq_ok",
                           "li a0, 1", "j beq_done", "beq_ok:", "li a0, 0", "beq_done:"]  # a0 stays 0 if taken
tests["bne_taken"]      = ["li a1, 0", "li t2, 1", "li t3, 2", "bne t2, t3, bne_ok",
                           "li a0, 1", "j bne_done", "bne_ok:", "li a0, 0", "bne_done:"]
tests["blt_signed_neg"] = ["li a1, 0", "li t2, -1", "li t3, 1", "blt t2, t3, blt_ok",
                           "li a0, 1", "j blt_done", "blt_ok:", "li a0, 0", "blt_done:"]
tests["bge_signed"]     = ["li a1, 0", "li t2, -5", "li t3, -10", "bge t2, t3, bge_ok",
                           "li a0, 1", "j bge_done", "bge_ok:", "li a0, 0", "bge_done:"]
tests["bltu_unsigned"]  = ["li a1, 0", "li t2, 1", "li t3, -1", "bltu t2, t3, bltu_ok",
                           "li a0, 1", "j bltu_done", "bltu_ok:", "li a0, 0", "bltu_done:"]
tests["bgeu_unsigned"]  = ["li a1, 0", "li t2, -1", "li t3, 1", "bgeu t2, t3, bgeu_ok",
                           "li a0, 1", "j bgeu_done", "bgeu_ok:", "li a0, 0", "bgeu_done:"]

# ---- loads / stores (sign & zero extension) into a program-relative buffer ----
def mem_test(store, load, value, expected):
    return ["la s0, buf", f"li t2, {value & MASK32}", f"{store} t2, 0(s0)",
            f"{load} a0, 0(s0)", f"li a1, {expected & MASK32}"]

tests["sw_lw"]   = mem_test("sw", "lw", 0x12345678, 0x12345678)
tests["sh_lh"]   = mem_test("sh", "lh", 0x0000FF80, sext32(0xFFFFFF80))  # sign-extended half
tests["sh_lhu"]  = mem_test("sh", "lhu", 0x0000FF80, 0x0000FF80)          # zero-extended half
tests["sb_lb"]   = mem_test("sb", "lb", 0x00000090, sext32(0xFFFFFF90))   # sign-extended byte
tests["sb_lbu"]  = mem_test("sb", "lbu", 0x00000090, 0x00000090)          # zero-extended byte

# ---- RV32M multiply / divide ----
tests["mul_basic"]   = T(["li t2, 6", "li t3, 7", "mul a0, t2, t3"], 42)
tests["mul_neg"]     = T(["li t2, -6", "li t3, 7", "mul a0, t2, t3"], sext32(-42))
tests["mulh_signed"] = T(["li t2, -1", "li t3, -1", "mulh a0, t2, t3"], 0)   # (-1*-1)>>32 = 0
tests["mulhu"]       = T(["li t2, -1", "li t3, -1", "mulhu a0, t2, t3"], sext32(0xFFFFFFFE))
tests["div_basic"]   = T(["li t2, 84", "li t3, 2", "div a0, t2, t3"], 42)
tests["div_neg"]     = T(["li t2, -84", "li t3, 2", "div a0, t2, t3"], sext32(-42))
tests["divu_basic"]  = T(["li t2, 100", "li t3, 3", "divu a0, t2, t3"], 33)
tests["rem_basic"]   = T(["li t2, 100", "li t3, 7", "rem a0, t2, t3"], 2)
tests["remu_basic"]  = T(["li t2, 100", "li t3, 7", "remu a0, t2, t3"], 2)
tests["div_by_zero"] = T(["li t2, 42", "li t3, 0", "div a0, t2, t3"], sext32(-1))  # spec: -1
tests["rem_by_zero"] = T(["li t2, 42", "li t3, 0", "rem a0, t2, t3"], 42)          # spec: dividend

# ---- jumps / calls / recursion ----
tests["jal_call"] = ["li a0, 5", "call sq", "li a1, 25", "j after_sq",
                     "sq:", "mul a0, a0, a0", "ret", "after_sq:"]
tests["nested_call"] = ["li a0, 3", "call f", "li a1, 12", "j after_f",
                        "f:", "addi sp, sp, -16", "sw ra, 0(sp)", "call g", "addi a0, a0, 2",
                        "lw ra, 0(sp)", "addi sp, sp, 16", "ret",
                        "g:", "slli a0, a0, 1", "addi a0, a0, 4", "ret", "after_f:"]
# sum 1..10 = 55 via loop
tests["loop_sum"] = ["li a0, 0", "li t2, 1", "loop:", "add a0, a0, t2", "addi t2, t2, 1",
                     "li t3, 11", "blt t2, t3, loop", "li a1, 55"]
# factorial(5) = 120 recursive
tests["factorial"] = ["li a0, 5", "call fact", "li a1, 120", "j after_fact",
                      "fact:", "li t0, 2", "blt a0, t0, fact_base", "addi sp, sp, -16",
                      "sw ra, 0(sp)", "sw a0, 4(sp)", "addi a0, a0, -1", "call fact",
                      "lw t1, 4(sp)", "mul a0, a0, t1", "lw ra, 0(sp)", "addi sp, sp, 16",
                      "ret", "fact_base:", "li a0, 1", "ret", "after_fact:"]

# tests that need a program-relative scratch buffer
MEM_TESTS = {"sw_lw", "sh_lh", "sh_lhu", "sb_lb", "sb_lbu"}
# tests that use the stack (need sp initialised)
STACK_TESTS = {"nested_call", "factorial"}

os.makedirs(OUT, exist_ok=True)
for name, body in sorted(tests.items()):
    path = os.path.join(OUT, f"{name}.s")
    with open(path, "w") as f:
        f.write(wrap(name, body,
                     data_words=1 if name in MEM_TESTS else 0,
                     stack=name in STACK_TESTS))
print(f"Generated {len(tests)} tests in {OUT}")
