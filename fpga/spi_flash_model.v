// Behavioral SPI NOR flash model (mode 0, MSB first) — simulation only.
//
// Models just enough of a 25-series serial flash to bring up the AruviX SPI
// master and boot code:
//   0x9F  JEDEC ID   -> streams 3 ID bytes (default Winbond-ish EF 40 18)
//   0x03  READ DATA  -> 3 address bytes, then streams memory bytes from `addr`
// Anything else is ignored (MISO stays 0). Contents come from INIT_FILE
// ($readmemh, one hex byte per line) so a testbench can preload a boot image.
//
// Protocol timing (SPI mode 0): the master drives MOSI on the falling edge and
// samples on the rising edge, so this slave samples MOSI on the rising edge and
// drives MISO on the falling edge (ready for the master's next rising edge).

`timescale 1ns/1ps

module spi_flash_model #(
    parameter         INIT_FILE = "",
    parameter integer SIZE      = 65536
) (
    input  wire cs_n,
    input  wire sclk,
    input  wire mosi,
    output wire miso
);
    reg [7:0] mem [0:SIZE-1];
    integer   i;
    initial begin
        for (i = 0; i < SIZE; i = i + 1) mem[i] = 8'h00;
        if (INIT_FILE != "") $readmemh(INIT_FILE, mem);
    end

    // JEDEC ID bytes (manufacturer, memory type, capacity).
    reg [7:0] id0 = 8'hEF, id1 = 8'h40, id2 = 8'h18;

    localparam ST_CMD  = 3'd0,
               ST_ADDR = 3'd1,
               ST_DATA = 3'd2,
               ST_ID   = 3'd3,
               ST_IGN  = 3'd4;

    reg [2:0]  state;
    reg [2:0]  bitcnt;     // bit index within the current byte (MSB=7 first)
    reg [7:0]  inbyte;     // bits sampled from MOSI
    reg [7:0]  outbyte;    // bits being shifted out on MISO
    reg [23:0] addr;
    reg [1:0]  bytecnt;    // address-byte / id-byte counter
    reg        miso_reg;

    assign miso = cs_n ? 1'b0 : miso_reg;

    // Chip-select deassert resets the transaction.
    always @(posedge cs_n) begin
        state    <= ST_CMD;
        bitcnt   <= 3'd0;
        bytecnt  <= 2'd0;
        miso_reg <= 1'b0;
    end

    // Sample MOSI on the rising edge; assemble bytes and drive the state machine.
    always @(posedge sclk) begin
        if (!cs_n) begin
            inbyte <= {inbyte[6:0], mosi};
            if (bitcnt == 3'd7) begin
                bitcnt <= 3'd0;
                process_byte({inbyte[6:0], mosi});
            end else begin
                bitcnt <= bitcnt + 3'd1;
            end
        end
    end

    // Drive the next MISO bit on the falling edge (so the master samples it on
    // its next rising edge). outbyte was loaded at the prior byte boundary.
    always @(negedge sclk) begin
        if (!cs_n) begin
            miso_reg <= outbyte[7];
            outbyte  <= {outbyte[6:0], 1'b0};
        end
    end

    // Advance the command/address/data state machine on each completed byte and
    // preload `outbyte` for the byte the master will clock next.
    task process_byte(input [7:0] b);
        begin
            case (state)
                ST_CMD: begin
                    bytecnt <= 2'd0;
                    case (b)
                        8'h03: begin state <= ST_ADDR; end          // READ
                        8'h9F: begin state <= ST_ID; outbyte <= id0; bytecnt <= 2'd1; end
                        default: state <= ST_IGN;
                    endcase
                end
                ST_ADDR: begin
                    addr <= {addr[15:0], b};                        // shift in 24-bit addr
                    if (bytecnt == 2'd2) begin
                        // 3rd address byte done: preload first data byte.
                        outbyte <= mem[{addr[15:0], b}];
                        addr    <= {addr[15:0], b} + 24'd1;
                        state   <= ST_DATA;
                    end else begin
                        bytecnt <= bytecnt + 2'd1;
                    end
                end
                ST_DATA: begin
                    outbyte <= mem[addr];                           // stream next byte
                    addr    <= addr + 24'd1;
                end
                ST_ID: begin
                    outbyte <= (bytecnt == 2'd1) ? id1 :
                               (bytecnt == 2'd2) ? id2 : 8'h00;
                    bytecnt <= bytecnt + 2'd1;
                end
                default: outbyte <= 8'h00;
            endcase
        end
    endtask
endmodule
