// AruviOS-on-SoC boot test: load the real AruviOS kernel (built for the
// aruvix-soc HAL) into the synthesizable SoC's block RAM, boot it, and prove
// the full HAL round-trip over the *real* UART:
//   1. the kernel prints its banner + shell prompt on uart_tx_pin (TX HAL),
//   2. we type "echo hi\r" into uart_rx_pin (RX HAL),
//   3. the shell echoes the line, dispatches the command, prints "hi" + prompt.
//
// This is the milestone: AruviOS boots and takes typed input on our own silicon
// (in sim) instead of QEMU. Build the image first:
//   AruviOS/kernel-rv32/build_soc.sh          # -> fpga/aruvios.hex
//   iverilog -g2012 -o os.vvp fpga/tb_aruvios_soc.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v
//   vvp os.vvp

`timescale 1ns/1ps

module tb_aruvios_soc;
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

    // ── drive one 8N1 byte into the RX pin ──
    task send_byte(input [7:0] b);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);                                   // start
            for (k = 0; k < 8; k = k + 1) begin rx = b[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS);                                   // stop
            #(BIT_NS*3);                                            // inter-frame idle
        end
    endtask

    // ── capture every byte the kernel transmits, into a big buffer ──
    reg [7:0] txbuf [0:4095];
    integer   txn = 0, b;
    reg [7:0] ch;
    reg [7:0] last0 = 8'h00, last1 = 8'h00;   // rolling last-two for prompt detect
    reg       prompt_seen = 1'b0;
    initial begin
        forever begin
            @(negedge uart_tx_pin);
            #(BIT_NS/2 + BIT_NS);              // into the middle of bit 0
            ch = 8'h00;
            for (b = 0; b < 8; b = b + 1) begin ch[b] = uart_tx_pin; #(BIT_NS); end
            if (txn < 4096) txbuf[txn] = ch;
            txn = txn + 1;
            last1 = last0; last0 = ch;
            if (last1 == "$" && last0 == " ") prompt_seen = 1'b1;   // shell prompt
            #(BIT_NS/2);
        end
    end

    // ── count occurrences of a pattern in the captured TX buffer ──
    task count_occ(input [8*24-1:0] pat, input integer plen, output integer cnt);
        integer p, q; reg ok;
        begin
            cnt = 0;
            for (p = 0; p + plen <= txn && p < 4096; p = p + 1) begin
                ok = 1'b1;
                for (q = 0; q < plen; q = q + 1)
                    if (txbuf[p + q] !== pat[8*(plen-1-q) +: 8]) ok = 1'b0;
                if (ok) cnt = cnt + 1;
            end
        end
    endtask

    // Type "echo ZZ\r": the shell echoes the input line ("echo ZZ"), then the
    // echo command prints "ZZ" on its own. So "ZZ" must appear TWICE and a
    // second "$ " prompt must follow — that only happens if the CR was received
    // AND the command was dispatched. "ZZ" is not a substring of any banner text.
    integer c_banner, c_platform, c_zz, c_prompt;
    reg [7:0] cmd [0:7];
    initial begin
        // NB: use 8'h0d for CR — iverilog does not treat "\r" as an escape
        // (only \n \t \\ \" \ddd are defined), so "\r" would send 'r' (0x72).
        cmd[0]="e"; cmd[1]="c"; cmd[2]="h"; cmd[3]="o"; cmd[4]=" ";
        cmd[5]="Z"; cmd[6]="Z"; cmd[7]=8'h0d;

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        // Wait for the shell prompt "$ " (banner + BSS-zero take a while at
        // core_clk = 3.125 MHz), with a hard cap so a hang still terminates.
        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] prompt_seen=%b after banner (%0d TX bytes)", prompt_seen, txn);

        // Type "echo ZZ<CR>" and let the shell echo + dispatch it.
        for (i = 0; i < 8; i = i + 1) send_byte(cmd[i]);

        // Let the response drain.
        for (i = 0; i < 2_000_000 && txn < 4096; i = i + 1) @(posedge clk);
        repeat (20000) @(posedge clk);

        $display("=== AruviOS on AruviX SoC ===");
        $write("TX transcript (%0d bytes):\n----\n", txn);
        for (b = 0; b < txn && b < 4096; b = b + 1) begin
            if (txbuf[b] == 8'h0d) ; // swallow CR for readability
            else if (txbuf[b] >= 32 && txbuf[b] < 127) $write("%c", txbuf[b]);
            else if (txbuf[b] == 8'h0a) $write("\n");
            else $write("\\x%02x", txbuf[b]);
        end
        $write("\n----\n");

        count_occ("AruviX HobbyOS", 14, c_banner);
        count_occ("AruviX SoC (ECP5)", 17, c_platform);
        count_occ("ZZ", 2, c_zz);
        count_occ("$ ", 2, c_prompt);

        $display("banner=%0d  platform=%0d  ZZ_occurrences=%0d  prompts=%0d",
                 c_banner, c_platform, c_zz, c_prompt);
        // Pass requires: banner + platform string present, the input line echoed
        // AND the echo command's own output (ZZ twice), and a 2nd prompt after
        // dispatch — i.e. the full RX -> shell -> command -> TX round trip.
        if (c_banner >= 1 && c_platform >= 1 && c_zz >= 2 && c_prompt >= 2)
            $display("RESULT: ARUVIOS-SOC PASS");
        else
            $display("RESULT: ARUVIOS-SOC FAIL");
        $finish;
    end
endmodule
