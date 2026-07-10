// Standalone-computer test: AruviOS reads a PS/2 keyboard and shows the typed
// text on the HDMI screen. Boot AruviOS, type "term" over the UART to enter the
// terminal, then drive PS/2 scan codes for H, I, Enter. We sample the video
// output at character row 2 and confirm "HI" rendered — keyboard in, monitor out,
// no host needed for the typing itself.
//
//   AruviOS/kernel-rv32/build_soc.sh
//   iverilog -g2012 -o term.vvp fpga/tb_aruvios_term.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v \
//        AruviCore/io/spi_master.v AruviCore/io/video_timing.v \
//        AruviCore/io/text_vram.v AruviCore/io/ps2_kbd.v
//   vvp term.vvp

`timescale 1ns/1ps

module tb_aruvios_term;
    reg clk = 0, rst_n_btn = 1, rx = 1, ps2c = 1, ps2d = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    wire vid_de, vid_hsync, vid_vsync;
    wire [7:0] vid_red, vid_green, vid_blue;
    integer i, x, y, b;

    localparam integer BAUD = 115200;
    localparam integer BIT_NS = 1000000000 / BAUD;
    localparam integer COLS = 80;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD),
                 .FONT_FILE("fpga/fontrom.hex")) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(rx), .ps2_clk_pin(ps2c), .ps2_dat_pin(ps2d),
        .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .vid_de(vid_de), .vid_hsync(vid_hsync), .vid_vsync(vid_vsync),
        .vid_red(vid_red), .vid_green(vid_green), .vid_blue(vid_blue)
    );

    always #20 clk = ~clk; // 25 MHz

    // ---- UART TX -> host (drive "term\r") ----
    task send_byte(input [7:0] bb);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);
            for (k = 0; k < 8; k = k + 1) begin rx = bb[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS); #(BIT_NS*3);
        end
    endtask
    task send_str(input [8*8-1:0] s, input integer n);
        integer j; begin
            for (j = 0; j < n; j = j + 1) send_byte(s[8*(n-1-j) +: 8]);
            send_byte(8'h0d);
        end
    endtask

    // ---- PS/2 keyboard frames ----
    localparam integer PER = 8000; // ~125 kHz PS/2 clock
    task ps2_bit(input bit_v);
        begin
            ps2d = bit_v; ps2c = 1; #(PER/4);
            ps2c = 0; #(PER/2);
            ps2c = 1; #(PER/4);
        end
    endtask
    task send_ps2(input [7:0] bt);
        integer k; reg par; begin
            par = ~(^bt);
            ps2_bit(1'b0);
            for (k = 0; k < 8; k = k + 1) ps2_bit(bt[k]);
            ps2_bit(par);
            ps2_bit(1'b1);
            #(PER*60);   // wide gap: the 1-byte kbd register drops on overrun
        end
    endtask

    // ---- UART prompt detection ----
    reg [7:0] last0 = 0, last1 = 0, uch;
    reg prompt_seen = 0; integer ub;
    initial begin
        forever begin
            @(negedge uart_tx_pin);
            #(BIT_NS/2 + BIT_NS);
            uch = 0;
            for (ub = 0; ub < 8; ub = ub + 1) begin uch[ub] = uart_tx_pin; #(BIT_NS); end
            last1 = last0; last0 = uch;
            if (last1 == "$" && last0 == " ") prompt_seen = 1'b1;
            if (utxn < 512) begin utxbuf[utxn] = uch; utxn = utxn + 1; end
            #(BIT_NS/2);
        end
    end
    reg [7:0] utxbuf [0:511];
    integer   utxn = 0;

    // ---- video sampling of character row 2 (pixel rows 16..23) ----
    reg [7:0] fontchk [0:256*8-1];
    reg [7:0] exptext [0:1];
    localparam integer RGN_W = 16; // 2 chars
    reg cap [0:7][0:RGN_W-1];
    reg [7:0] fch, frow; reg expbit; integer gx, gy, errors;

    initial begin
        $readmemh("fpga/fontrom.hex", fontchk);
        exptext[0]="H"; exptext[1]="I";
        errors = 0;

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        // wait for shell prompt
        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] shell up; entering term");

        prompt_seen = 1'b0;
        begin : enter_term
            integer utxn0, prev, stable;
            utxn0 = utxn;
            send_str("term", 4);
            // The "[term]..." banner prints only AFTER the ~40 ms VRAM clear, so
            // first wait for the UART count to grow well past the command echo
            // (i.e. into the banner) — NOT during the clear's silence, where an
            // early idle-detect would make us type before term reads.
            while (utxn < utxn0 + 40) @(posedge clk);
            // then wait for the banner to finish and the read loop to go idle
            prev = -1; stable = 0;
            while (stable < 60000) begin
                @(posedge clk);
                if (utxn != prev) begin prev = utxn; stable = 0; end
                else stable = stable + 1;
            end
        end
        $display("[tb] term idle in read loop; typing on PS/2");

        // type H, I on the PS/2 keyboard, then Esc to exit
        send_ps2(8'h33);       // H
        send_ps2(8'h43);       // I
        send_ps2(8'h76);       // Esc -> exits term

        // wait for term to exit back to the shell
        i = 0;
        while (!prompt_seen && i < 4_000_000) begin @(posedge clk); i = i + 1; end

        // sample the next frame's char row 2 (pixel rows 16..23)
        @(posedge clk);
        while (!(dut.text_i.timing.hcnt == 0 && dut.text_i.timing.vcnt == 0))
            @(posedge clk);
        // "HI" is on console row 1 (row 0 = "ARUVIOS TERMINAL" banner): pixels 8..15
        while (dut.text_i.timing.vcnt < 16) begin
            x = dut.text_i.timing.hcnt;
            y = dut.text_i.timing.vcnt;
            if (y >= 8 && y < 16 && x >= 2 && x < RGN_W+2) cap[y-8][x-2] = (vid_red != 8'h00); // -2: pixel pipeline latency
            @(posedge clk);
        end

        for (y = 0; y < 8; y = y + 1)
            for (x = 0; x < RGN_W; x = x + 1) begin
                fch    = exptext[x/8];
                gy     = y; gx = x % 8;
                frow   = fontchk[fch*8 + gy];
                expbit = frow[7 - gx];
                if (cap[y][x] !== expbit) errors = errors + 1;
            end

        $write("UART transcript: \"");
        for (b = 0; b < utxn; b = b + 1)
            if (utxbuf[b] >= 32 && utxbuf[b] < 127) $write("%c", utxbuf[b]);
            else if (utxbuf[b] == 8'h0a) $write("\\n"); else $write("\\x%02x", utxbuf[b]);
        $write("\"\n");

        $display("=== AruviOS terminal: typed \"HI\" on PS/2 -> HDMI ===");
        for (y = 0; y < 8; y = y + 1) begin
            $write("  ");
            for (x = 0; x < RGN_W; x = x + 1) $write("%s", cap[y][x] ? "#" : " ");
            $write("\n");
        end
        $display("per-pixel mismatches vs \"HI\": %0d", errors);
        if (errors == 0)
            $display("RESULT: ARUVIOS-TERM PASS");
        else
            $display("RESULT: ARUVIOS-TERM FAIL");
        $finish;
    end
endmodule
