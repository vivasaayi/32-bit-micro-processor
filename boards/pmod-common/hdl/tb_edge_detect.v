// tb_edge_detect.v - self-checking bench: random pattern vs. golden model.
`timescale 1ns/1ps
module tb_edge_detect;
    localparam CLK_PERIOD = 40;

    reg  clk = 0, rst_n = 0, sig = 0;
    wire rise, fall, toggle;
    integer errors = 0;
    integer i;
    reg prev_model;
    reg new_sig;

    edge_detect dut (
        .clk(clk), .rst_n(rst_n), .sig(sig),
        .rise(rise), .fall(fall), .toggle(toggle)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    initial begin
        rst_n = 0;
        repeat (4) @(negedge clk);
        rst_n = 1;
        prev_model = 1'b0;
        sig = 1'b0;
        @(negedge clk);

        // Deterministic pattern then random soak; check every cycle.
        for (i = 0; i < 1000; i = i + 1) begin
            if (i < 8)       new_sig = (i[0] ^ i[1]);   // 0,1,1,0,...
            else if (i < 16) new_sig = 1'b1;            // hold high
            else if (i < 24) new_sig = 1'b0;            // hold low
            else             new_sig = $random;
            sig = new_sig;
            #1; // let combinational outputs settle in this half-cycle
            if (rise !== (sig & ~prev_model)) begin
                errors = errors + 1;
                $display("ERROR: rise mismatch at i=%0d", i);
            end
            if (fall !== (~sig & prev_model)) begin
                errors = errors + 1;
                $display("ERROR: fall mismatch at i=%0d", i);
            end
            if (toggle !== (sig ^ prev_model)) begin
                errors = errors + 1;
                $display("ERROR: toggle mismatch at i=%0d", i);
            end
            prev_model = sig;    // captured by DUT at the coming posedge
            @(negedge clk);
        end

        if (errors == 0) $display("PASS tb_edge_detect");
        else $fatal(1, "tb_edge_detect: %0d error(s)", errors);
        $finish;
    end
endmodule
