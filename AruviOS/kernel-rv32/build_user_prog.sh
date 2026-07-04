#!/bin/bash
# Compile a C program with AruviCompiler in AruviOS (-os) mode, link it at the OS
# load address, and emit a flat binary the kernel bakes in via include_bytes!.
#   Usage: build_user_prog.sh <prog.c> <out.bin>
set -e
SRC="$1"; OUT="$2"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CC="$ROOT/AruviCompiler/ccompiler"

"$CC" "$SRC" -os -o /tmp/os_prog.s >/dev/null
riscv64-elf-as -march=rv32im -mabi=ilp32 /tmp/os_prog.s -o /tmp/os_prog.o
riscv64-elf-ld -m elf32lriscv -T "$(dirname "$0")/user.ld" /tmp/os_prog.o -o /tmp/os_prog.elf
riscv64-elf-objcopy -O binary /tmp/os_prog.elf "$OUT"
echo "built $SRC -> $OUT ($(wc -c < "$OUT") bytes, load 0x80100000)"
