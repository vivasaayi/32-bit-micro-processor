// tb_quad_decoder.v - self-checking bench: CW/CCW cycles, runt pulses,
// invalid double-step transitions.
`timescale 1ns/1ps
module tb_quad_decoder;
    localparam CLK_PERIOD = 40;

    reg  clk = 0, rst_n = 0, a = 0, b = 0;
    wire signed [15:0] position;
    wire dir, step;
    integer errors = 0;
    integer steps = 0;
    integer i, j;

    quad_decoder #(.GLITCH_TICKS(4), .WIDTH(16)) dut (
        .clk(clk), .rst_n(rst_n), .a(a), .b(b),
        .position(position), .dir(dir), .step(step)
    );

    always #(CLK_PERIOD/2) clk = ~clk;
    always @(posedge clk) if (step) steps = steps + 1;

    task set_ab(input av, input bv);
        begin
            a = av; b = bv;
            repeat (20) @(posedge clk);   // > sync (2) + glitch filter (4)
        end
    endtask

    // One full CW electrical cycle: 00 -> 10 -> 11 -> 01 -> 00 (+4 counts).
    task cw_cycle;
        begin
            set_ab(1,0); set_ab(1,1); set_ab(0,1); set_ab(0,0);
        end
    endtask

    // One full CCW cycle: 00 -> 01 -> 11 -> 10 -> 00 (-4 counts).
    task ccw_cycle;
        begin
            set_ab(0,1); set_ab(1,1); set_ab(1,0); set_ab(0,0);
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;
        repeat (10) @(posedge clk);

        // ---- 100 CW cycles -> +400 ----
        for (i = 0; i < 100; i = i + 1) cw_cycle;
        repeat (10) @(posedge clk);
        if (position !== 16'sd400) begin
            errors = errors + 1;
            $display("ERROR: after 100 CW cycles position=%0d, expected 400", position);
        end
        if (dir !== 1'b1) begin
            errors = errors + 1;
            $display("ERROR: dir not 1 after CW rotation");
        end
        if (steps !== 400) begin
            errors = errors + 1;
            $display("ERROR: step count %0d, expected 400", steps);
        end

        // ---- 100 CCW cycles -> back to 0 ----
        for (i = 0; i < 100; i = i + 1) ccw_cycle;
        repeat (10) @(posedge clk);
        if (position !== 16'sd0) begin
            errors = errors + 1;
            $display("ERROR: after CCW return position=%0d, expected 0", position);
        end
        if (dir !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: dir not 0 after CCW rotation");
        end

        // ---- Runt pulses shorter than GLITCH_TICKS: no counts ----
        steps = 0;
        for (j = 0; j < 20; j = j + 1) begin
            a = 1;                       // valid-direction runt on A
            repeat (2) @(posedge clk);   // 2 < GLITCH_TICKS(4)
            a = 0;
            repeat (2) @(posedge clk);
            b = 1;                       // runt on B
            repeat (3) @(posedge clk);   // 3 < 4
            b = 0;
            repeat (3) @(posedge clk);
        end
        repeat (30) @(posedge clk);
        if (position !== 16'sd0 || steps !== 0) begin
            errors = errors + 1;
            $display("ERROR: runt pulses changed position=%0d steps=%0d",
                     position, steps);
        end

        // ---- Invalid double-step 00 -> 11 (and back): ignored ----
        steps = 0;
        set_ab(1,1);                     // both lines change at once
        set_ab(0,0);                     // and back
        repeat (10) @(posedge clk);
        if (position !== 16'sd0 || steps !== 0) begin
            errors = errors + 1;
            $display("ERROR: invalid 00<->11 corrupted position=%0d steps=%0d",
                     position, steps);
        end

        // ---- Decoder still healthy after the abuse ----
        cw_cycle;
        repeat (10) @(posedge clk);
        if (position !== 16'sd4) begin
            errors = errors + 1;
            $display("ERROR: post-abuse CW cycle position=%0d, expected 4", position);
        end

        if (errors == 0) $display("PASS tb_quad_decoder");
        else $fatal(1, "tb_quad_decoder: %0d error(s)", errors);
        $finish;
    end
endmodule
