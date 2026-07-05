// Interrupt-driven echo test: drive bytes into uart_rx_pin and confirm the
// UART-RX *interrupt* handler echoes them on uart_tx_pin, while the timer
// interrupt independently ticks the LED heartbeat. Sentinel '#' halts the CPU.
//
//   fpga/gen_firmware.sh fpga/irq_echo.s fpga/irq_echo.hex
//   iverilog -g2012 -o irq.vvp fpga/tb_aruvix_irq.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v
//   vvp irq.vvp

`timescale 1ns/1ps

module tb_aruvix_irq;
    reg clk = 0, rst_n_btn = 1, rx = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    integer i;

    localparam integer BAUD   = 115200;
    localparam integer BIT_NS = 1000000000 / BAUD;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(rx),
        .led(led), .uart_tx_pin(uart_tx_pin)
    );

    always #20 clk = ~clk; // 25 MHz

    // count LED heartbeat changes (proves the timer ISR runs concurrently)
    integer led_changes = 0;
    reg [7:0] led_prev = 8'h00;
    always @(posedge clk) if (led !== led_prev) begin led_prev <= led; led_changes = led_changes + 1; end

    task send_byte(input [7:0] b);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);
            for (k = 0; k < 8; k = k + 1) begin rx = b[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS);
        end
    endtask

    // capture echoed bytes on TX
    reg [7:0] rx_bytes [0:63];
    integer   rx_n = 0, b;
    reg [7:0] ch;
    initial begin
        forever begin
            @(negedge uart_tx_pin);
            #(BIT_NS/2 + BIT_NS);
            ch = 8'h00;
            for (b = 0; b < 8; b = b + 1) begin ch[b] = uart_tx_pin; #(BIT_NS); end
            rx_bytes[rx_n] = ch; rx_n = rx_n + 1;
            #(BIT_NS/2);
        end
    end

    reg [7:0] msg [0:2];
    initial begin
        msg[0] = "H"; msg[1] = "i"; msg[2] = "#";
        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/irq_echo.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;
        #120000;                                   // wait out power-on reset

        for (i = 0; i < 3; i = i + 1) begin
            send_byte(msg[i]);
            #(BIT_NS*3);
        end

        // let the CPU reach ebreak (the '#' handler halts it)
        i = 0;
        while (!dut.halted && i < 200000) begin @(posedge clk); i = i + 1; end
        #40000;

        $display("=== AruviX interrupt-driven echo ===");
        $display("halted=%b  led_heartbeat_changes=%0d  final LED=0x%02x", dut.halted, led_changes, led);
        $write("echoed: \"");
        for (b = 0; b < rx_n; b = b + 1)
            if (rx_bytes[b] >= 32 && rx_bytes[b] < 127) $write("%c", rx_bytes[b]); else $write("\\x%02x", rx_bytes[b]);
        $display("\" (%0d bytes)", rx_n);

        if (dut.halted && rx_n == 2 && rx_bytes[0] == "H" && rx_bytes[1] == "i" && led_changes > 0)
            $display("RESULT: IRQ-ECHO PASS");
        else
            $display("RESULT: IRQ-ECHO FAIL");
        $finish;
    end
endmodule
