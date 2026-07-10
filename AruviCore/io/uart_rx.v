// Minimal memory-mapped UART receiver (8N1).
//
// Samples the `rx` line (idles high). On a start bit it shifts in 8 data bits,
// sampling each at mid-bit, then latches the byte and raises `valid`. Software
// reads the byte and pulses `rd_ack` to clear `valid` (a one-byte holding
// register — a byte that arrives before the previous one is read is dropped,
// which is fine for interactive typing at 115200). The async `rx` pin is passed
// through a 2-FF synchronizer. Sized for the ULX3S 25 MHz clock by default.

`default_nettype none

module uart_rx #(
    parameter integer CLK_HZ = 25_000_000,
    parameter integer BAUD   = 115200
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       rx,        // async serial in (idles high)
    input  wire       rd_ack,    // strobe: CPU consumed the byte -> clear valid
    output reg  [7:0] data,      // last received byte
    output reg        valid      // a byte is waiting to be read
);
    localparam integer DIV = CLK_HZ / BAUD;

    // 2-FF synchronizer for the async input.
    reg rx_s0, rx_s1;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin rx_s0 <= 1'b1; rx_s1 <= 1'b1; end
        else        begin rx_s0 <= rx;   rx_s1 <= rx_s0; end
    end
    wire rx_sync = rx_s1;

    localparam ST_IDLE  = 2'd0,
               ST_START = 2'd1,
               ST_DATA  = 2'd2,
               ST_STOP  = 2'd3;

    reg [1:0]  state;
    reg [15:0] baud_cnt;
    reg [2:0]  bit_idx;
    reg [7:0]  shifter;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state    <= ST_IDLE;
            baud_cnt <= 16'd0;
            bit_idx  <= 3'd0;
            shifter  <= 8'd0;
            data     <= 8'd0;
            valid    <= 1'b0;
        end else begin
            // reading the byte clears the valid flag
            if (rd_ack) valid <= 1'b0;

            case (state)
                ST_IDLE: begin
                    baud_cnt <= 16'd0;
                    bit_idx  <= 3'd0;
                    if (!rx_sync) state <= ST_START; // start bit (falling edge)
                end

                // wait half a bit period, then confirm we're still in the start
                // bit at its midpoint (rejects glitches).
                ST_START: begin
                    if (baud_cnt == (DIV/2 - 1)) begin
                        baud_cnt <= 16'd0;
                        if (!rx_sync) state <= ST_DATA;   // valid start
                        else          state <= ST_IDLE;   // false start, abort
                    end else begin
                        baud_cnt <= baud_cnt + 16'd1;
                    end
                end

                // sample each data bit one full bit period apart (at mid-bit).
                ST_DATA: begin
                    if (baud_cnt == DIV - 1) begin
                        baud_cnt <= 16'd0;
                        shifter  <= {rx_sync, shifter[7:1]}; // LSB first
                        if (bit_idx == 3'd7) state <= ST_STOP;
                        else bit_idx <= bit_idx + 3'd1;
                    end else begin
                        baud_cnt <= baud_cnt + 16'd1;
                    end
                end

                // sample the stop bit; latch the byte and raise valid.
                ST_STOP: begin
                    if (baud_cnt == DIV - 1) begin
                        baud_cnt <= 16'd0;
                        state    <= ST_IDLE;
                        if (rx_sync) begin            // framing OK (stop bit high)
                            data  <= shifter;
                            valid <= 1'b1;
                        end
                    end else begin
                        baud_cnt <= baud_cnt + 16'd1;
                    end
                end

                default: state <= ST_IDLE;
            endcase
        end
    end
endmodule

`default_nettype wire
