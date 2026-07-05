// TMDS encoder test: prove the DVI 8b/10b encoder by ROUND TRIP — encode every
// byte 0..255 (running disparity evolving across the stream), decode each 10-bit
// symbol back, and check it recovers the input. Also check the four control
// tokens (blanking) and that the running DC disparity stays bounded.
//
//   iverilog -g2012 -o tmds.vvp fpga/tb_tmds.v AruviCore/io/tmds_encoder.v
//   vvp tmds.vvp

`timescale 1ns/1ps

module tb_tmds;
    reg        clk = 0, rst_n = 0, de = 0;
    reg  [7:0] d = 0;
    reg  [1:0] c = 0;
    wire [9:0] tmds;

    tmds_encoder enc (.clk(clk), .rst_n(rst_n), .d(d), .c(c), .de(de), .tmds(tmds));

    always #5 clk = ~clk; // 100 MHz

    // Combinational TMDS data decoder (undo stage-2 invert, then stage-1 chain).
    function [7:0] tmds_decode(input [9:0] t);
        reg [7:0] qm_lo; reg qm8; reg [7:0] dd; integer i; reg xr;
        begin
            qm_lo = t[9] ? ~t[7:0] : t[7:0];
            qm8   = t[8];
            dd[0] = qm_lo[0];
            for (i = 1; i < 8; i = i + 1) begin
                xr    = qm_lo[i] ^ qm_lo[i-1];
                dd[i] = qm8 ? xr : ~xr;
            end
            tmds_decode = dd;
        end
    endfunction

    // number of 1s in a 10-bit symbol (for disparity tracking)
    function [3:0] ones10(input [9:0] t);
        ones10 = t[0]+t[1]+t[2]+t[3]+t[4]+t[5]+t[6]+t[7]+t[8]+t[9];
    endfunction

    integer i, errors, disparity, worst_disp, val;
    reg [7:0] dec;
    reg [9:0] cap;
    reg [9:0] ctrl_exp [0:3];

    initial begin
        ctrl_exp[0]=10'b1101010100; ctrl_exp[1]=10'b0010101011;
        ctrl_exp[2]=10'b0101010100; ctrl_exp[3]=10'b1010101011;

        errors = 0; disparity = 0; worst_disp = 0;
        rst_n = 0; de = 0; d = 0; c = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;
        @(posedge clk);

        // ---- control tokens (blanking): de=0, drive each {c1,c0} ----
        for (i = 0; i < 4; i = i + 1) begin
            de = 0; c = i[1:0];
            @(posedge clk); #1;   // registered output: sample after the edge
            @(posedge clk); #1;   // steady
            if (tmds !== ctrl_exp[i]) begin
                errors = errors + 1;
                $display("CTRL FAIL c=%0d tmds=%b expected=%b", i, tmds, ctrl_exp[i]);
            end
        end

        // ---- data round trip: encode 0..255, decode, compare ----
        // The encoder has 1-cycle latency, so present d then read tmds next edge.
        de = 1; c = 0;
        d = 8'd0;
        @(posedge clk);           // d=0 latched
        for (i = 0; i <= 256; i = i + 1) begin
            val = i - 1;          // value that produced the symbol now on `tmds`
            if (i < 256) d = i[7:0]; else d = 8'd0;
            #1;                    // let `tmds` settle for value (i-1)
            cap = tmds;
            if (val >= 0) begin
                dec = tmds_decode(cap);
                if (dec !== val[7:0]) begin
                    errors = errors + 1;
                    if (errors < 10)
                        $display("DATA FAIL in=%0d symbol=%b decoded=%0d", val, cap, dec);
                end
                // track running disparity (should stay small)
                disparity = disparity + (ones10(cap) - 5);
                if (disparity > worst_disp)  worst_disp =  disparity;
                if (-disparity > worst_disp) worst_disp = -disparity;
            end
            @(posedge clk);
        end

        $display("=== TMDS encoder round-trip ===");
        $display("data errors=%0d  worst running disparity=%0d", errors, worst_disp);
        if (errors == 0 && worst_disp <= 8)
            $display("RESULT: TMDS PASS (256 values round-trip, 4 control tokens, disparity<=%0d)", worst_disp);
        else
            $display("RESULT: TMDS FAIL");
        $finish;
    end
endmodule
