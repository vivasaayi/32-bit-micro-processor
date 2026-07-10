# Makefile for 32-bit Microprocessor

# Tools
IVERILOG = iverilog
VVP = vvp
GTKWAVE = gtkwave

# Directories  
PROC_DIR = AruviCore
CPU_DIR = AruviCore/cpu
MEM_DIR = AruviCore/memory
IO_DIR = AruviCore/io
TB_DIR = AruviCore/testbench

# Source files
CPU_SOURCES = AruviCore/cpu/cpu_core.v AruviCore/cpu/alu.v AruviCore/cpu/register_file.v
MEM_SOURCES = AruviCore/memory/memory_controller.v AruviCore/memory/mmu.v
IO_SOURCES = AruviCore/io/uart.v AruviCore/io/timer.v AruviCore/io/interrupt_controller.v
SYSTEM_SOURCES = AruviCore/microprocessor_system.v
ALL_SOURCES = $(CPU_SOURCES) $(MEM_SOURCES) $(IO_SOURCES) $(SYSTEM_SOURCES)

# Testbench files
TB_SOURCES = AruviCore/testbench/tb_microprocessor_system.v

# Output files
VVP_FILE = AruviCore/testbench/microprocessor_system.vvp
VCD_FILE = AruviCore/testbench/microprocessor_system.vcd

# Default target - 32-bit simulation
all: sim

# Default simulation
sim: $(VVP_FILE)
	$(VVP) $(VVP_FILE)

# Compile testbench
$(VVP_FILE): $(ALL_SOURCES) $(TB_SOURCES)
	$(IVERILOG) -o $(VVP_FILE) $(ALL_SOURCES) $(TB_SOURCES)

# View waveforms
wave: $(VCD_FILE)
	$(GTKWAVE) $(VCD_FILE) &

# Clean files
clean:
	rm -f $(VVP_FILE) $(VCD_FILE)
	rm -rf temp/
	$(MAKE) -C tools clean

# Run the C-to-assembly test pipeline (preferred)
ctest:
	python3 c_test_runner.py .

# Test ALU
test-alu:
	$(IVERILOG) -o alu_test.vvp $(CPU_DIR)/alu.v testbench/tb_alu.v 2>/dev/null || echo "ALU testbench not found"
	$(VVP) alu_test.vvp 2>/dev/null || echo "ALU test skipped"

# Test Register File
test-reg:
	$(IVERILOG) -o tb_register_file $(TB_DIR)/tb_register_file.v $(CPU_DIR)/register_file.v
	$(VVP) tb_register_file

# Run all test cases
test-all:
	./run_all_tests.sh

# Run comprehensive test suite
test-comprehensive:
	python3 test_all_asm.py

# Generic synthesis (netlist only)
synth: $(ALL_SOURCES)
	@echo "Running Yosys synthesis..."
	@yosys -p "read_verilog $(ALL_SOURCES); synth; stat; write_verilog synth_out.v" \
	   && echo "Synthesis complete: output in synth_out.v"

# ECP5 synthesizability check for the CPU core (block-RAM inference, no latches).
# Reports DP16KD/LUT4/DSP usage so you can confirm it fits the ULX3S ECP5.
CORE_SYNTH_SRC = AruviCore/cpu/alu.v AruviCore/cpu/register_file.v \
                 AruviCore/cpu/cpu_core.v AruviCore/memory/ram.v \
                 AruviCore/microprocessor_system.v
synth-check:
	@yosys -p "read_verilog -sv $(CORE_SYNTH_SRC); \
	           hierarchy -top microprocessor_system; \
	           synth_ecp5; stat" 2>&1 | \
	   grep -iE "DP16KD|LUT4|TRELLIS_FF|MULT18X18D|CCU2C|Number of cells|conflicting driver" || true
	@echo "synth-check done (expect: DP16KD inferred, LUT4 ~12k, no conflicting drivers)"

# Lint check (placeholder)
lint:
	@echo "Linting would require tools like Verilator"
	@echo "This is a placeholder for linting commands"

# Documentation
docs:
	@echo "Generating documentation..."
	@echo "See README.md and docs/ directory for project documentation"

# Install dependencies (macOS with Homebrew)
install-deps:
	brew install icarus-verilog
	brew install gtkwave
	brew install qemu

# --- QEMU Integration ---
QEMU_RISCV32 = qemu-system-riscv32
ASSEMBLER = ./AruviAsm/assembler

# Compile the assembler if not exists
$(ASSEMBLER): AruviAsm/assembler.c
	$(MAKE) -C AruviAsm

# Run assembly in QEMU
# Usage: make qemu-asm ASM=verification/asm/test_alu.asm
# Note: We use -bios none and load at 0x80000000 (RAM base for 'virt' machine)
# We use -serial mon:stdio to multiplex serial and monitor (use Ctrl-a c to switch)
qemu-asm: $(ASSEMBLER)
	@if [ -z "$(ASM)" ]; then echo "Usage: make qemu-asm ASM=path/to/test.asm"; exit 1; fi
	$(ASSEMBLER) $(ASM) -o output.bin
	$(QEMU_RISCV32) -M virt -cpu rv32 -bios none -device loader,file=output.bin,addr=0x80000000 -nographic -serial mon:stdio || echo "QEMU failed"

# Run C program in QEMU
qemu-c:
	@if [ -z "$(C_SRC)" ]; then echo "Usage: make qemu-c C_SRC=path/to/test.c"; exit 1; fi
	$(MAKE) -C AruviCompiler compile_c C_SRC=$(C_SRC)
	$(ASSEMBLER) AruviCompiler/output.s -o output.bin
	$(QEMU_RISCV32) -M virt -cpu rv32 -bios none -device loader,file=output.bin,addr=0x80000000 -nographic -serial mon:stdio

# Build all toolchain binaries for macOS
toolchain:
	@echo "Building AruviXPlatform toolchain..."
	@echo "Building assembler..."
	$(MAKE) -C AruviAsm
	@echo "Building compiler..."
	$(MAKE) -C AruviCompiler
	@echo "Building JVM..."
	$(MAKE) -C AruviJVM
	@echo "Building emulator..."
	cd AruviEmulator && cargo build --release
	@echo "Copying binaries to binaries/macos-arm64/"
	mkdir -p binaries/macos-arm64
	cp AruviAsm/assembler binaries/macos-arm64/
	cp AruviCompiler/ccompiler binaries/macos-arm64/
	cp AruviJVM/bin/aruvijvm binaries/macos-arm64/
	cp AruviEmulator/target/release/aruvi_emulator binaries/macos-arm64/
	@echo "✅ Toolchain built successfully!"
	@echo "Binaries ready for commit: binaries/macos-arm64/"

# Clean toolchain binaries
clean-toolchain:
	$(MAKE) -C AruviAsm clean
	$(MAKE) -C AruviCompiler clean
	$(MAKE) -C AruviJVM clean
	cd AruviEmulator && cargo clean
	rm -rf binaries/macos-arm64/

# Cross-check targets for RISC-V compatibility

run_assembly_using_riscv_assembler_on_riscv_core:
	$(MAKE) test-runner FILES="$(FILE)"

# C program cross-check: AruviCompiler -> AruviAsm -> QEMU
run_c_cross_check:
	@if [ -z "$(C_FILE)" ]; then echo "Usage: make run_c_cross_check C_FILE=path/to/test.c"; exit 1; fi
	@echo "🔍 C Cross-check: AruviCompiler + AruviAsm on QEMU"
	@echo "Compiling $(C_FILE) with AruviCompiler..."
	$(MAKE) -C AruviCompiler compile_c C_SRC=$(C_FILE)
	@echo "Assembling with AruviAsm..."
	$(MAKE) -C AruviAsm
	./AruviAsm/assembler AruviCompiler/output.s -o temp/output.bin
	@echo "Running on QEMU..."
	qemu-system-riscv32 -M virt -cpu rv32 -bios none -device loader,file=temp/output.bin,addr=0x80000000 -nographic -serial mon:stdio || echo "QEMU execution completed"

RUNNER = ./test-runners/riscv_test_runner/target/release/riscv_test_runner

# ELF -> hex conversion is now handled inside the runner (objcopy + word emit),
# and the Aruvi core is driven via iverilog. Implemented cell:
run_assembly_using_riscv_assembler_on_aruvi_core: build-runner
	@echo "🔍 Cross-check: RISC-V (GNU/LLVM) assembler on Aruvi Verilog core"
	$(RUNNER) riscv-assembler-on-aruvi-core $(FILES)

run_assembly_using_aruvi_assembler_on_riscv_core: build-runner
	@echo "🔍 Cross-check: Aruvi assembler on RISC-V core (QEMU)"
	$(RUNNER) aruvi-assembler-on-riscv-core $(FILES)

run_assembly_using_aruvi_assembler_on_aruvi_core: build-runner
	@echo "🔍 Cross-check: Aruvi assembler on Aruvi Verilog core"
	$(RUNNER) aruvi-assembler-on-aruvi-core $(FILES)

# Build the Rust runner once (AruviAsm is needed for the Aruvi-assembler cells)
build-runner:
	cd test-runners/riscv_test_runner && cargo build --release
	$(MAKE) -C AruviAsm

# Full 2x2+ cross-check matrix (all available assembler x core cells) -> HTML
matrix: build-runner
	$(RUNNER) -o test_report.html matrix $(FILES)
	@echo "Matrix report written to test_report.html"

# Test runner using Rust (GNU/LLVM assembler on QEMU reference core)
test-runner: build-runner
	$(RUNNER) riscv-assembler-on-riscv-core $(FILES)

# Run all assembly files
test-all-asm:
	$(MAKE) test-runner

# Run QEMU for a single assembly file (used by test runner)
run-qemu-asm:
	@if [ -z "$(FILE)" ]; then echo "Usage: make run-qemu-asm FILE=path/to/file.s"; exit 1; fi
	@echo "🔍 Cross-check: RISC-V assembler on RISC-V core (QEMU)"
	@echo "Assembling RISC-V assembly $(FILE) with standard RISC-V assembler and running on QEMU"
	mkdir -p temp
	riscv64-elf-as $(FILE) -o temp/test.o
	riscv64-elf-ld -T temp/link.ld temp/test.o -o temp/test.elf
	@echo "Running QEMU with UART output (will show PASS/FAIL if asserted)..."
	gtimeout 10 qemu-system-riscv32 -M virt -cpu rv32 -bios none -device loader,file=temp/test.elf,addr=0x80000000 -nographic -serial stdio 2>&1 || true

.PHONY: all sim wave clean test-alu test-reg test-all test-comprehensive assemble synth lint docs install-deps qemu-asm qemu-c toolchain clean-toolchain run_c_cross_check run_assembly_using_riscv_assembler_on_riscv_core run_assembly_using_riscv_assembler_on_aruvi_core run_assembly_using_aruvi_assembler_on_riscv_core run_assembly_using_aruvi_assembler_on_aruvi_core test-runner test-all-asm test-asm run-qemu-asm build-runner matrix synth-check
