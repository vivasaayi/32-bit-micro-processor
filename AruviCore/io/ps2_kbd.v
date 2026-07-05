// PS/2 keyboard receiver.
//
// A PS/2 keyboard drives the clock (~10-17 kHz) and data lines; the host samples
// data on each falling clock edge. A frame is 11 bits: start(0), 8 data (LSB
// first), odd parity, stop(1). This module 2-FF-synchronises the async lines,
// shifts in a frame, checks framing, and presents the raw scan-code byte in a
// one-byte holding register with `valid` (cleared by `rd_ack`) — same software
// contract as uart_rx. Scan-code decoding (break 0xF0 / extended 0xE0 prefixes,
// scancode->ASCII, shift state) is left to software (AruviOS `kbd.rs`).

`default_nettype none

module ps2_kbd (
    input  wire       clk,       // system clock (core clock)
    input  wire       rst_n,
    input  wire       ps2_clk,   // async, from keyboard
    input  wire       ps2_data,  // async, from keyboard
    input  wire       rd_ack,    // strobe: CPU consumed the byte -> clear valid
    output reg  [7:0] scancode,  // last received scan code
    output reg        valid      // a scan code is waiting
);
    // 2-FF synchronizers for the async inputs.
    reg [1:0] clk_s, data_s;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin clk_s <= 2'b11; data_s <= 2'b11; end
        else        begin clk_s <= {clk_s[0], ps2_clk}; data_s <= {data_s[0], ps2_data}; end
    end
    wire ps2c = clk_s[1];
    wire ps2d = data_s[1];

    reg  ps2c_prev;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) ps2c_prev <= 1'b1; else ps2c_prev <= ps2c;
    wire falling = ps2c_prev & ~ps2c;   // keyboard clock falling edge

    reg [3:0]  bitcnt;   // 0=start, 1..8=data, 9=parity, 10=stop
    reg [10:0] shifter;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            bitcnt   <= 4'd0;
            shifter  <= 11'd0;
            scancode <= 8'd0;
            valid    <= 1'b0;
        end else begin
            if (rd_ack) valid <= 1'b0;

            if (falling) begin
                // shift the new bit into the MSB (bits arrive LSB first in time).
                shifter <= {ps2d, shifter[10:1]};
                if (bitcnt == 4'd10) begin
                    bitcnt <= 4'd0;
                    // This edge samples the stop bit. After the previous 10 edges
                    // `shifter` holds: [1]=start, [9:2]=data (LSB first), [10]=parity;
                    // the stop bit is the current `ps2d`.
                    if (shifter[1] == 1'b0 && ps2d == 1'b1) begin // start ok, stop high
                        scancode <= shifter[9:2];
                        valid    <= 1'b1;
                    end
                end else begin
                    bitcnt <= bitcnt + 4'd1;
                end
            end
        end
    end
endmodule

`default_nettype wire
