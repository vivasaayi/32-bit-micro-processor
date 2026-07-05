// PS/2 keyboard receiver test: drive proper 11-bit frames (start, 8 data LSB
// first, odd parity, stop) on the ps2 clk/data lines and check the module
// decodes each scan-code byte. Includes a break sequence (0xF0 0x1C).
//
//   iverilog -g2012 -o ps2.vvp fpga/tb_ps2_kbd.v AruviCore/io/ps2_kbd.v
//   vvp ps2.vvp

`timescale 1ns/1ps

module tb_ps2_kbd;
    reg clk = 0, rst_n = 0, ps2_clk = 1, ps2_data = 1, rd_ack = 0;
    wire [7:0] scancode;
    wire       valid;

    ps2_kbd dut (
        .clk(clk), .rst_n(rst_n),
        .ps2_clk(ps2_clk), .ps2_data(ps2_data),
        .rd_ack(rd_ack), .scancode(scancode), .valid(valid)
    );

    always #20 clk = ~clk;   // 25 MHz system clock

    localparam integer PER = 4000; // ~250 kHz PS/2 clock (fast, fine for sim)

    task ps2_bit(input b);
        begin
            ps2_data = b; ps2_clk = 1; #(PER/4);
            ps2_clk = 0; #(PER/2);   // falling edge -> host samples
            ps2_clk = 1; #(PER/4);
        end
    endtask

    task send_ps2(input [7:0] bt);
        integer k; reg par;
        begin
            par = ~(^bt);          // odd parity
            ps2_bit(1'b0);         // start
            for (k = 0; k < 8; k = k + 1) ps2_bit(bt[k]); // data, LSB first
            ps2_bit(par);          // parity
            ps2_bit(1'b1);         // stop
            #(PER);                // inter-frame idle
        end
    endtask

    reg [7:0] got [0:7];
    integer   n, i, errors;
    reg [7:0] seq [0:3];

    // capture decoded scan codes
    initial begin
        n = 0;
        forever begin
            @(posedge clk);
            if (valid) begin
                got[n] = scancode; n = n + 1;
                rd_ack = 1'b1; @(posedge clk); rd_ack = 1'b0;
            end
        end
    end

    initial begin
        seq[0]=8'h1C; seq[1]=8'h32; seq[2]=8'hF0; seq[3]=8'h1C; // A, B, break, A
        errors = 0;
        rst_n = 0; repeat (5) @(posedge clk); rst_n = 1;
        #(PER);

        for (i = 0; i < 4; i = i + 1) send_ps2(seq[i]);
        #(PER*4);

        $display("=== PS/2 keyboard receiver ===");
        $display("scan codes received: %0d (expect 4)", n);
        for (i = 0; i < 4; i = i + 1) begin
            $display("  got[%0d]=0x%02x expect 0x%02x", i, got[i], seq[i]);
            if (i >= n || got[i] !== seq[i]) errors = errors + 1;
        end
        if (n == 4 && errors == 0)
            $display("RESULT: PS2 PASS");
        else
            $display("RESULT: PS2 FAIL");
        $finish;
    end
endmodule
