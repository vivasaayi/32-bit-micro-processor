// tb_seg7_scan.v - self-checking bench: golden segment table for all 16
// hex digits, one-hot digit enables, inter-digit blanking, scan rate,
// per-digit blank input.
`timescale 1ns/1ps
module tb_seg7_scan;
    localparam CLK_PERIOD = 40;               // 25 MHz
    localparam integer DIGITS      = 4;
    localparam integer PHASE_TICKS = 25_000_000 / (250 * DIGITS * 2); // 12500
    localparam integer REFRESH_TICKS = PHASE_TICKS * DIGITS * 2;      // 100000

    reg  clk = 0, rst_n = 0;
    reg  [DIGITS*4-1:0] value = 0;
    reg  [DIGITS-1:0]   dp = 0, blank = 0;
    wire [7:0]          seg_n;
    wire [DIGITS-1:0]   dig_n;

    integer errors = 0;
    integer k, m;
    integer g;
    reg [3:0] seen;

    seg7_scan #(.DIGITS(DIGITS), .CLK_HZ(25_000_000), .REFRESH_HZ(250)) dut (
        .clk(clk), .rst_n(rst_n), .value(value), .dp(dp), .blank(blank),
        .seg_n(seg_n), .dig_n(dig_n)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    // Golden active-low pattern: {dp, g..a} inverted.
    function [7:0] exp_seg(input [3:0] n, input d);
        reg [6:0] s;
        begin
            case (n)
                4'h0: s = 7'h3F; 4'h1: s = 7'h06; 4'h2: s = 7'h5B;
                4'h3: s = 7'h4F; 4'h4: s = 7'h66; 4'h5: s = 7'h6D;
                4'h6: s = 7'h7D; 4'h7: s = 7'h07; 4'h8: s = 7'h7F;
                4'h9: s = 7'h6F; 4'hA: s = 7'h77; 4'hB: s = 7'h7C;
                4'hC: s = 7'h39; 4'hD: s = 7'h5E; 4'hE: s = 7'h79;
                4'hF: s = 7'h71;
                default: s = 7'h00;
            endcase
            exp_seg = ~{d, s};
        end
    endfunction

    // ---- Continuous monitors ----
    // 1. Never more than one digit enable low.
    integer nlow;
    always @(posedge clk) if (rst_n) begin
        nlow = (dig_n[0] ? 0 : 1) + (dig_n[1] ? 0 : 1) +
               (dig_n[2] ? 0 : 1) + (dig_n[3] ? 0 : 1);
        if (nlow > 1) begin
            errors = errors + 1;
            $display("ERROR: %0d digit enables low at %0t", nlow, $time);
        end
    end

    // 2. Every activation must be preceded by a full blank phase.
    integer allhigh_cnt = 0;
    reg [DIGITS-1:0] prev_dig = {DIGITS{1'b1}};
    always @(posedge clk) if (rst_n) begin
        if (dig_n == {DIGITS{1'b1}}) begin
            allhigh_cnt = allhigh_cnt + 1;
        end else begin
            if (prev_dig == {DIGITS{1'b1}} && allhigh_cnt < PHASE_TICKS - 2) begin
                errors = errors + 1;
                $display("ERROR: only %0d blank cycles before activation at %0t",
                         allhigh_cnt, $time);
            end
            allhigh_cnt = 0;
        end
        prev_dig = dig_n;
    end

    // 3. Digit-0 activation interval == full refresh period (250 Hz +/-1%).
    reg d0_prev = 1'b1;
    realtime last_act0 = 0;
    integer  intervals = 0;
    always @(posedge clk) if (rst_n) begin
        if (d0_prev && !dig_n[0]) begin
            if (last_act0 != 0) begin
                intervals = intervals + 1;
                if (($realtime - last_act0) < 0.99 * REFRESH_TICKS * CLK_PERIOD ||
                    ($realtime - last_act0) > 1.01 * REFRESH_TICKS * CLK_PERIOD) begin
                    errors = errors + 1;
                    $display("ERROR: digit0 scan interval %0t ns at %0t",
                             $realtime - last_act0, $time);
                end
            end
            last_act0 = $realtime;
        end
        d0_prev = dig_n[0];
    end

    // ---- Windowed segment-pattern check over one full refresh ----
    task check_refresh(input [DIGITS*4-1:0] val, input [DIGITS-1:0] dpv,
                       input [DIGITS-1:0] blankv);
        begin
            value = val; dp = dpv; blank = blankv;
            repeat (2 * PHASE_TICKS + 10) @(posedge clk);   // let it settle
            seen = 4'b0;
            for (k = 0; k < REFRESH_TICKS + 100; k = k + 1) begin
                @(posedge clk); #1;
                for (m = 0; m < DIGITS; m = m + 1) begin
                    if (!dig_n[m]) begin
                        if (blankv[m]) begin
                            errors = errors + 1;
                            $display("ERROR: blanked digit %0d active at %0t",
                                     m, $time);
                        end else if (seg_n !== exp_seg(val[m*4 +: 4], dpv[m])) begin
                            errors = errors + 1;
                            $display("ERROR: digit %0d nibble %h dp %b: seg_n=%b expected %b",
                                     m, val[m*4 +: 4], dpv[m], seg_n,
                                     exp_seg(val[m*4 +: 4], dpv[m]));
                        end
                        seen[m] = 1'b1;
                    end
                end
            end
            for (m = 0; m < DIGITS; m = m + 1) begin
                if (!blankv[m] && !seen[m]) begin
                    errors = errors + 1;
                    $display("ERROR: digit %0d never activated", m);
                end
            end
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;

        // All 16 hex codes across 4 windows, with mixed dp patterns.
        for (g = 0; g < 4; g = g + 1) begin
            check_refresh(((g*4+3) << 12) | ((g*4+2) << 8) |
                          ((g*4+1) << 4)  |  (g*4),
                          g[0] ? 4'b1010 : 4'b0101, 4'b0000);
        end

        // Per-digit blanking: digit 2 dark, others unaffected.
        check_refresh(16'h89AB, 4'b0000, 4'b0100);

        if (intervals < 3) begin
            errors = errors + 1;
            $display("ERROR: only %0d digit0 scan intervals observed", intervals);
        end

        if (errors == 0) $display("PASS tb_seg7_scan");
        else $fatal(1, "tb_seg7_scan: %0d error(s)", errors);
        $finish;
    end

    initial begin
        #100_000_000;  // 100 ms watchdog
        $fatal(1, "tb_seg7_scan: watchdog timeout");
    end
endmodule
