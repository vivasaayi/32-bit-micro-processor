#!/bin/bash
# Assemble a program and emit a $readmemh image for the SoC block RAM.
# The CPU resets to 0x8000, so the words are placed at word index 0x2000 via a
# `@2000` directive (0x2000 words * 4 = byte 0x8000).
#
# Usage: fpga/gen_firmware.sh <program.s> <out.hex>
set -e
ASM="$1"; OUT="$2"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

riscv64-elf-as  -march=rv32im -mabi=ilp32 "$ASM" -o /tmp/aruvi_fw.o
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
