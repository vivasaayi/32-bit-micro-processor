// PS/2 keyboard SoC-integration test: firmware (fpga/kbd_test.s) echoes each
// received scan code to the UART as hex. Drive PS/2 frames for H, I, Enter and
// check the echoed codes (33 43 5A). Isolates the RTL keyboard path from the OS.

`timescale 1ns/1ps

module tb_aruvix_kbd;
    reg clk = 0, rst_n_btn = 1, ps2c = 1, ps2d = 1;
    wire [7:0] led; wire uart_tx_pin;
    integer i, b;
    localparam integer BAUD = 115200, BIT_NS = 1000000000/BAUD;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(1'b1), .ps2_clk_pin(ps2c), .ps2_dat_pin(ps2d),
        .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .vid_de(), .vid_hsync(), .vid_vsync(), .vid_red(), .vid_green(), .vid_blue()
    );
    always #20 clk = ~clk;

    localparam integer PER = 8000;
    task ps2_bit(input bv);
        begin ps2d = bv; ps2c = 1; #(PER/4); ps2c = 0; #(PER/2); ps2c = 1; #(PER/4); end
    endtask
    task send_ps2(input [7:0] bt);
        integer k; reg par; begin
            par = ~(^bt); ps2_bit(1'b0);
            for (k=0;k<8;k=k+1) ps2_bit(bt[k]);
            // Wide inter-frame gap so the (UART-echoing) consumer reads each scan
            // code before the next arrives — the 1-byte register drops on overrun.
            ps2_bit(par); ps2_bit(1'b1); #(PER*60);
        end
    endtask

    reg [7:0] ub [0:255]; integer un = 0; reg [7:0] uc;
    initial begin
        forever begin
            @(negedge uart_tx_pin); #(BIT_NS/2 + BIT_NS);
            uc = 0; for (b=0;b<8;b=b+1) begin uc[b]=uart_tx_pin; #(BIT_NS); end
            if (un<256) ub[un]=uc; un=un+1; #(BIT_NS/2);
        end
    end

    initial begin
        for (i=0;i<32768;i=i+1) dut.ram_i.mem[i]=32'h0;
        $readmemh("fpga/kbd_test.hex", dut.ram_i.mem, 32'h8000/4);
        rst_n_btn = 0; #400; rst_n_btn = 1;
        #120000;                 // power-on reset

        send_ps2(8'h33); send_ps2(8'h43); send_ps2(8'h5A); // H, I, Enter
        #400000;                 // let the UART drain

        $write("=== PS/2 SoC firmware: scancodes echoed = \"");
        for (b=0;b<un;b=b+1) if (ub[b]>=32 && ub[b]<127) $write("%c", ub[b]);
        $write("\"\n");
        // expect "33 43 5A "
        if (un >= 9 && ub[0]=="3" && ub[1]=="3" && ub[3]=="4" && ub[4]=="3"
                    && ub[6]=="5" && ub[7]=="A")
            $display("RESULT: KBD-SOC PASS");
        else
            $display("RESULT: KBD-SOC FAIL");
        $finish;
    end
endmodule
