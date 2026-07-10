// Memory-mapped GPIO output register (drives LEDs).
//
// A single 32-bit register whose low WIDTH bits appear on `gpio_out`. A store to
// the GPIO address latches the written value; a load reads it back. This is the
// simplest peripheral that lets software toggle a physical pin (an LED).

`default_nettype none

module gpio #(
    parameter integer WIDTH = 8
) (
    input  wire              clk,
    input  wire              rst_n,
    input  wire              we,     // write strobe (store to GPIO address)
    input  wire [31:0]       wdata,
    output wire [31:0]       rdata,
    output wire [WIDTH-1:0]  gpio_out
);
    reg [WIDTH-1:0] out_reg;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) out_reg <= {WIDTH{1'b0}};
        else if (we) out_reg <= wdata[WIDTH-1:0];
    end

    assign gpio_out = out_reg;
    assign rdata    = {{(32 - WIDTH){1'b0}}, out_reg};
endmodule

`default_nettype wire
