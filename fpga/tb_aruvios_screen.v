// AruviOS -> HDMI screen test: boot AruviOS, type "screen ARUVIX" over the UART,
// and confirm the OS's video driver wrote it into the text VRAM by sampling the
// video output and checking the rendered glyphs. End-to-end proof that AruviOS
// can draw text to a monitor, not just the serial console.
//
//   AruviOS/kernel-rv32/build_soc.sh                 # -> fpga/aruvios.hex
//   iverilog -g2012 -o scr.vvp fpga/tb_aruvios_screen.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v \
//        AruviCore/io/spi_master.v AruviCore/io/video_timing.v AruviCore/io/text_vram.v
//   vvp scr.vvp

`timescale 1ns/1ps

module tb_aruvios_screen;
    reg clk = 0, rst_n_btn = 1, rx = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    wire vid_de, vid_hsync, vid_vsync;
    wire [7:0] vid_red, vid_green, vid_blue;
    integer i, x, y, b;

    localparam integer BAUD   = 115200;
    localparam integer BIT_NS = 1000000000 / BAUD;
    localparam integer COLS   = 80;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD),
                 .FONT_FILE("fpga/fontrom.hex")) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(rx), .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .vid_de(vid_de), .vid_hsync(vid_hsync), .vid_vsync(vid_vsync),
        .vid_red(vid_red), .vid_green(vid_green), .vid_blue(vid_blue)
    );

    always #20 clk = ~clk; // 25 MHz

    task send_byte(input [7:0] bb);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);
            for (k = 0; k < 8; k = k + 1) begin rx = bb[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS); #(BIT_NS*3);
        end
    endtask

    task send_str(input [8*16-1:0] s, input integer n);
        integer j;
        begin
            for (j = 0; j < n; j = j + 1) send_byte(s[8*(n-1-j) +: 8]);
            send_byte(8'h0d);
        end
    endtask

    // UART prompt detection
    reg [7:0] last0 = 0, last1 = 0, ch2;
    reg prompt_seen = 0;
    integer bb2;
    initial begin
        forever begin
            @(negedge uart_tx_pin);
            #(BIT_NS/2 + BIT_NS);
            ch2 = 0;
            for (bb2 = 0; bb2 < 8; bb2 = bb2 + 1) begin ch2[bb2] = uart_tx_pin; #(BIT_NS); end
            last1 = last0; last0 = ch2;
            if (last1 == "$" && last0 == " ") prompt_seen = 1'b1;
            #(BIT_NS/2);
        end
    end

    reg [7:0] fontchk [0:256*8-1];
    reg [7:0] exptext [0:6];
    localparam integer RGN_W = 56, RGN_H = 8;
    reg cap [0:RGN_H-1][0:RGN_W-1];
    reg [7:0] fch, frow; reg expbit; integer gx, gy, errors;

    initial begin
        $readmemh("fpga/fontrom.hex", fontchk);
        exptext[0]="A"; exptext[1]="R"; exptext[2]="U"; exptext[3]="V";
        exptext[4]="I"; exptext[5]="X"; exptext[6]=" ";
        errors = 0;

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        // wait for the shell prompt
        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] shell prompt up");

        // type "screen ARUVIX"
        prompt_seen = 1'b0;
        send_str("screen ARUVIX", 13);

        // wait for the command to finish (next prompt)
        i = 0;
        while (!prompt_seen && i < 4_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] command done; sampling video");

        // sample the next frame's top-left region
        @(posedge clk);
        while (!(dut.text_i.timing.hcnt == 0 && dut.text_i.timing.vcnt == 0))
            @(posedge clk);
        while (dut.text_i.timing.vcnt < RGN_H) begin
            x = dut.text_i.timing.hcnt;
            y = dut.text_i.timing.vcnt;
            if (y < RGN_H && x >= 2 && x < RGN_W+2) cap[y][x-2] = (vid_red != 8'h00); // -2: pixel pipeline latency
            @(posedge clk);
        end

        for (y = 0; y < RGN_H; y = y + 1)
            for (x = 0; x < RGN_W; x = x + 1) begin
                fch    = exptext[x/8];
                gy     = y % 8; gx = x % 8;
                frow   = fontchk[fch*8 + gy];
                expbit = frow[7 - gx];
                if (cap[y][x] !== expbit) errors = errors + 1;
            end

        $display("=== AruviOS drew to the HDMI text screen ===");
        for (y = 0; y < RGN_H; y = y + 1) begin
            $write("  ");
            for (x = 0; x < RGN_W; x = x + 1) $write("%s", cap[y][x] ? "#" : " ");
            $write("\n");
        end
        $display("per-pixel mismatches vs \"ARUVIX\": %0d", errors);
        if (errors == 0)
            $display("RESULT: ARUVIOS-SCREEN PASS");
        else
            $display("RESULT: ARUVIOS-SCREEN FAIL");
        $finish;
    end
endmodule
