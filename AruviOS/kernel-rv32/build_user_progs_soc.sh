#!/bin/bash
# Build the baked-in DSA programs for the AruviX SoC target.
#
# The synth SoC has only 128 KB RAM, so programs are linked LOW (user-soc.ld @
# 0x1000) instead of QEMU's 0x80100000, and the heap bump-allocator base is moved
# to 0x4000 (in the 32 KB below the kernel) via AruviCompiler's --heap-base.
# Output: src/progs/soc/*.bin, baked into the aruvix-soc kernel by shell.rs.
#
#   Layout in the 128 KB RAM (aruvix-soc):
#     0x00001000  user program .text/.rodata/.data/.bss  (user-soc.ld)
#     0x00004000  user heap (malloc bump pointer)         (--heap-base)
#     0x00008000  kernel image + 16 KB stack              (linker-soc.ld)
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
ROOT="$(cd ../.. && pwd)"
CC="$ROOT/AruviCompiler/ccompiler"
LD_SCRIPT="$SCRIPT_DIR/user-soc.ld"
HEAP=0x4000
OUTDIR="$SCRIPT_DIR/src/progs/soc"
SRCDIR="$ROOT/AruviOS/user_utils/src"

mkdir -p "$OUTDIR"

build() {
    local name="$1"
    "$CC" "$SRCDIR/$name.c" -os --heap-base "$HEAP" -o "/tmp/soc_$name.s" >/dev/null
    riscv64-elf-as  -march=rv32im -mabi=ilp32 "/tmp/soc_$name.s" -o "/tmp/soc_$name.o"
    riscv64-elf-ld  -m elf32lriscv -T "$LD_SCRIPT" "/tmp/soc_$name.o" -o "/tmp/soc_$name.elf" 2>/dev/null
    riscv64-elf-objcopy -O binary "/tmp/soc_$name.elf" "$OUTDIR/$name.bin"
    echo "  $name.bin: $(wc -c < "$OUTDIR/$name.bin") bytes (load 0x1000, heap $HEAP)"
}

echo "=== Building SoC user programs -> $OUTDIR ==="
build nqueens
build sort
build tree
echo "=== done ==="
