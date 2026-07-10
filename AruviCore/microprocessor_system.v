/**
 * 32-Bit Microprocessor System
 * 
 * Top-level module that integrates:
 * - 32-bit CPU core
 * - 32-bit memory controller  
 * - Memory management unit (MMU)
 * - I/O controllers
 * - Interrupt controller
 * 
 * Features:
 * - 4GB address space (32-bit addressing)
 * - 32-bit data path
 * - Harvard architecture support
 * - Memory-mapped I/O
 * - Interrupt handling
 */

module microprocessor_system (
    input wire clk,
    input wire rst_n,
    
    // External memory interface
    output wire [31:0] ext_addr,
    inout wire [31:0] ext_data,
    output wire ext_mem_read,
    output wire ext_mem_write,
    output wire ext_mem_enable,
    input wire ext_mem_ready,
    
    // I/O interface
    output wire [7:0] io_addr,
    inout wire [7:0] io_data,
    output wire io_read,
    output wire io_write,
    
    // Interrupt inputs
    input wire [7:0] external_interrupts,
    
    // Status outputs
    output wire system_halted,
    output wire [31:0] pc_out,
    
    // Debug outputs for testing
    output wire [31:0] debug_pc,
    output wire [31:0] debug_instruction,
    output wire [31:0] debug_reg_data,
    output wire [4:0] debug_reg_addr,
    output wire [31:0] debug_result,
    output wire debug_halted
);

    // Internal buses
    wire [31:0] cpu_addr_bus;
    wire [31:0] cpu_rdata;   // read data to CPU
    wire [31:0] cpu_wdata;   // write data from CPU (stores)
    wire cpu_mem_read, cpu_mem_write;
    wire cpu_mem_ready;
    
    // CPU signals
    wire cpu_halted;
    wire cpu_user_mode;
    wire [7:0] cpu_interrupt_req;
    wire cpu_interrupt_ack;
    wire [2:0] mem_op_width;
    
    // Memory controller signals
    wire [31:0] mem_addr;
    wire [31:0] mem_data_in, mem_data_out;
    wire mem_read_req, mem_write_req;
    wire mem_ready;
    wire mem_enable;
    
    // Internal memory: synchronous block RAM (infers FPGA EBR).
    // MEM_AWORDS words of 32 bits. 15 -> 32K words = 128 KB (fits ECP5-45F/85F).
    // The read is registered (1-cycle latency); the CPU adds a one-cycle wait
    // state per read (see cpu_mem_ready below).
    localparam integer MEM_AWORDS = 15;
    localparam integer MEM_BYTES  = (1 << (MEM_AWORDS + 2)); // 128 KB
    wire [31:0] ram_rdata;
    reg         internal_read_d; // read data valid one cycle after request

    // Status memory location for test results (legacy pass/fail convention)
    reg [31:0] status_register;

    // Memory address decoding
    wire accessing_internal_mem = (cpu_addr_bus < MEM_BYTES);
    wire accessing_external_mem = (cpu_addr_bus >= MEM_BYTES);
    wire accessing_status_reg   = (cpu_addr_bus == 32'h00002000); // Status at 0x2000
    wire internal_read          = cpu_mem_read && accessing_internal_mem;
    wire internal_write         = cpu_mem_write && accessing_internal_mem && !accessing_status_reg;

    // Store Logic for Byte/Halfword: replicate the store data across lanes and
    // produce a per-byte write enable (BRAM-friendly; no read-modify-write).
    wire [1:0] byte_offset = cpu_addr_bus[1:0];
    reg [3:0]  mem_be;
    reg [31:0] shifted_data;

    always @(*) begin
        shifted_data = cpu_wdata;
        mem_be = 4'b1111;

        case (mem_op_width)
            3'b000: begin // SB
                shifted_data = {4{cpu_wdata[7:0]}};
                case (byte_offset)
                    2'b00: mem_be = 4'b0001;
                    2'b01: mem_be = 4'b0010;
                    2'b10: mem_be = 4'b0100;
                    2'b11: mem_be = 4'b1000;
                endcase
            end
            3'b001: begin // SH
                shifted_data = {2{cpu_wdata[15:0]}};
                mem_be = byte_offset[1] ? 4'b1100 : 4'b0011;
            end
            default: begin // SW
                shifted_data = cpu_wdata;
                mem_be = 4'b1111;
            end
        endcase
    end

    // Instantiate CPU core
    cpu_core cpu_inst (
        .clk(clk),
        .rst_n(rst_n),
        .addr_bus(cpu_addr_bus),
        .data_in(cpu_rdata),
        .data_out(cpu_wdata),
        .mem_read(cpu_mem_read),
        .mem_write(cpu_mem_write),
        .mem_ready(cpu_mem_ready),
        .interrupt_req(cpu_interrupt_req),
        .interrupt_ack(cpu_interrupt_ack),
        .io_addr(io_addr),
        .io_data(io_data),
        .io_read(io_read),
        .io_write(io_write),
        .little_endian(1'b1),  // Configure as little-endian
        .halted(cpu_halted),
        .user_mode(cpu_user_mode),
        .mem_op_width(mem_op_width)
    );
    
    // Block-RAM instance (word-addressed). Byte/halfword writes use the mask.
    ram #(.AWORDS(MEM_AWORDS)) mem_inst (
        .clk   (clk),
        .addr  (cpu_addr_bus[MEM_AWORDS+1:2]),
        .we    (internal_write),
        .be    (mem_be),
        .wdata (shifted_data),
        .rdata (ram_rdata)
    );

    // Wait-state + status register.
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            internal_read_d <= 1'b0;
            status_register <= 32'h00000000;
        end else begin
            // Read data is valid the cycle after the read is requested.
            internal_read_d <= internal_read;
            if (accessing_status_reg && cpu_mem_write) begin
                status_register <= cpu_wdata;
`ifndef SYNTHESIS
                $display("DEBUG: Status register write: 0x%08x", cpu_wdata);
`endif
            end
        end
    end

    // Read data mux -> CPU. Single-driver (no tri-state): the write path is a
    // separate bus (cpu_wdata), so this is fully synthesizable.
    assign cpu_rdata = accessing_status_reg   ? status_register :
                       accessing_internal_mem ? ram_rdata :
                       accessing_external_mem ? ext_data : 32'h00000000;
    
    // External memory interface (unused on FPGA; drives the sim UART monitor).
    assign ext_addr = cpu_addr_bus;
    assign ext_data = (cpu_mem_write && accessing_external_mem) ? cpu_wdata : 32'hZZZZZZZZ;
    assign ext_mem_read = cpu_mem_read && accessing_external_mem;
    assign ext_mem_write = cpu_mem_write && accessing_external_mem;
    assign ext_mem_enable = accessing_external_mem;

    // Memory ready: external uses ext_mem_ready; internal reads take one wait
    // cycle (registered BRAM); internal writes and non-memory cycles are ready.
    assign cpu_mem_ready = accessing_external_mem ? ext_mem_ready :
                           internal_read          ? internal_read_d : 1'b1;

    // Interrupt handling (simplified)
    assign cpu_interrupt_req = external_interrupts;

    // Status outputs
    assign system_halted = cpu_halted;
    assign pc_out = cpu_addr_bus; // Simplified - should be actual PC

    // Debug outputs
    assign debug_pc = cpu_addr_bus;
    assign debug_instruction = ram_rdata;
    assign debug_reg_data = cpu_rdata;
    assign debug_reg_addr = 5'b00001; // R1 for result
    assign debug_result = status_register; // Output status register value
    assign debug_halted = cpu_halted;

    // Program contents come from the block RAM: on real hardware via ram's
    // INIT_FILE (baked into the bitstream); in simulation the testbench loads a
    // per-test hex image with $readmemh into mem_inst.mem.

endmodule
