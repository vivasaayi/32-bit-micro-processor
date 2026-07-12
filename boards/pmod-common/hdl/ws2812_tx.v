// ws2812_tx.v - WS2812/WS2812B ("NeoPixel") serial LED byte streamer.
//
// Purpose : Serialize a byte stream (G, R, B order per LED, MSB first)
//           onto the single-wire WS2812 protocol. Bytes are supplied via a
//           valid/ready handshake; a 1-byte skid buffer lets a producer
//           stream back-to-back without gaps. When no data arrives the
//           line simply idles low, so the >280 us latch/reset gap at a
//           frame boundary is generated automatically (auto-reset).
//           Bit timing derived from CLK_HZ: T0H = 400 ns, T1H = 800 ns,
//           Tbit ~= 1250 ns (all within WS2812B tolerance windows).
//           CLK_HZ must be >= 20 MHz for the timing granularity.
// Used by : axo-001-led-bar RGB variant and lab-modules status pixels
//           (see boards/io-modules/README.md catalog).
//
// Parameters:
//   CLK_HZ : system clock frequency in Hz, >= 20_000_000
//            (default 25_000_000)
//
// Ports:
//   clk    in        system clock
//   rst_n  in        synchronous active-low reset
//   data   in  [7:0] next byte of the GRB stream
//   valid  in        data is valid this cycle
//   ready  out       core accepts data when valid && ready
//   dout   out       WS2812 serial data line
//
`timescale 1ns/1ps
module ws2812_tx #(
    parameter CLK_HZ = 25_000_000
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] data,
    input  wire       valid,
    output wire       ready,
    output reg        dout
);
    // 400 ns = 1/2.5 MHz, 800 ns = 1/1.25 MHz, ~1250 ns ~= 1/800 kHz.
    localparam integer T0H_TICKS  = CLK_HZ / 2_500_000;  // 10 @ 25 MHz
    localparam integer T1H_TICKS  = CLK_HZ / 1_250_000;  // 20 @ 25 MHz
    localparam integer TBIT_TICKS = CLK_HZ / 800_000;    // 31 @ 25 MHz

    // 1-byte skid buffer.
    reg [7:0] buf_data;
    reg       buf_full;
    assign ready = ~buf_full;

    // Bit engine.
    reg       sending;
    reg [7:0] shift;
    reg [2:0] bit_idx;      // 7 down to 0, MSB first
    reg [15:0] tick;

    wire [15:0] high_ticks = shift[7] ? T1H_TICKS[15:0] : T0H_TICKS[15:0];

    always @(posedge clk) begin
        if (!rst_n) begin
            buf_full <= 1'b0;
            buf_data <= 8'd0;
            sending  <= 1'b0;
            shift    <= 8'd0;
            bit_idx  <= 3'd0;
            tick     <= 16'd0;
            dout     <= 1'b0;
        end else begin
            // Accept a byte whenever the buffer is empty.
            if (valid && !buf_full) begin
                buf_data <= data;
                buf_full <= 1'b1;
            end

            if (!sending) begin
                dout <= 1'b0;
                if (buf_full) begin
                    shift    <= buf_data;
                    buf_full <= 1'b0;
                    sending  <= 1'b1;
                    bit_idx  <= 3'd7;
                    tick     <= 16'd0;
                    dout     <= 1'b1;                 // bit starts high
                end
            end else begin
                if (tick >= TBIT_TICKS - 1) begin
                    tick <= 16'd0;
                    if (bit_idx == 3'd0) begin
                        // Byte finished; chain into the next if buffered.
                        if (buf_full) begin
                            shift    <= buf_data;
                            buf_full <= 1'b0;
                            bit_idx  <= 3'd7;
                            dout     <= 1'b1;
                        end else begin
                            sending <= 1'b0;
                            dout    <= 1'b0;          // idle low: auto-reset
                        end
                    end else begin
                        shift   <= {shift[6:0], 1'b0};
                        bit_idx <= bit_idx - 3'd1;
                        dout    <= 1'b1;
                    end
                end else begin
                    tick <= tick + 16'd1;
                    dout <= ((tick + 16'd1) < high_ticks);
                end
            end
        end
    end
endmodule
