// AruviX SoC — synthesizable top for FPGA (ULX3S / ECP5).
//
// Integrates the RV32IM core with block RAM, a GPIO/LED register and a UART
// transmitter, using a simple memory-mapped bus. No tri-state buses, no external
// memory bus — everything the core needs is on-chip, so this maps cleanly to the
// FPGA fabric.
//
// Memory map:
//   0x00000000 .. 0x0001FFFF   128 KB block RAM (code + data + stack); entry 0x8000
//   0x10000000                 UART TX  (store a byte -> serial out; load -> {31'b0, busy})
//   0x10000004                 UART RX  (load -> {23'b0, valid, byte}; the read consumes it)
//   0x10001000                 GPIO     (store -> LED register; load -> readback)
//   0x10002000 .. 0x1000200C   Machine timer: mtime[lo,hi], mtimecmp[lo,hi]
//                              (RISC-V mtime/mtimecmp; raises core IRQ 0)
//   0x10003000                 SPI master CTRL/STATUS (bit0: write=CS assert, read=busy)
//   0x10003004                 SPI master DATA (write byte -> transfer; read -> rx byte)
//   0x10004000 .. 0x100052BF   Text VRAM: byte per cell (row*80+col), drives HDMI/DVI video
//   0x10006000                 PS/2 keyboard (load -> {valid, scancode}; the read consumes it)
//   0x10007000                 Text video hardware-scroll row (store -> displayed top line)
//
// Firmware is baked into the block RAM via FIRMWARE (a hex image); leave it empty
// to load a program from a testbench instead.

`default_nettype none

module aruvix_soc #(
    parameter integer CLK_HZ    = 25_000_000,
    parameter integer BAUD      = 115200,
    parameter         FIRMWARE  = "",
    parameter         FONT_FILE = ""      // text-VRAM font ROM ($readmemh image)
) (
    input  wire       clk,
    input  wire       rst_n_btn,   // active-low reset button (optional)
    input  wire       uart_rx_pin, // serial in from host (idles high)
    input  wire       ps2_clk_pin, // PS/2 keyboard clock (idles high)
    input  wire       ps2_dat_pin, // PS/2 keyboard data  (idles high)
    output wire [7:0] led,
    output wire       uart_tx_pin,
    // SPI master (NOR flash / SD-in-SPI). Unused pins may be left unconnected.
    output wire       spi_sclk,
    output wire       spi_mosi,
    input  wire       spi_miso,
    output wire       spi_cs_n,
    // Raw video out (drives the TMDS/HDMI stage on the board top). The pixel
    // clock is the top `clk` (25 MHz -> 640x480@60); the core runs on clk/8.
    output wire       vid_de,
    output wire       vid_hsync,
    output wire       vid_vsync,
    output wire [7:0] vid_red,
    output wire [7:0] vid_green,
    output wire [7:0] vid_blue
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
    wire sel_ram     = (cpu_addr < MEM_BYTES);
    wire sel_uart    = (cpu_addr == 32'h10000000);
    wire sel_uart_rx = (cpu_addr == 32'h10000004);
    wire sel_gpio    = (cpu_addr == 32'h10001000);
    wire sel_timer   = (cpu_addr[31:4] == 28'h1000200); // 0x10002000..0x1000200F
    wire sel_spi     = (cpu_addr[31:4] == 28'h1000300); // 0x10003000..0x1000300F
    wire sel_text    = (cpu_addr[31:13] == 19'h08002);  // 0x10004000..0x10005FFF (text VRAM)
    wire sel_kbd     = (cpu_addr == 32'h10006000);       // PS/2 keyboard
    wire sel_scroll  = (cpu_addr == 32'h10007000);       // text video hardware-scroll row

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

    // ---- UART RX. A load from the RX address returns {23'b0, valid, byte};
    // the load itself (rd_ack) consumes the byte by clearing valid.
    wire [7:0] uart_rx_data;
    wire       uart_rx_valid;
    uart_rx #(.CLK_HZ(CORE_HZ), .BAUD(BAUD)) uart_rx_i (
        .clk(core_clk), .rst_n(rst_n),
        .rx(uart_rx_pin),
        .rd_ack(cpu_mem_read && sel_uart_rx),
        .data(uart_rx_data), .valid(uart_rx_valid)
    );

    // ---- machine timer (RISC-V mtime/mtimecmp) -> core interrupt line 0
    wire [31:0] timer_rdata;
    wire        timer_irq;
    mtimer timer_i (
        .clk(core_clk), .rst_n(rst_n),
        .we(cpu_mem_write && sel_timer),
        .reg_sel(cpu_addr[3:2]),
        .wdata(cpu_wdata),
        .rdata(timer_rdata),
        .irq(timer_irq)
    );

    // ---- SPI master (NOR flash / SD) at 0x10003000 (CTRL/STATUS) + 0x10003004 (DATA)
    wire [31:0] spi_rdata;
    spi_master #(.SCLK_DIV(4)) spi_i (
        .clk(core_clk), .rst_n(rst_n),
        .we(cpu_mem_write && sel_spi),
        .reg_sel(cpu_addr[2]),
        .wdata(cpu_wdata),
        .rdata(spi_rdata),
        .sclk(spi_sclk), .mosi(spi_mosi), .miso(spi_miso), .cs_n(spi_cs_n)
    );

    // ---- text VRAM -> video. CPU writes glyph codes (one byte per cell) into
    // 0x10004000+; the video side reads on the 25 MHz pixel clock (top `clk`).
    text_vram #(.FONT_FILE(FONT_FILE)) text_i (
        .clk_cpu(core_clk),
        .we(cpu_mem_write && sel_text),
        .waddr(cpu_addr[12:0]),
        .wdata(cpu_wdata[7:0]),
        .scroll_we(cpu_mem_write && sel_scroll),
        .scroll_wdata(cpu_wdata[7:0]),
        .clk_pix(clk), .rst_n(rst_n),
        .de(vid_de), .hsync(vid_hsync), .vsync(vid_vsync), .frame_start(),
        .red(vid_red), .green(vid_green), .blue(vid_blue)
    );

    // ---- PS/2 keyboard. Load returns {23'b0, valid, scancode}; the read (rd_ack)
    // consumes the scan code by clearing valid. Software decodes set-2 codes.
    wire [7:0] kbd_scancode;
    wire       kbd_valid;
    ps2_kbd kbd_i (
        .clk(core_clk), .rst_n(rst_n),
        .ps2_clk(ps2_clk_pin), .ps2_data(ps2_dat_pin),
        .rd_ack(cpu_mem_read && sel_kbd),
        .scancode(kbd_scancode), .valid(kbd_valid)
    );

    // ---- read mux back to CPU (single driver)
    assign cpu_rdata = sel_uart    ? {31'b0, uart_busy} :
                       sel_uart_rx ? {23'b0, uart_rx_valid, uart_rx_data} :
                       sel_gpio    ? gpio_rdata :
                       sel_timer   ? timer_rdata :
                       sel_spi     ? spi_rdata  :
                       sel_kbd     ? {23'b0, kbd_valid, kbd_scancode} :
                       sel_ram     ? ram_rdata  : 32'h00000000;

    // ---- CPU
    cpu_core cpu_i (
        .clk(core_clk), .rst_n(rst_n),
        .addr_bus(cpu_addr),
        .data_in(cpu_rdata),
        .data_out(cpu_wdata),
        .mem_read(cpu_mem_read),
        .mem_write(cpu_mem_write),
        .mem_ready(cpu_mem_ready),
        // IRQ line 0 = machine timer (mcause 7); line 1 = UART RX byte-ready
        // (mcause 11). uart_rx_valid is level-high until software reads the byte,
        // which clears it — so the handler self-clears by reading RX.
        .interrupt_req({6'b0, uart_rx_valid, timer_irq}),
        .interrupt_ack(),
        .io_addr(), .io_data(), .io_read(), .io_write(),
        .little_endian(1'b1),
        .halted(halted), .user_mode(), .mem_op_width(mem_op_width)
    );
endmodule

`default_nettype wire
