#!/bin/bash
# Build a $readmemh image for the SoC block RAM from an assembly OR C program.
# A .c input is first compiled with AruviCompiler; the resulting (or given)
# assembly is then assembled+linked with the GNU toolchain. The CPU resets to
# 0x8000, so the words are placed at word index 0x2000 via a `@2000` directive
# (0x2000 words * 4 = byte 0x8000).
#
# Usage: fpga/gen_firmware.sh <program.s|program.c> <out.hex>
set -e
SRC="$1"; OUT="$2"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# A C program is compiled to assembly with AruviCompiler first, proving the whole
# home-grown compiler -> firmware -> silicon path.
if [[ "$SRC" == *.c ]]; then
    "$ROOT/AruviCompiler/ccompiler" "$SRC" -o /tmp/aruvi_fw.s >/dev/null
    ASM=/tmp/aruvi_fw.s
else
    ASM="$SRC"
fi

riscv64-elf-as  -march=rv32im_zicsr -mabi=ilp32 "$ASM" -o /tmp/aruvi_fw.o
riscv64-elf-ld  -m elf32lriscv -T "$ROOT/temp/link_aruvi.ld" /tmp/aruvi_fw.o -o /tmp/aruvi_fw.elf
riscv64-elf-objcopy -O binary /tmp/aruvi_fw.elf /tmp/aruvi_fw.bin

python3 - "$OUT" <<'PY'
import struct, sys
data = open('/tmp/aruvi_fw.bin', 'rb').read()
data += b'\x00' * ((-len(data)) % 4)
with open(sys.argv[1], 'w') as f:
    f.write('@2000\n')  # entry 0x8000 -> word index 0x2000
    for i in range(0, len(data), 4):
        f.write('%08x\n' % struct.unpack('<I', data[i:i+4])[0])
PY
echo "firmware: $ASM -> $OUT ($(($(wc -l < "$OUT") - 1)) words at 0x8000)"
