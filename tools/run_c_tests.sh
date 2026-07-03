#!/bin/bash
# Compile each self-checking C test with AruviCompiler, assemble it with BOTH
# AruviAsm and the GNU assembler, run each on the Aruvi Verilog core, and check
# for "PASS". Proves AruviCompiler codegen is correct and consumable by standard
# tooling.
#
# Usage: tools/run_c_tests.sh [dir]   (default: sample_programs/crosscheck/c)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
DIR="${1:-sample_programs/crosscheck/c}"
CC="AruviCompiler/ccompiler"
AS="AruviAsm/assembler"
SIM="temp/aruvi_c_sim.vvp"

[ -x "$CC" ] || make -C AruviCompiler >/dev/null 2>&1
[ -x "$AS" ] || make -C AruviAsm >/dev/null 2>&1

# Build the Aruvi core simulation once.
mkdir -p temp
iverilog -g2012 -o "$SIM" -s tb_microprocessor_system \
    AruviCore/testbench/tb_microprocessor_system.v AruviCore/microprocessor_system.v \
    AruviCore/cpu/*.v AruviCore/memory/*.v AruviCore/io/*.v 2>/dev/null || {
        echo "iverilog build failed"; exit 1; }

run_core() { # $1 = hex file -> echoes captured UART
    # Raise the core's cycle budget so long-running recursive/backtracking
    # programs (e.g. N-Queens) can finish before the testbench times out.
    gtimeout 90 vvp "$SIM" +hexfile="$1" +uartfile=temp/c_uart.txt \
        +max_cycles=20000000 >/dev/null 2>&1 || true
    cat temp/c_uart.txt 2>/dev/null
}
elf_to_hex() { riscv64-elf-objcopy -O binary "$1" temp/c.bin
    python3 -c "import struct;d=open('temp/c.bin','rb').read();d+=b'\x00'*((-len(d))%4);open('$2','w').write(''.join('%08x\n'%struct.unpack('<I',d[i:i+4])[0] for i in range(0,len(d),4)))"; }

pass=0; fail=0
for c in "$DIR"/*.c; do
    b="$(basename "$c" .c)"
    if ! "$CC" "$c" -o temp/$b.s >/dev/null 2>&1; then
        printf "  %-16s CC-FAIL\n" "$b"; fail=$((fail+1)); continue
    fi
    # AruviAsm -> core
    "$AS" temp/$b.s -o temp/$b.aa.hex >/dev/null 2>&1
    aa="$(run_core temp/$b.aa.hex | grep -o PASS | head -1)"
    # GNU -> core
    g="-"
    if riscv64-elf-as -march=rv32im -mabi=ilp32 temp/$b.s -o temp/$b.o 2>/dev/null \
       && riscv64-elf-ld -m elf32lriscv -T temp/link_aruvi.ld temp/$b.o -o temp/$b.elf 2>/dev/null; then
        elf_to_hex temp/$b.elf temp/$b.gnu.hex
        g="$(run_core temp/$b.gnu.hex | grep -o PASS | head -1)"
    fi
    if [ "$aa" = PASS ] && [ "$g" = PASS ]; then
        printf "  %-16s PASS (AruviAsm + GNU)\n" "$b"; pass=$((pass+1))
    else
        printf "  %-16s FAIL (AruviAsm=%s GNU=%s)\n" "$b" "${aa:-FAIL}" "${g:-FAIL}"; fail=$((fail+1))
    fi
done
echo "-----------------------------------------------"
echo "C tests: $pass passed, $fail failed"
