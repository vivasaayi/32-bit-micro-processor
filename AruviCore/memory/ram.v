// Synchronous, byte-enabled RAM that infers FPGA block RAM (ECP5 DP16KD).
//
// The read is REGISTERED (1-cycle latency): the word at `addr` appears on
// `rdata` on the clock edge AFTER `addr` is presented. This registered read,
// together with PER-BYTE-LANE writes (a byte-enable, NOT a read-modify-write),
// is the pattern yosys maps to block RAM. A read-modify-write mask forces
// distributed LUT RAM instead and blows up LUT usage.
//
// Program contents:
//  - Real hardware: set INIT_FILE to a hex image; the words are baked into the
//    bitstream via $readmemh (yosys/nextpnr initialise the EBR).
//  - Simulation: leave INIT_FILE empty and have the testbench $readmemh into
//    `mem` hierarchically (so each test can load a different program).

`default_nettype none

module ram #(
    parameter integer AWORDS   = 15,   // address width in WORDS (2^15 = 32K words = 128 KB)
    parameter         INIT_FILE = ""
) (
    input  wire              clk,
    input  wire [AWORDS-1:0] addr,   // word address
    input  wire              we,     // write enable
    input  wire [3:0]        be,     // per-byte write enable (SB/SH/SW)
    input  wire [31:0]       wdata,
    output reg  [31:0]       rdata
);
    localparam integer WORDS = (1 << AWORDS);

    reg [31:0] mem [0:WORDS-1];

    initial begin
        if (INIT_FILE != "") begin
            $readmemh(INIT_FILE, mem);
        end
    end

    always @(posedge clk) begin
        if (we) begin
            if (be[0]) mem[addr][7:0]   <= wdata[7:0];
            if (be[1]) mem[addr][15:8]  <= wdata[15:8];
            if (be[2]) mem[addr][23:16] <= wdata[23:16];
            if (be[3]) mem[addr][31:24] <= wdata[31:24];
        end
        rdata <= mem[addr]; // registered read (block-RAM friendly)
    end
endmodule

`default_nettype wire
