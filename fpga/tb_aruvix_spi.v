// SPI bring-up test: the CPU drives the SoC's SPI master to talk to a behavioral
// SPI NOR flash. Firmware (fpga/spi_read.s) reads the JEDEC ID then 4 data bytes
// from flash offset 0 and echoes all 7 on the UART; we check them against the
// flash model (ID EF 40 18) and its preloaded image (S P I ! at offset 0).
//
//   fpga/gen_firmware.sh fpga/spi_read.s fpga/spi_read.hex
//   iverilog -g2012 -o spi.vvp fpga/tb_aruvix_spi.v fpga/aruvix_soc.v \
//        fpga/spi_flash_model.v AruviCore/cpu/*.v AruviCore/memory/ram.v \
//        AruviCore/io/gpio.v AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v \
//        AruviCore/io/mtimer.v AruviCore/io/spi_master.v
//   vvp spi.vvp

`timescale 1ns/1ps

module tb_aruvix_spi;
    reg clk = 0, rst_n_btn = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    wire spi_sclk, spi_mosi, spi_miso, spi_cs_n;
    integer i, b;

    localparam integer BAUD   = 115200;
    localparam integer BIT_NS = 1000000000 / BAUD;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(1'b1),
        .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(spi_sclk), .spi_mosi(spi_mosi),
        .spi_miso(spi_miso), .spi_cs_n(spi_cs_n)
    );

    spi_flash_model #(.INIT_FILE("fpga/spi_flash.hex")) flash (
        .cs_n(spi_cs_n), .sclk(spi_sclk), .mosi(spi_mosi), .miso(spi_miso)
    );

    always #20 clk = ~clk; // 25 MHz

    // capture UART TX bytes
    reg [7:0] rxb [0:31];
    integer   rxn = 0;
    reg [7:0] ch;
    initial begin
        forever begin
            @(negedge uart_tx_pin);
            #(BIT_NS/2 + BIT_NS);
            ch = 8'h00;
            for (b = 0; b < 8; b = b + 1) begin ch[b] = uart_tx_pin; #(BIT_NS); end
            if (rxn < 32) rxb[rxn] = ch;
            rxn = rxn + 1;
            #(BIT_NS/2);
        end
    end

    reg [7:0] want [0:6];
    reg ok;
    initial begin
        want[0]=8'hEF; want[1]=8'h40; want[2]=8'h18;         // JEDEC ID
        want[3]="S"; want[4]="P"; want[5]="I"; want[6]="!"; // flash data

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/spi_read.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        // run until the CPU halts (ebreak) or a timeout
        i = 0;
        while (!dut.halted && i < 2_000_000) begin @(posedge clk); i = i + 1; end
        #150000;   // let the final UART byte finish (> one byte time at 115200)

        $display("=== AruviX SPI flash read ===");
        $write("bytes read (%0d): ", rxn);
        for (b = 0; b < rxn && b < 32; b = b + 1) $write("%02x ", rxb[b]);
        $write("\n");

        ok = (rxn == 7);
        for (b = 0; b < 7; b = b + 1)
            if (rxb[b] !== want[b]) ok = 1'b0;

        if (dut.halted && ok)
            $display("RESULT: SPI PASS (JEDEC EF 40 18, data \"SPI!\")");
        else
            $display("RESULT: SPI FAIL");
        $finish;
    end
endmodule
