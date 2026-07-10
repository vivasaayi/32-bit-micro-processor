// DVI/HDMI TMDS encoder (8b/10b, transition-minimized + DC-balanced).
//
// One instance per colour channel (blue/green/red). During active video
// (`de` high) it encodes the 8-bit pixel component `d` into a 10-bit TMDS symbol
// using the DVI 1.0 algorithm: stage 1 minimises transitions (XOR or XNOR chain
// chosen by the input's population count), stage 2 keeps the serial stream
// DC-balanced using a running disparity accumulator. During blanking (`de` low)
// it emits one of the four 10-bit control tokens selected by {c1,c0} (which
// carry hsync/vsync on the blue channel).
//
// This is the classic transition-minimised encoding (cf. the DVI spec / the
// widely used fpga4fun reference), reformulated with explicit signed disparity.
// It is fully simulatable; verified by round-trip decode in fpga/tb_tmds.v.

`default_nettype none

module tmds_encoder (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] d,      // pixel component (active video)
    input  wire [1:0] c,      // {c1, c0} control bits (blanking): c0=hsync, c1=vsync
    input  wire       de,     // data enable (1 = active video, 0 = blanking)
    output reg  [9:0] tmds
);
    // ---- stage 1: transition minimisation -----------------------------------
    wire [3:0] ones_d = d[0] + d[1] + d[2] + d[3] + d[4] + d[5] + d[6] + d[7];
    // Use XNOR when there are many 1s (or exactly four with d[0]==0), else XOR.
    wire use_xnor = (ones_d > 4'd4) || (ones_d == 4'd4 && d[0] == 1'b0);

    // q_m[8] flags the operation (1 = XOR chain, 0 = XNOR chain).
    reg [8:0] q_m;
    integer i;
    always @(*) begin
        q_m[0] = d[0];
        for (i = 1; i < 8; i = i + 1)
            q_m[i] = use_xnor ? ~(q_m[i-1] ^ d[i]) : (q_m[i-1] ^ d[i]);
        q_m[8] = ~use_xnor;
    end

    // ---- stage 2: DC balancing ----------------------------------------------
    // Disparity of q_m's low 8 bits: (#1s - #0s), a signed value in [-8, +8].
    wire [3:0] ones_qm = q_m[0] + q_m[1] + q_m[2] + q_m[3]
                       + q_m[4] + q_m[5] + q_m[6] + q_m[7];
    wire signed [4:0] disp_qm = $signed({1'b0, ones_qm}) - 5'sd4  // #1s - 4
                              + ($signed({1'b0, ones_qm}) - 5'sd4); // *2 -> (#1s - #0s)

    reg signed [4:0] cnt;    // running disparity accumulator

    // The four DVI control tokens, selected by {c1,c0}.
    wire [9:0] ctrl_token = (c == 2'b00) ? 10'b1101010100 :
                            (c == 2'b01) ? 10'b0010101011 :
                            (c == 2'b10) ? 10'b0101010100 :
                                           10'b1010101011;

    reg  [9:0] data_token;
    reg signed [4:0] cnt_next;
    always @(*) begin
        if (cnt == 0 || disp_qm == 0) begin
            data_token[9]   = ~q_m[8];
            data_token[8]   = q_m[8];
            data_token[7:0] = q_m[8] ? q_m[7:0] : ~q_m[7:0];
            cnt_next = q_m[8] ? (cnt + disp_qm) : (cnt - disp_qm);
        end else if ((cnt > 0 && disp_qm > 0) || (cnt < 0 && disp_qm < 0)) begin
            data_token[9]   = 1'b1;
            data_token[8]   = q_m[8];
            data_token[7:0] = ~q_m[7:0];
            cnt_next = cnt + {q_m[8], 1'b0} - disp_qm; // + 2*q_m[8] - disp
        end else begin
            data_token[9]   = 1'b0;
            data_token[8]   = q_m[8];
            data_token[7:0] = q_m[7:0];
            cnt_next = cnt - {~q_m[8], 1'b0} + disp_qm; // - 2*(~q_m[8]) + disp
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            tmds <= 10'b0;
            cnt  <= 5'sd0;
        end else if (de) begin
            tmds <= data_token;
            cnt  <= cnt_next;
        end else begin
            tmds <= ctrl_token;
            cnt  <= 5'sd0;      // disparity resets during blanking
        end
    end
endmodule

`default_nettype wire
