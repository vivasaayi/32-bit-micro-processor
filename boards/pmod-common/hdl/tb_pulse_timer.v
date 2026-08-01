// tb_pulse_timer.v - self-checking bench: 1 ms echo measurement + timeout.
`timescale 1ns/1ps
module tb_pulse_timer;
    localparam CLK_PERIOD = 40;                  // 25 MHz
    localparam integer ECHO_TICKS_EXP = 25_000;  // 1 ms at 25 MHz

    reg  clk = 0, rst_n = 0, start = 0, echo = 0;
    wire trig, busy, done, timeout;
    wire [31:0] width_ticks;
    integer errors = 0;
    integer done_count = 0;
    integer trig_ticks = 0;

    pulse_timer #(.CLK_HZ(25_000_000), .TRIG_US(10), .TIMEOUT_MS(30)) dut (
        .clk(clk), .rst_n(rst_n), .start(start), .trig(trig), .echo(echo),
        .busy(busy), .done(done), .width_ticks(width_ticks), .timeout(timeout)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    always @(posedge clk) begin
        if (done) done_count = done_count + 1;
        if (trig) trig_ticks = trig_ticks + 1;
    end

    task pulse_start;
        begin
            @(negedge clk); start = 1;
            @(negedge clk); start = 0;
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(negedge clk);
        rst_n = 1;
        repeat (5) @(negedge clk);

        // ---- Run 1: echo 500 us after trigger, 1 ms wide ----
        trig_ticks = 0;
        pulse_start;         // trig rises during this task
        @(negedge trig);
        @(negedge clk);      // let the tick counter settle
        if (trig_ticks < 249 || trig_ticks > 251) begin  // 10 us = 250 ticks
            errors = errors + 1;
            $display("ERROR: trig width %0d ticks, expected 250", trig_ticks);
        end
        if (busy !== 1'b1) begin
            errors = errors + 1;
            $display("ERROR: busy not high during measurement");
        end
        #500_000;                    // 500 us echo flight delay (async)
        echo = 1;
        #1_000_000;                  // 1 ms echo high
        echo = 0;
        @(posedge done);
        if (timeout !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: unexpected timeout on echo run");
        end
        if (width_ticks < ECHO_TICKS_EXP - 2 || width_ticks > ECHO_TICKS_EXP + 2) begin
            errors = errors + 1;
            $display("ERROR: width_ticks=%0d, expected %0d +/-2",
                     width_ticks, ECHO_TICKS_EXP);
        end
        @(negedge clk);
        if (busy !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: busy stuck high after done");
        end

        // ---- Run 2: no echo -> timeout ----
        pulse_start;
        repeat (4) @(negedge clk);
        if (timeout !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: timeout flag not cleared by new start");
        end
        @(posedge done);         // should arrive ~30 ms later
        if (timeout !== 1'b1) begin
            errors = errors + 1;
            $display("ERROR: timeout flag not set on no-echo run");
        end
        @(negedge clk);
        if (busy !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: busy stuck high after timeout");
        end
        @(negedge clk);      // let the done counter register the pulse
        if (done_count !== 2) begin
            errors = errors + 1;
            $display("ERROR: done_count=%0d, expected 2", done_count);
        end

        if (errors == 0) $display("PASS tb_pulse_timer");
        else $fatal(1, "tb_pulse_timer: %0d error(s)", errors);
        $finish;
    end

    initial begin
        #80_000_000;  // 80 ms global watchdog
        $fatal(1, "tb_pulse_timer: watchdog timeout");
    end
endmodule
