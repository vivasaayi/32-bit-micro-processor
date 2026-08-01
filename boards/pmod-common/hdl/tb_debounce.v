// tb_debounce.v - self-checking bench: bouncing press then release.
`timescale 1ns/1ps
module tb_debounce;
    localparam CLK_PERIOD = 40;          // 25 MHz
    localparam SETTLE_US  = 5000;

    reg  clk = 0, rst_n = 0, noisy = 0;
    wire level, rise, fall;

    integer errors = 0;
    integer rises = 0, falls = 0;
    reg bouncing = 0;                    // pulses forbidden while set

    debounce #(.CLK_HZ(25_000_000), .SETTLE_US(SETTLE_US)) dut (
        .clk(clk), .rst_n(rst_n), .noisy_in(noisy),
        .level(level), .rise(rise), .fall(fall)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    always @(posedge clk) begin
        if (rise) begin
            rises = rises + 1;
            if (bouncing) begin
                errors = errors + 1;
                $display("ERROR: rise pulse during bounce at %0t", $time);
            end
        end
        if (fall) begin
            falls = falls + 1;
            if (bouncing) begin
                errors = errors + 1;
                $display("ERROR: fall pulse during bounce at %0t", $time);
            end
        end
    end

    // Bounce for ~2 ms with random 10..200 us intervals, end at `final_v`.
    task bounce_to(input final_v);
        integer elapsed_us, dt_us;
        begin
            bouncing = 1;
            elapsed_us = 0;
            while (elapsed_us < 2000) begin
                noisy = ~noisy;
                dt_us = 10 + ({$random} % 191);
                #(dt_us * 1000);
                elapsed_us = elapsed_us + dt_us;
            end
            noisy = final_v;
            // Allow < SETTLE_US of post-toggle margin inside "bounce" window
            #(1000 * 1000);              // 1 ms still counts as bouncing
            bouncing = 0;
            #((SETTLE_US + 500) * 1000); // settle + margin
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;
        repeat (5) @(posedge clk);
        if (level !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: level not 0 after reset");
        end

        // Press: bounce then stable high.
        bounce_to(1'b1);
        if (rises !== 1) begin
            errors = errors + 1;
            $display("ERROR: expected exactly 1 rise after press, got %0d", rises);
        end
        if (falls !== 0) begin
            errors = errors + 1;
            $display("ERROR: expected 0 falls after press, got %0d", falls);
        end
        if (level !== 1'b1) begin
            errors = errors + 1;
            $display("ERROR: level not 1 after stable press");
        end

        // Release: bounce then stable low.
        bounce_to(1'b0);
        if (falls !== 1) begin
            errors = errors + 1;
            $display("ERROR: expected exactly 1 fall after release, got %0d", falls);
        end
        if (rises !== 1) begin
            errors = errors + 1;
            $display("ERROR: rise count changed on release, got %0d", rises);
        end
        if (level !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: level not 0 after stable release");
        end

        if (errors == 0) $display("PASS tb_debounce");
        else $fatal(1, "tb_debounce: %0d error(s)", errors);
        $finish;
    end
endmodule
