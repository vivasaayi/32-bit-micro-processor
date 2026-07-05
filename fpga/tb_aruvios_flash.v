// Boot-from-storage test: AruviOS loads a program off SPI flash and runs it.
// The flash holds a 4-byte length header + the SoC-linked `sort` program. We
// boot AruviOS, type "boot", and the OS reads the image over SPI into RAM at
// 0x1000 and executes it — proving the whole path: SPI driver -> flash READ ->
// process loader -> ecall I/O, with NO baked-in blob. The sorted output is the
// correctness oracle.
//
//   AruviOS/kernel-rv32/build_user_progs_soc.sh && build_soc.sh   # -> aruvios.hex
//   python3 (make fpga/flash_sort.hex from src/progs/soc/sort.bin)
//   iverilog -g2012 -o flash.vvp fpga/tb_aruvios_flash.v fpga/aruvix_soc.v \
//        fpga/spi_flash_model.v AruviCore/cpu/*.v AruviCore/memory/ram.v \
//        AruviCore/io/gpio.v AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v \
//        AruviCore/io/mtimer.v AruviCore/io/spi_master.v
//   vvp flash.vvp

`timescale 1ns/1ps

module tb_aruvios_flash;
    reg clk = 0, rst_n_btn = 1, rx = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    wire spi_sclk, spi_mosi, spi_miso, spi_cs_n;
    integer i, b;

    localparam integer BAUD   = 115200;
    localparam integer BIT_NS = 1000000000 / BAUD;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(rx),
        .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(spi_sclk), .spi_mosi(spi_mosi),
        .spi_miso(spi_miso), .spi_cs_n(spi_cs_n)
    );

    spi_flash_model #(.INIT_FILE("fpga/flash_sort.hex")) flash (
        .cs_n(spi_cs_n), .sclk(spi_sclk), .mosi(spi_mosi), .miso(spi_miso)
    );

    always #20 clk = ~clk; // 25 MHz

    task send_byte(input [7:0] bb);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);
            for (k = 0; k < 8; k = k + 1) begin rx = bb[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS);
            #(BIT_NS*3);
        end
    endtask

    reg [7:0] txbuf [0:4095];
    integer   txn = 0;
    reg [7:0] ch, last0 = 0, last1 = 0;
    reg       prompt_seen = 0;
    initial begin
        forever begin
            @(negedge uart_tx_pin);
            #(BIT_NS/2 + BIT_NS);
            ch = 8'h00;
            for (b = 0; b < 8; b = b + 1) begin ch[b] = uart_tx_pin; #(BIT_NS); end
            if (txn < 4096) txbuf[txn] = ch;
            txn = txn + 1;
            last1 = last0; last0 = ch;
            if (last1 == "$" && last0 == " ") prompt_seen = 1'b1;
            #(BIT_NS/2);
        end
    end

    task find(input [8*24-1:0] pat, input integer plen, output reg found);
        integer p, q; reg ok;
        begin
            found = 1'b0;
            for (p = 0; p + plen <= txn && p < 4096; p = p + 1) begin
                ok = 1'b1;
                for (q = 0; q < plen; q = q + 1)
                    if (txbuf[p + q] !== pat[8*(plen-1-q) +: 8]) ok = 1'b0;
                if (ok) found = 1'b1;
            end
        end
    endtask

    reg has_loading, has_sorted;
    reg [7:0] cmd [0:4];
    initial begin
        cmd[0]="b"; cmd[1]="o"; cmd[2]="o"; cmd[3]="t"; cmd[4]=8'h0d; // "boot\r"

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] prompt after banner (%0d TX bytes)", txn);

        for (i = 0; i < 5; i = i + 1) send_byte(cmd[i]);

        // wait for the program to load off flash, run, and return to the prompt
        prompt_seen = 1'b0;
        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        repeat (40000) @(posedge clk);

        $display("=== AruviOS boot-from-SPI-flash on AruviX SoC ===");
        $write("TX transcript (%0d bytes):\n----\n", txn);
        for (b = 0; b < txn && b < 4096; b = b + 1) begin
            if (txbuf[b] == 8'h0d) ;
            else if (txbuf[b] >= 32 && txbuf[b] < 127) $write("%c", txbuf[b]);
            else if (txbuf[b] == 8'h0a) $write("\n");
            else $write("\\x%02x", txbuf[b]);
        end
        $write("\n----\n");

        find("loading", 7, has_loading);
        find("1 2 3 5 5 6 8 9", 15, has_sorted);
        $display("saw [boot] loading=%b  sorted-output=%b  back-at-prompt=%b",
                 has_loading, has_sorted, prompt_seen);
        // Pass: the OS read the image off flash ("[boot] loading N bytes"), ran it
        // (correct sorted sequence via ecall I/O), and returned to the shell.
        if (has_loading && has_sorted && prompt_seen)
            $display("RESULT: ARUVIOS-FLASH PASS");
        else
            $display("RESULT: ARUVIOS-FLASH FAIL");
        $finish;
    end
endmodule
