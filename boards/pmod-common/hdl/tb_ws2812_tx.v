// tb_ws2812_tx.v - self-checking bench: stream 2 LEDs of GRB data, decode
// dout against WS2812B timing windows and bit values, verify the >280 us
// auto-reset gap after the stream stops.
`timescale 1ns/1ps
module tb_ws2812_tx;
    localparam CLK_PERIOD = 40;   // 25 MHz

    reg  clk = 0, rst_n = 0;
    reg  [7:0] data = 0;
    reg  valid = 0;
    wire ready, dout;

    integer errors = 0;
    integer k;
    realtime t_rise, prev_rise, th, per;
    reg bitval;
    reg gap_clean;

    // 2 LEDs, GRB order, MSB first.
    reg [47:0] exp_bits = {8'hA5, 8'h0F, 8'h55, 8'hFF, 8'h00, 8'h81};

    ws2812_tx #(.CLK_HZ(25_000_000)) dut (
        .clk(clk), .rst_n(rst_n), .data(data), .valid(valid),
        .ready(ready), .dout(dout)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    task send_byte(input [7:0] b);
        begin
            @(negedge clk);
            data  = b;
            valid = 1;
            @(posedge clk);
            while (!ready) @(posedge clk);   // handshake at valid && ready
            @(negedge clk);
            valid = 0;
        end
    endtask

    initial begin
        rst_n = 0;
        repeat (5) @(negedge clk);
        rst_n = 1;
        repeat (2) @(negedge clk);
        if (dout !== 1'b0) begin
            errors = errors + 1;
            $display("ERROR: dout not idle-low after reset");
        end

        fork
            // ---- Producer: 6 bytes back to back ----
            begin
                send_byte(8'hA5); send_byte(8'h0F); send_byte(8'h55);
                send_byte(8'hFF); send_byte(8'h00); send_byte(8'h81);
            end
            // ---- Decoder: 48 bits ----
            begin
                prev_rise = 0;
                for (k = 0; k < 48; k = k + 1) begin
                    @(posedge dout);
                    t_rise = $realtime;
                    if (k > 0) begin
                        per = t_rise - prev_rise;
                        if (per < 950.0 || per > 1550.0) begin
                            errors = errors + 1;
                            $display("ERROR: bit %0d period %0t ns outside 1250 +/-300",
                                     k, per);
                        end
                    end
                    prev_rise = t_rise;
                    @(negedge dout);
                    th = $realtime - t_rise;
                    if (th >= 250.0 && th <= 550.0)      bitval = 1'b0;
                    else if (th >= 650.0 && th <= 950.0) bitval = 1'b1;
                    else begin
                        bitval = 1'bx;
                        errors = errors + 1;
                        $display("ERROR: bit %0d high time %0t ns in no window", k, th);
                    end
                    if (bitval !== exp_bits[47 - k]) begin
                        errors = errors + 1;
                        $display("ERROR: bit %0d decoded %b, expected %b",
                                 k, bitval, exp_bits[47 - k]);
                    end
                end
            end
        join

        // ---- Auto-reset gap: dout low for >= 300 us after the stream ----
        gap_clean = 1'b1;
        for (k = 0; k < 7500; k = k + 1) begin   // 7500 * 40 ns = 300 us
            @(posedge clk);
            if (dout !== 1'b0) gap_clean = 1'b0;
        end
        if (!gap_clean) begin
            errors = errors + 1;
            $display("ERROR: dout not held low during reset/latch gap");
        end

        // ---- Line still usable after the latch gap ----
        fork
            send_byte(8'hC3);
            begin : recheck
                integer j;
                for (j = 0; j < 8; j = j + 1) begin
                    @(posedge dout); t_rise = $realtime;
                    @(negedge dout); th = $realtime - t_rise;
                    if (th >= 250.0 && th <= 550.0)      bitval = 1'b0;
                    else if (th >= 650.0 && th <= 950.0) bitval = 1'b1;
                    else begin
                        bitval = 1'bx; errors = errors + 1;
                        $display("ERROR: post-gap bit %0d bad high time %0t", j, th);
                    end
                    if (bitval !== ((8'hC3 >> (7 - j)) & 1'b1)) begin
                        errors = errors + 1;
                        $display("ERROR: post-gap bit %0d decoded %b", j, bitval);
                    end
                end
            end
        join

        if (errors == 0) $display("PASS tb_ws2812_tx");
        else $fatal(1, "tb_ws2812_tx: %0d error(s)", errors);
        $finish;
    end

    initial begin
        #5_000_000;  // 5 ms watchdog
        $fatal(1, "tb_ws2812_tx: watchdog timeout");
    end
endmodule
