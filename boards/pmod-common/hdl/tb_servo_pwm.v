// tb_servo_pwm.v - self-checking bench: pulse widths at pos 0/128/255 and
// 20 ms frame period.
`timescale 1ns/1ps
module tb_servo_pwm;
    localparam CLK_PERIOD = 40;   // 25 MHz

    reg  clk = 0, rst_n = 0;
    reg  [7:0] pos = 8'd0;
    wire pwm;
    integer errors = 0;
    realtime t_rise, t_fall, t_rise2;
    realtime width_ns, frame_ns;

    servo_pwm #(.CLK_HZ(25_000_000)) dut (
        .clk(clk), .rst_n(rst_n), .pos(pos), .pwm(pwm)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    // Set pos, skip one full pulse (latch settles), then measure the next
    // pulse width and the frame period (rise-to-rise).
    task check_pos(input [7:0] p, input realtime exp_width_ns,
                   input realtime tol_ns);
        begin
            pos = p;
            @(posedge pwm); @(negedge pwm);   // discard transition frame
            @(posedge pwm); t_rise  = $realtime;
            @(negedge pwm); t_fall  = $realtime;
            @(posedge pwm); t_rise2 = $realtime;
            width_ns = t_fall - t_rise;
            frame_ns = t_rise2 - t_rise;
            if (width_ns < exp_width_ns - tol_ns ||
                width_ns > exp_width_ns + tol_ns) begin
                errors = errors + 1;
                $display("ERROR: pos=%0d width %0t ns, expected %0t +/- %0t",
                         p, width_ns, exp_width_ns, tol_ns);
            end
            if (frame_ns < 19_800_000 || frame_ns > 20_200_000) begin
                errors = errors + 1;
                $display("ERROR: pos=%0d frame %0t ns, expected 20 ms +/-1%%",
                         p, frame_ns);
            end
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(posedge clk);
        rst_n = 1;

        check_pos(8'd0,   1_000_000.0, 1000.0);   // 1.0 ms
        // Linear 0..255 map: pos=128 -> 1 ms + round(128*25000/255) ticks
        // = 37549 ticks = 1.50196 ms (exact 1.5 ms is not on this scale).
        check_pos(8'd128, 1_501_960.0, 1000.0);   // ~1.5 ms
        check_pos(8'd255, 2_000_000.0, 1000.0);   // 2.0 ms

        if (errors == 0) $display("PASS tb_servo_pwm");
        else $fatal(1, "tb_servo_pwm: %0d error(s)", errors);
        $finish;
    end

    initial begin
        #400_000_000;  // 400 ms watchdog
        $fatal(1, "tb_servo_pwm: watchdog timeout");
    end
endmodule
