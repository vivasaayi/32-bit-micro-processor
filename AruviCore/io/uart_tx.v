// Minimal memory-mapped UART transmitter (8N1).
//
// A store to the UART address transmits one byte at BAUD on `tx` (idles high).
// If a byte is written while busy it is dropped (software can poll `busy` via a
// read, or just space out writes — fine for PASS/FAIL style output). Sized for
// the ULX3S 25 MHz clock by default.

`default_nettype none

module uart_tx #(
    parameter integer CLK_HZ = 25_000_000,
    parameter integer BAUD   = 115200
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       we,        // strobe: transmit wdata[7:0]
    input  wire [7:0] wdata,
    output wire       busy,
    output reg        tx
);
    localparam integer DIV = CLK_HZ / BAUD;

    reg [15:0] baud_cnt;
    reg [3:0]  bit_idx;
    reg [9:0]  shifter;   // {stop(1), data(8), start(0)}
    reg        active;

    assign busy = active;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            tx       <= 1'b1;
            active   <= 1'b0;
            baud_cnt <= 16'd0;
            bit_idx  <= 4'd0;
            shifter  <= 10'h3FF;
        end else if (!active) begin
            tx <= 1'b1; // idle high
            if (we) begin
                shifter  <= {1'b1, wdata, 1'b0}; // stop, data, start
                active   <= 1'b1;
                baud_cnt <= 16'd0;
                bit_idx  <= 4'd0;
            end
        end else begin
            if (baud_cnt == DIV - 1) begin
                baud_cnt <= 16'd0;
                tx       <= shifter[0];
                shifter  <= {1'b1, shifter[9:1]};
                if (bit_idx == 4'd9) active <= 1'b0; // 10 bits sent
                else bit_idx <= bit_idx + 4'd1;
            end else begin
                baud_cnt <= baud_cnt + 16'd1;
            end
        end
    end
endmodule

`default_nettype wire
