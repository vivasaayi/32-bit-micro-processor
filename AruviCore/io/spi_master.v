// Minimal memory-mapped SPI master (mode 0: CPOL=0, CPHA=0; MSB first).
//
// One byte per transfer, full-duplex. Software drives chip-select explicitly and
// clocks out a byte at a time, reading back what the slave shifted in — the
// classic bit-banging-free "write a byte, poll busy, read a byte" flow used for
// SPI NOR flash and SD-in-SPI-mode.
//
// Two 32-bit registers (reg_sel):
//   reg 0  CTRL/STATUS  write: bit0 = chip-select ASSERTED (drives cs_n low)
//                       read : bit0 = busy (a transfer is in progress)
//   reg 1  DATA         write: byte to shift out (starts an 8-bit transfer)
//                       read : the byte shifted in by the last transfer
//
// SCLK is core_clk / (2*SCLK_DIV). Mode 0: MOSI changes on the falling edge,
// both ends sample on the rising edge; idle SCLK is low.

`default_nettype none

module spi_master #(
    parameter integer SCLK_DIV = 4   // core-clk cycles per SCLK half-period
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        we,        // write strobe (store to an SPI register)
    input  wire        reg_sel,   // 0 = CTRL/STATUS, 1 = DATA
    input  wire [31:0] wdata,
    output wire [31:0] rdata,
    // SPI bus (to the external device)
    output reg         sclk,
    output wire        mosi,
    input  wire        miso,
    output reg         cs_n
);
    reg [7:0]  shifter;   // shifts left; MSB out on mosi, miso in at LSB
    reg [7:0]  rx_data;   // last fully received byte
    reg [3:0]  bit_cnt;   // 0..7 data bits
    reg        active;
    reg        miso_s;    // MISO sampled on the rising edge
    reg [15:0] divcnt;

    assign mosi  = shifter[7];                       // MSB first
    // reg 0 -> {busy}; reg 1 -> received byte
    assign rdata = reg_sel ? {24'b0, rx_data} : {31'b0, active};

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            sclk    <= 1'b0;
            cs_n    <= 1'b1;      // deasserted
            active  <= 1'b0;
            shifter <= 8'd0;
            rx_data <= 8'd0;
            bit_cnt <= 4'd0;
            divcnt  <= 16'd0;
            miso_s  <= 1'b0;
        end else if (we && !active) begin
            if (reg_sel == 1'b0) begin
                cs_n <= ~wdata[0];        // CTRL: bit0=1 asserts (cs_n low)
            end else begin
                shifter <= wdata[7:0];    // DATA: begin an 8-bit transfer
                bit_cnt <= 4'd0;
                active  <= 1'b1;
                sclk    <= 1'b0;
                divcnt  <= 16'd0;
            end
        end else if (active) begin
            if (divcnt == SCLK_DIV - 1) begin
                divcnt <= 16'd0;
                if (!sclk) begin
                    // rising edge: both ends sample
                    sclk   <= 1'b1;
                    miso_s <= miso;
                end else begin
                    // falling edge: shift the sampled bit in, advance
                    sclk    <= 1'b0;
                    shifter <= {shifter[6:0], miso_s};
                    if (bit_cnt == 4'd7) begin
                        active  <= 1'b0;
                        rx_data <= {shifter[6:0], miso_s};
                    end
                    bit_cnt <= bit_cnt + 4'd1;
                end
            end else begin
                divcnt <= divcnt + 16'd1;
            end
        end
    end
endmodule

`default_nettype wire
