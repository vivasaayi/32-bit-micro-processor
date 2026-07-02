// AruviX SoC — synthesizable top for FPGA (ULX3S / ECP5).
//
// Integrates the RV32IM core with block RAM, a GPIO/LED register and a UART
// transmitter, using a simple memory-mapped bus. No tri-state buses, no external
// memory bus — everything the core needs is on-chip, so this maps cleanly to the
// FPGA fabric.
//
// Memory map:
//   0x00000000 .. 0x0001FFFF   128 KB block RAM (code + data + stack); entry 0x8000
//   0x10000000                 UART TX  (store a byte -> serial out)
//   0x10001000                 GPIO     (store -> LED register; load -> readback)
//
// Firmware is baked into the block RAM via FIRMWARE (a hex image); leave it empty
// to load a program from a testbench instead.

`default_nettype none

module aruvix_soc #(
    parameter integer CLK_HZ   = 25_000_000,
    parameter integer BAUD     = 115200,
    parameter         FIRMWARE = ""
) (
    input  wire       clk,
    input  wire       rst_n_btn,  // active-low reset button (optional)
    output wire [7:0] led,
    output wire       uart_tx_pin
);
    // CPU halt (ebreak) — internal only; the testbench reads it hierarchically
    // (dut.cpu_i.halted / dut.halted). Not a pin on hardware.
    wire halted;
    localparam integer MEM_AWORDS = 15;                    // 32K words = 128 KB
    localparam integer MEM_BYTES  = (1 << (MEM_AWORDS + 2));

    // ---- clock divider: the single-cycle RV32M divide makes the core's critical
    // path too long for 25 MHz (~5 MHz max), so run the whole SoC on clk/8
    // (~3.125 MHz from the 25 MHz oscillator). Plenty for a blink/UART, and it
    // meets timing with margin. (A pipelined divider would let it run faster.)
    localparam integer CORE_HZ = CLK_HZ / 8;
    reg [2:0] cdiv = 3'd0;
    always @(posedge clk) cdiv <= cdiv + 3'd1;
    // `keep` preserves the net name so the .lpf can constrain its frequency
    // (nextpnr does not auto-derive a /8 counter clock; it assumes source/2).
    (* keep *) wire core_clk;
    assign core_clk = cdiv[2];

    // ---- power-on reset (holds reset a while after config), AND'd with button.
    reg [7:0] por = 8'd0;
    always @(posedge clk) if (por != 8'hFF) por <= por + 8'd1;
    wire rst_n = (por == 8'hFF) & rst_n_btn;

    // ---- CPU bus
    wire [31:0] cpu_addr, cpu_rdata, cpu_wdata;
    wire        cpu_mem_read, cpu_mem_write, cpu_mem_ready;
    wire [2:0]  mem_op_width;

    // ---- address decode
    wire sel_ram  = (cpu_addr < MEM_BYTES);
    wire sel_uart = (cpu_addr == 32'h10000000);
    wire sel_gpio = (cpu_addr == 32'h10001000);

    wire ram_read  = cpu_mem_read  && sel_ram;
    wire ram_write = cpu_mem_write && sel_ram;

    // ---- one-cycle wait state for registered BRAM reads
    reg ram_read_d;
    always @(posedge core_clk or negedge rst_n)
        if (!rst_n) ram_read_d <= 1'b0; else ram_read_d <= ram_read;
    assign cpu_mem_ready = ram_read ? ram_read_d : 1'b1;

    // ---- store byte lanes (replicate + per-byte enable)
    wire [1:0] boff = cpu_addr[1:0];
    reg  [3:0]  be;
    reg  [31:0] wdata_lanes;
    always @(*) begin
        wdata_lanes = cpu_wdata;
        be = 4'b1111;
        case (mem_op_width)
            3'b000: begin // SB
                wdata_lanes = {4{cpu_wdata[7:0]}};
                case (boff)
                    2'b00: be = 4'b0001; 2'b01: be = 4'b0010;
                    2'b10: be = 4'b0100; 2'b11: be = 4'b1000;
                endcase
            end
            3'b001: begin // SH
                wdata_lanes = {2{cpu_wdata[15:0]}};
                be = boff[1] ? 4'b1100 : 4'b0011;
            end
            default: begin wdata_lanes = cpu_wdata; be = 4'b1111; end
        endcase
    end

    // ---- block RAM
    wire [31:0] ram_rdata;
    ram #(.AWORDS(MEM_AWORDS), .INIT_FILE(FIRMWARE)) ram_i (
        .clk   (core_clk),
        .addr  (cpu_addr[MEM_AWORDS+1:2]),
        .we    (ram_write),
        .be    (be),
        .wdata (wdata_lanes),
        .rdata (ram_rdata)
    );

    // ---- GPIO / LED
    wire [31:0] gpio_rdata;
    gpio #(.WIDTH(8)) gpio_i (
        .clk(core_clk), .rst_n(rst_n),
        .we(cpu_mem_write && sel_gpio),
        .wdata(cpu_wdata), .rdata(gpio_rdata),
        .gpio_out(led)
    );

    // ---- UART TX. A load from the UART address returns {31'b0, busy} so
    // software can poll before writing the next byte (hardware flow control).
    wire uart_busy;
    uart_tx #(.CLK_HZ(CORE_HZ), .BAUD(BAUD)) uart_i (
        .clk(core_clk), .rst_n(rst_n),
        .we(cpu_mem_write && sel_uart),
        .wdata(cpu_wdata[7:0]),
        .busy(uart_busy), .tx(uart_tx_pin)
    );

    // ---- read mux back to CPU (single driver)
    assign cpu_rdata = sel_uart ? {31'b0, uart_busy} :
                       sel_gpio ? gpio_rdata :
                       sel_ram  ? ram_rdata  : 32'h00000000;

    // ---- CPU
    cpu_core cpu_i (
        .clk(core_clk), .rst_n(rst_n),
        .addr_bus(cpu_addr),
        .data_in(cpu_rdata),
        .data_out(cpu_wdata),
        .mem_read(cpu_mem_read),
        .mem_write(cpu_mem_write),
        .mem_ready(cpu_mem_ready),
        .interrupt_req(8'h00),
        .interrupt_ack(),
        .io_addr(), .io_data(), .io_read(), .io_write(),
        .little_endian(1'b1),
        .halted(halted), .user_mode(), .mem_op_width(mem_op_width)
    );
endmodule

`default_nettype wire
