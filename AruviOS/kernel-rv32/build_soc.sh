#!/usr/bin/env bash
#
# Build AruviOS for the synthesizable AruviX SoC (fpga/aruvix_soc.v) and emit a
# $readmemh image for its 128 KB block RAM.
#
# The SoC core resets to 0x8000 and the RAM is loaded at word index 0x2000
# (= byte 0x8000) via a `@2000` directive — identical to fpga/gen_firmware.sh,
# so the OS drops into the exact same silicon path as the hand-written firmware.
#
# Usage: ./build_soc.sh [out.hex]     (default: ../../fpga/aruvios.hex)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

TARGET="riscv32-aruvios"
ELF="target/${TARGET}/release/aruvios-rv32"
OUT="${1:-$SCRIPT_DIR/../../fpga/aruvios.hex}"

echo "=== Building AruviOS for the AruviX SoC (feature: aruvix-soc) ==="
cargo +nightly build \
    --release \
    --no-default-features \
    --features aruvix-soc \
    -Z build-std=core \
    -Z build-std-features=compiler-builtins-mem \
    -Z json-target-spec

# Flatten to a raw binary (PROGBITS from 0x8000 up; .bss is zeroed by boot.S).
rust-objcopy -O binary "$ELF" /tmp/aruvios_soc.bin

# Emit the @2000 hex image (little-endian words), same format as gen_firmware.sh.
python3 - "$OUT" <<'PY'
import struct, sys
data = open('/tmp/aruvios_soc.bin', 'rb').read()
data += b'\x00' * ((-len(data)) % 4)
with open(sys.argv[1], 'w') as f:
    f.write('@2000\n')  # entry 0x8000 -> word index 0x2000
    for i in range(0, len(data), 4):
        f.write('%08x\n' % struct.unpack('<I', data[i:i+4])[0])
PY

WORDS=$(( $(wc -l < "$OUT") - 1 ))
echo "=== firmware: $ELF -> $OUT (${WORDS} words / $((WORDS*4)) bytes at 0x8000) ==="
echo "    RAM budget: 96 KB usable (0x8000..0x20000); stack top at _stack_top."
