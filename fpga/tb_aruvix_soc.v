// Testbench for the AruviX SoC: verifies GPIO/LED + UART + memory end-to-end
// in simulation before synthesis. Loads a firmware hex (+hexfile) into the SoC's
// block RAM, runs to ebreak, checks the LED value, and decodes the UART output.
//
//   iverilog -g2012 -o soc.vvp fpga/tb_aruvix_soc.v fpga/aruvix_soc.v \
//            AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//            AruviCore/io/uart_tx.v
//   vvp soc.vvp +hexfile=fpga/soc_selftest.hex

`timescale 1ns/1ps

module tb_aruvix_soc;
    reg clk = 0, rst_n_btn = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    reg [8*100:1] hexfile;
    integer i, cyc;

    // Fast baud in sim so bytes transmit quickly (DIV = 25e6/3.125e6 = 8).
    localparam integer BAUD = 3_125_000;
    localparam integer DIV  = 25_000_000 / BAUD;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(1'b1),              // RX idle-high (no host input in this test)
        .led(led), .uart_tx_pin(uart_tx_pin)
    );

    always #20 clk = ~clk; // 25 MHz

    // Report every LED change (proves GPIO toggling for the blink program).
    reg [7:0] led_prev = 8'h00;
    integer led_changes = 0;
    always @(posedge clk) begin
        if (led !== led_prev) begin
            $display("LED -> 0x%02x", led);
            led_prev <= led;
            led_changes = led_changes + 1;
        end
    end

    // --- UART receiver (samples uart_tx_pin) to recover transmitted bytes ---
    reg [7:0] rx_bytes [0:63];
    integer   rx_n = 0;
    integer   b;
    reg [7:0] ch;
    initial begin
        forever begin
            @(negedge uart_tx_pin);          // start bit
            #(20*2*DIV + 20*DIV);            // skip to middle of bit0 (half clk = 20ns)
            ch = 8'h00;
            for (b = 0; b < 8; b = b + 1) begin
                ch[b] = uart_tx_pin;
                #(20*2*DIV);                 // one bit period (clk period = 40ns)
            end
            rx_bytes[rx_n] = ch; rx_n = rx_n + 1;
            #(20*DIV);                       // settle into the stop bit before next start
        end
    end

    integer max_cycles;
    initial begin
        if (!$value$plusargs("hexfile=%s", hexfile))
            hexfile = "fpga/soc_selftest.hex";
        // Non-halting programs (e.g. the blink) run until this budget; override
        // with +max_cycles=N.
        if (!$value$plusargs("max_cycles=%d", max_cycles))
            max_cycles = 2_000_000;
        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh(hexfile, dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #200; rst_n_btn = 1;

        cyc = 0;
        while (!dut.halted && cyc < max_cycles) begin @(posedge clk); cyc = cyc + 1; end

        #40000; // let any last UART byte finish transmitting

        $display("=== AruviX SoC test ===");
        $display("halted=%b  cycles=%0d", dut.halted, cyc);
        $display("LED = 0x%02x", led);
        $write("UART bytes: \"");
        for (b = 0; b < rx_n; b = b + 1)
            if (rx_bytes[b] >= 32 && rx_bytes[b] < 127) $write("%c", rx_bytes[b]);
            else $write("\\x%02x", rx_bytes[b]);
        $display("\"");

        if (led === 8'hA5) $display("RESULT: LED PASS (0xA5)");
        else               $display("RESULT: LED FAIL (got 0x%02x)", led);
        $finish;
    end
endmodule
