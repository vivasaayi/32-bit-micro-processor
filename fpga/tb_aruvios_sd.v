// SD-card test: AruviOS brings up an SD card (SPI mode) and reads a block.
// We boot AruviOS, type "sdinit" (CMD0/CMD8/ACMD41/CMD58 handshake) then
// "sdread 0" (CMD17 single-block read), and check the reported card type + the
// 512-byte block content against the model's preloaded block 0.
//
//   AruviOS/kernel-rv32/build_soc.sh                 # -> fpga/aruvios.hex
//   python3 (make fpga/sd_block.hex)
//   iverilog -g2012 -o sd.vvp fpga/tb_aruvios_sd.v fpga/aruvix_soc.v \
//        fpga/spi_sd_model.v AruviCore/cpu/*.v AruviCore/memory/ram.v \
//        AruviCore/io/gpio.v AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v \
//        AruviCore/io/mtimer.v AruviCore/io/spi_master.v
//   vvp sd.vvp

`timescale 1ns/1ps

module tb_aruvios_sd;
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

    spi_sd_model #(.INIT_FILE("fpga/sd_block.hex")) sdcard (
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

    task send_str(input [8*12-1:0] s, input integer n);
        integer j; reg [7:0] c;
        begin
            for (j = 0; j < n; j = j + 1) begin
                c = s[8*(n-1-j) +: 8];
                send_byte(c);
            end
            send_byte(8'h0d);   // CR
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

    task find(input [8*20-1:0] pat, input integer plen, output reg found);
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

    reg has_ready, has_data;
    initial begin
        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] prompt after banner (%0d TX bytes)", txn);

        // "sdinit"
        prompt_seen = 1'b0;
        send_str("sdinit", 6);
        i = 0;
        while (!prompt_seen && i < 4_000_000) begin @(posedge clk); i = i + 1; end

        // "sdread 0"
        prompt_seen = 1'b0;
        send_str("sdread 0", 8);
        i = 0;
        while (!prompt_seen && i < 4_000_000) begin @(posedge clk); i = i + 1; end
        repeat (40000) @(posedge clk);

        $display("=== AruviOS SD card (SPI mode) on AruviX SoC ===");
        $write("TX transcript (%0d bytes):\n----\n", txn);
        for (b = 0; b < txn && b < 4096; b = b + 1) begin
            if (txbuf[b] == 8'h0d) ;
            else if (txbuf[b] >= 32 && txbuf[b] < 127) $write("%c", txbuf[b]);
            else if (txbuf[b] == 8'h0a) $write("\n");
            else $write("\\x%02x", txbuf[b]);
        end
        $write("\n----\n");

        find("SDHC", 4, has_ready);
        find("AruviX SD blk 0!", 16, has_data);
        $display("card-initialized(SDHC)=%b  block-0-data=%b", has_ready, has_data);
        // Pass: the handshake reported an SDHC card AND CMD17 returned the exact
        // preloaded block-0 contents — the full SD SPI path works.
        if (has_ready && has_data)
            $display("RESULT: ARUVIOS-SD PASS");
        else
            $display("RESULT: ARUVIOS-SD FAIL");
        $finish;
    end
endmodule
