#!/bin/bash
# Check that AruviCompiler emits standards-conformant RISC-V assembly:
# compile each C file with AruviCompiler, then assemble the output with the
# standard GNU assembler (and LLVM's llvm-mc if available). A file "conforms"
# when a third-party RISC-V assembler accepts AruviCompiler's output.
#
# Usage: tools/check_c_conformance.sh [dir_or_files...]   (default: sample_programs/compiler/c)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CC="$ROOT/AruviCompiler/ccompiler"
TMP="$ROOT/temp/cconf"; mkdir -p "$TMP"

if [ ! -x "$CC" ]; then echo "Building AruviCompiler..."; make -C "$ROOT/AruviCompiler" >/dev/null || exit 1; fi

LLVM_MC=""
command -v llvm-mc >/dev/null 2>&1 && LLVM_MC="llvm-mc"

inputs=()
if [ "$#" -eq 0 ]; then set -- "$ROOT/sample_programs/compiler/c"; fi
for a in "$@"; do
  if [ -d "$a" ]; then while IFS= read -r f; do inputs+=("$f"); done < <(find "$a" -name '*.c' | sort)
  else inputs+=("$a"); fi
done

pass=0; ccfail=0; asfail=0
for c in "${inputs[@]}"; do
  b="$(basename "$c" .c)"
  if ! "$CC" "$c" -o "$TMP/$b.s" >/dev/null 2>&1; then
    echo "  CC-FAIL   $b (AruviCompiler could not compile)"; ccfail=$((ccfail+1)); continue
  fi
  if ! riscv64-elf-as -march=rv32im -mabi=ilp32 "$TMP/$b.s" -o "$TMP/$b.o" 2>"$TMP/$b.gnu.err"; then
    echo "  GNU-FAIL  $b (GNU as rejected output)"; asfail=$((asfail+1)); continue
  fi
  if [ -n "$LLVM_MC" ]; then
    llvm-mc -triple=riscv32 -mattr=+m -filetype=obj "$TMP/$b.s" -o "$TMP/$b.ll.o" 2>"$TMP/$b.llvm.err" \
      || echo "  (note) llvm-mc rejected $b"
  fi
  pass=$((pass+1))
done

echo "-------------------------------------------------------------"
echo "Conformant (AruviCompiler -> GNU as OK): $pass"
echo "AruviCompiler front-end failures:        $ccfail"
echo "GNU assembler rejections:                $asfail"
[ -z "$LLVM_MC" ] && echo "(llvm-mc not found; install 'brew install llvm' for the LLVM check)"
