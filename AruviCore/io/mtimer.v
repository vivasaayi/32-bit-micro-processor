// Machine timer (RISC-V mtime / mtimecmp style) for the synthesizable AruviX SoC.
//
// A free-running 64-bit `mtime` increments every clock. When mtime >= mtimecmp
// the level-sensitive `irq` asserts; software clears it by writing a larger
// mtimecmp (the standard RISC-V mechanism). At reset mtimecmp is all-ones so no
// interrupt fires until software programs it.
//
// Word-addressed registers (reg_sel = addr[3:2]):
//   0  mtime    [31:0]   (RW)
//   1  mtime    [63:32]  (RW)
//   2  mtimecmp [31:0]   (RW)
//   3  mtimecmp [63:32]  (RW)

`default_nettype none

module mtimer (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        we,        // write strobe (store to a timer register)
    input  wire [1:0]  reg_sel,   // which 32-bit register
    input  wire [31:0] wdata,
    output reg  [31:0] rdata,     // combinational read of the selected register
    output wire        irq        // level: mtime >= mtimecmp
);
    reg [63:0] mtime;
    reg [63:0] mtimecmp;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            mtime    <= 64'd0;
            mtimecmp <= 64'hFFFF_FFFF_FFFF_FFFF; // no interrupt until programmed
        end else begin
            mtime <= mtime + 64'd1;              // free-running tick
            if (we) begin
                case (reg_sel)
                    2'd0: mtime[31:0]     <= wdata;
                    2'd1: mtime[63:32]    <= wdata;
                    2'd2: mtimecmp[31:0]  <= wdata;
                    2'd3: mtimecmp[63:32] <= wdata;
                endcase
            end
        end
    end

    always @(*) begin
        case (reg_sel)
            2'd0:    rdata = mtime[31:0];
            2'd1:    rdata = mtime[63:32];
            2'd2:    rdata = mtimecmp[31:0];
            default: rdata = mtimecmp[63:32];
        endcase
    end

    assign irq = (mtime >= mtimecmp);
endmodule

`default_nettype wire
