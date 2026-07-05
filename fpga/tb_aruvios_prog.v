// AruviOS user-program test: boot AruviOS on the synth SoC, then type "sort" to
// run a C program (compiled by AruviCompiler, linked low for the SoC) as a
// process. The program does ALL its I/O via `ecall` syscalls — so this proves
// the core's new synchronous ecall-trap path + the OS trap handler + process
// enter/exit, on top of the UART HAL. The sorted output is the correctness
// oracle: insertion-sort of {5,2,9,1,5,6,3,8} must print "1 2 3 5 5 6 8 9".
//
//   AruviOS/kernel-rv32/build_user_progs_soc.sh    # -> src/progs/soc/*.bin
//   AruviOS/kernel-rv32/build_soc.sh               # -> fpga/aruvios.hex
//   iverilog -g2012 -o prog.vvp fpga/tb_aruvios_prog.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v
//   vvp prog.vvp

`timescale 1ns/1ps

module tb_aruvios_prog;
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

    task send_byte(input [7:0] b);
        integer k;
        begin
            rx = 1'b0; #(BIT_NS);
            for (k = 0; k < 8; k = k + 1) begin rx = b[k]; #(BIT_NS); end
            rx = 1'b1; #(BIT_NS);
            #(BIT_NS*3);
        end
    endtask

    // capture TX bytes + detect the "$ " prompt
    reg [7:0] txbuf [0:4095];
    integer   txn = 0, b;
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

    // substring search over the captured buffer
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

    reg has_sorted, has_before;
    reg [7:0] cmd [0:4];
    initial begin
        cmd[0]="s"; cmd[1]="o"; cmd[2]="r"; cmd[3]="t"; cmd[4]=8'h0d;  // "sort\r"

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        // wait for the shell prompt
        i = 0;
        while (!prompt_seen && i < 8_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] prompt after banner (%0d TX bytes)", txn);

        // type "sort" + CR to launch the program
        for (i = 0; i < 5; i = i + 1) send_byte(cmd[i]);

        // let the program compute + print via ecall, and return to the shell
        prompt_seen = 1'b0;
        i = 0;
        while (!prompt_seen && i < 6_000_000) begin @(posedge clk); i = i + 1; end
        repeat (40000) @(posedge clk);

        $display("=== AruviOS user program (sort) on AruviX SoC ===");
        $write("TX transcript (%0d bytes):\n----\n", txn);
        for (b = 0; b < txn && b < 4096; b = b + 1) begin
            if (txbuf[b] == 8'h0d) ;
            else if (txbuf[b] >= 32 && txbuf[b] < 127) $write("%c", txbuf[b]);
            else if (txbuf[b] == 8'h0a) $write("\n");
            else $write("\\x%02x", txbuf[b]);
        end
        $write("\n----\n");

        find("1 2 3 5 5 6 8 9", 15, has_sorted);
        find("before:", 7, has_before);
        $display("saw before-line=%b  sorted-output=%b  returned-to-prompt=%b",
                 has_before, has_sorted, prompt_seen);
        // Pass: the program ran (printed its "before:" line), computed the correct
        // sorted sequence (proving ecall putchar/putint worked), and exited back
        // to the shell prompt (proving syscall 93 / process teardown worked).
        if (has_before && has_sorted && prompt_seen)
            $display("RESULT: ARUVIOS-PROG PASS");
        else
            $display("RESULT: ARUVIOS-PROG FAIL");
        $finish;
    end
endmodule
