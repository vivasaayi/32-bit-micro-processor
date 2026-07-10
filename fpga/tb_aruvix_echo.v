// End-to-end echo test: drive serial bytes into the SoC's uart_rx_pin and check
// they come back out on uart_tx_pin (echo.s firmware). Proves RX -> CPU -> TX.
//
//   fpga/gen_firmware.sh fpga/echo.s fpga/echo.hex
//   iverilog -g2012 -o echo.vvp fpga/tb_aruvix_echo.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v
//   vvp echo.vvp

`timescale 1ns/1ps

module tb_aruvix_echo;
    reg clk = 0, rst_n_btn = 1, rx = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    integer i;

    // Realistic baud so the RX oversampler has DIV > 1 (CORE_HZ/BAUD = 3.125e6/115200
    // ~= 27 core-clocks per bit). One bit on the wire = 1e9/BAUD ns.
    localparam integer BAUD   = 115200;
    localparam integer BIT_NS = 1000000000 / BAUD;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(rx),
        .led(led), .uart_tx_pin(uart_tx_pin)
    );

    always #20 clk = ~clk; // 25 MHz

    // --- send one 8N1 frame into the SoC on `rx` ---
    task send_byte(input [7:0] b);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);              // start
            for (k = 0; k < 8; k = k + 1) begin rx = b[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS);              // stop
        end
    endtask

    // --- capture bytes transmitted back on uart_tx_pin ---
    reg [7:0] rx_bytes [0:63];
    integer   rx_n = 0, b;
    reg [7:0] ch;
    initial begin
        forever begin
            @(negedge uart_tx_pin);            // start bit
            #(BIT_NS/2 + BIT_NS);              // to middle of bit0
            ch = 8'h00;
            for (b = 0; b < 8; b = b + 1) begin ch[b] = uart_tx_pin; #(BIT_NS); end
            rx_bytes[rx_n] = ch; rx_n = rx_n + 1;
            #(BIT_NS/2);
        end
    end

    // stimulus + check
    reg [7:0] sent [0:4];
    integer fails = 0;
    initial begin
        sent[0] = "H"; sent[1] = "i"; sent[2] = "!"; sent[3] = "Z"; sent[4] = 8'h0d;
        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/echo.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;
        // Wait out the SoC power-on reset (por holds rst_n low for 255 core-clocks
        // ~= 82 us in sim) before sending — otherwise the first frame arrives while
        // the RX is still held in reset. Real hardware idles far longer than this.
        #120000;

        for (i = 0; i < 5; i = i + 1) begin
            send_byte(sent[i]);
            #(BIT_NS*4);                       // let the echo come back
        end
        #(BIT_NS*20);                          // drain last byte

        $display("=== AruviX echo test ===");
        $write("echoed back: \"");
        for (b = 0; b < rx_n; b = b + 1)
            if (rx_bytes[b] >= 32 && rx_bytes[b] < 127) $write("%c", rx_bytes[b]);
            else $write("\\x%02x", rx_bytes[b]);
        $display("\" (%0d bytes)", rx_n);

        if (rx_n != 5) begin
            $display("RESULT: ECHO FAIL (expected 5 bytes, got %0d)", rx_n);
        end else begin
            for (i = 0; i < 5; i = i + 1)
                if (rx_bytes[i] !== sent[i]) begin
                    $display("  mismatch [%0d]: sent 0x%02x got 0x%02x", i, sent[i], rx_bytes[i]);
                    fails = fails + 1;
                end
            if (fails == 0) $display("RESULT: ECHO PASS");
            else            $display("RESULT: ECHO FAIL (%0d mismatches)", fails);
        end
        $finish;
    end
endmodule
