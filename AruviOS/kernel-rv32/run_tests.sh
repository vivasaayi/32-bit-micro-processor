#!/usr/bin/env bash
#
# AruviOS regression tests: boot the kernel in QEMU, drive the shell with a fixed
# command script, and assert the expected output for each feature. One boot,
# many checks. Exit non-zero if any check fails.
#
#   Usage: ./run_tests.sh
#
set -uo pipefail
cd "$(cd "$(dirname "$0")" && pwd)"

TARGET="riscv32-aruvios"
ELF="target/${TARGET}/release/aruvios-rv32"

echo "=== building kernel ==="
./build_rv32.sh build >/dev/null 2>&1 || { echo "BUILD FAILED"; exit 1; }

command -v qemu-system-riscv32 >/dev/null || { echo "qemu-system-riscv32 missing"; exit 1; }
GTIMEOUT=$(command -v gtimeout || command -v timeout)

# Command script fed to the shell. A leading newline primes past the boot-time
# RX FIFO flush (the first scripted byte is otherwise discarded).
SCRIPT='
sum 21 21
write greet hello world
append greet line two
dir
type greet
copy greet backup
del greet
type greet
nqueens
tree
sort
tasks
anim 1
about
'

OUT="$(printf '%s' "$SCRIPT" | "$GTIMEOUT" 20 \
    qemu-system-riscv32 -machine virt -cpu rv32 -m 128M -bios none \
    -serial stdio -display none -monitor none -kernel "$ELF" 2>/dev/null \
    | sed 's/\x1b\[[0-9;?]*[A-Za-z]//g')"   # strip ANSI escapes

pass=0; fail=0
check() { # <label> <needle>
    if printf '%s' "$OUT" | grep -qF -- "$2"; then
        printf '  PASS  %s\n' "$1"; pass=$((pass+1))
    else
        printf '  FAIL  %s  (missing: %q)\n' "$1" "$2"; fail=$((fail+1))
    fi
}

echo "=== checks ==="
check "boot banner"            "AruviX HobbyOS"
check "shell: sum"             "= 42"
check "fs: write"              "written"
check "fs: dir lists file"     "greet"
check "fs: type contents"      "hello world"
check "fs: copy"               "copied"
check "fs: del + gone"         "file not found: greet"
check "prog: nqueens result"   "N=8: 92"
check "prog: clean exit"       "[nqueens] exit 0"
check "prog: tree (malloc)"    "BST in-order (heap/malloc): 1 2 3 4 5 6 7 8 9"
check "prog: sort"             "after:  1 2 3 5 5 6 8 9"
check "tasks: round-robin"     "A B C A B C"
check "tasks: finished"        "all tasks finished"
check "gfx: box border"        "############"
check "gfx: circle glyphs"     "OOO"
check "about (fresh text)"     "RV32IM"

echo "-----------------------------------------------"
echo "AruviOS tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
