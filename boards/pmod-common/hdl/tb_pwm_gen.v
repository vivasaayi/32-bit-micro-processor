// tb_pwm_gen.v - self-checking bench: duty measurement, extremes,
// glitch-free mid-period duty update.
`timescale 1ns/1ps
module tb_pwm_gen;
    localparam CLK_PERIOD = 40;
    localparam [15:0] PERIOD = 16'd100;

    reg  clk = 0, rst_n = 0;
    reg  [15:0] period = PERIOD, duty = 16'd0;
    wire pwm, period_start;
    integer errors = 0;
    integer k, high_cnt;
    realtime ps_t0, ps_t1;

    pwm_gen #(.WIDTH(16)) dut (
        .clk(clk), .rst_n(rst_n), .period(period), .duty(duty),
        .pwm(pwm), .period_start(period_start)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    task wait_period_start;
        begin
            @(posedge clk); #1;
            while (!period_start) begin @(posedge clk); #1; end
        end
    endtask

    // From a period-start boundary, count pwm-high cycles over one period.
    // change_at >= 0: poke `duty` to `change_val` mid-period at that cycle.
    task measure(input integer exp_high, input integer change_at,
                 input [15:0] change_val);
        begin
            wait_period_start;
            high_cnt = 0;
            for (k = 0; k < 100; k = k + 1) begin
                if (k == change_at) duty = change_val;
                if (pwm) high_cnt = high_cnt + 1;
                @(posedge clk); #1;
            end
            if (high_cnt !== exp_high) begin
                errors = errors + 1;
                $display("ERROR: high=%0d, expected %0d (duty change_at=%0d)",
                         high_cnt, exp_high, change_at);
            end
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;

        // First wrap of the reset-default (max) period latches period=100.
        wait_period_start;

        duty = 16'd0;   measure(0,   -1, 16'd0);   // always low
        duty = 16'd25;  measure(25,  -1, 16'd0);
        duty = 16'd50;  measure(50,  -1, 16'd0);
        duty = 16'd99;  measure(99,  -1, 16'd0);
        duty = 16'd100; measure(100, -1, 16'd0);   // duty == period: full high
        duty = 16'd150; measure(100, -1, 16'd0);   // duty > period: full high

        // Period timing: consecutive period_start pulses 100 clks apart.
        wait_period_start; ps_t0 = $realtime;
        wait_period_start; ps_t1 = $realtime;
        if ((ps_t1 - ps_t0) != 100 * CLK_PERIOD) begin
            errors = errors + 1;
            $display("ERROR: period_start spacing %0t ns, expected %0d",
                     ps_t1 - ps_t0, 100 * CLK_PERIOD);
        end

        // Glitch-free update: set duty=30, change to 70 mid-period.
        // The running period must still show 30; the next period 70.
        duty = 16'd30;
        wait_period_start;                 // latch 30 at this boundary
        measure(30, 50, 16'd70);           // change mid-period -> no effect yet
        measure(70, -1, 16'd0);            // applied at next period start
        measure(70, -1, 16'd0);            // and stays

        if (errors == 0) $display("PASS tb_pwm_gen");
        else $fatal(1, "tb_pwm_gen: %0d error(s)", errors);
        $finish;
    end

    initial begin
        #20_000_000;  // 20 ms watchdog
        $fatal(1, "tb_pwm_gen: watchdog timeout");
    end
endmodule
