// Unit test for uart_rx: drive 8N1 serial frames on `rx` and check the decoded
// byte + valid/consume handshake.
//
//   iverilog -g2012 -o rx.vvp fpga/tb_uart_rx.v AruviCore/io/uart_rx.v && vvp rx.vvp

`timescale 1ns/1ps

module tb_uart_rx;
    localparam integer CLK_HZ = 25_000_000;
    localparam integer BAUD   = 2_500_000;      // fast baud for a short sim
    localparam integer BITT   = 1_000_000_000 / BAUD; // one bit, in ns

    reg        clk = 0, rst_n = 0, rx = 1, rd_ack = 0;
    wire [7:0] data;
    wire       valid;
    integer    fails = 0;

    uart_rx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n(rst_n), .rx(rx), .rd_ack(rd_ack),
        .data(data), .valid(valid)
    );

    always #20 clk = ~clk; // 25 MHz

    // Send one 8N1 frame: start(0), 8 data LSB-first, stop(1).
    task send_byte(input [7:0] b);
        integer k;
        begin
            rx = 1'b0; #(BITT);                 // start bit
            for (k = 0; k < 8; k = k + 1) begin
                rx = b[k]; #(BITT);             // data bits, LSB first
            end
            rx = 1'b1; #(BITT);                 // stop bit
        end
    endtask

    task check_byte(input [7:0] sent);
        begin
            wait (valid == 1'b1);
            if (data === sent) $display("  ok  0x%02x ('%c') received", sent, sent);
            else begin
                $display("  FAIL sent 0x%02x got 0x%02x", sent, data);
                fails = fails + 1;
            end
            // consume it and confirm valid clears
            @(posedge clk); rd_ack = 1'b1; @(posedge clk); rd_ack = 1'b0;
            @(posedge clk);
            if (valid !== 1'b0) begin
                $display("  FAIL valid did not clear after rd_ack");
                fails = fails + 1;
            end
        end
    endtask

    initial begin
        #200 rst_n = 1; #200;
        send_byte("A"); check_byte("A");
        send_byte("z"); check_byte("z");
        send_byte(8'h00); check_byte(8'h00);
        send_byte(8'hFF); check_byte(8'hFF);
        send_byte(8'h55); check_byte(8'h55);
        $display("=== uart_rx test: %0d failure(s) ===", fails);
        if (fails == 0) $display("RESULT: RX PASS"); else $display("RESULT: RX FAIL");
        $finish;
    end
endmodule
