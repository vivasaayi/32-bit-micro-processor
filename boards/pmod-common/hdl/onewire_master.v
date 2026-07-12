// ===========================================================================
// onewire_master.v - 1-Wire master, standard speed (Maxim timing)
//
// Purpose:   Shared 1-Wire engine for the AruviX PMOD module lines
//            (DS18B20-class temperature modules, iButton, etc).
// Consumers: any pmod-* top needing 1-Wire.
//
// Parameters:
//   CLK_HZ  system clock frequency in Hz (default 25_000_000; must be an
//           integer multiple of 1 MHz for exact microsecond timing)
//
// Commands (cmd, latched when valid & ready):
//   0 RESET       reset/presence pulse; updates 'presence' output
//   1 WRITE_BIT   sends wr_byte[0]
//   2 READ_BIT    samples one bit -> rd_byte = {7'b0,bit}, rd_valid pulse
//   3 WRITE_BYTE  sends wr_byte, LSB first
//   4 READ_BYTE   reads 8 bits LSB first -> rd_byte, rd_valid pulse
// Completion is signalled by ready returning high.
//
// Ports:
//   clk      in         system clock
//   rst_n    in         synchronous active-low reset
//   cmd      in  [2:0]  operation code (above)
//   wr_byte  in  [7:0]  write data (bit ops use bit 0)
//   valid    in         command valid (valid/ready handshake)
//   ready    out        high when idle; command accepted when valid & ready
//   presence out        1 = device answered the last RESET
//   rd_byte  out [7:0]  read data
//   rd_valid out        1-clk pulse after READ_BIT / READ_BYTE
//   dq_i     in         bus sense (asynchronous; 2-FF synchronized)
//   dq_oe    out        open-drain enable: 1 drives the bus LOW only
//
// Standard-speed timing: reset low 480 us, presence sampled 70 us after
// release, 480 us total recovery; write-1 low 6 us, write-0 low 60 us,
// slot 70 us; read low 6 us, sample at 12 us from slot start; 5 us
// inter-slot recovery.
// ===========================================================================
`timescale 1ns/1ps
module onewire_master #(
  parameter integer CLK_HZ = 25_000_000
) (
  input  wire       clk,
  input  wire       rst_n,
  input  wire [2:0] cmd,
  input  wire [7:0] wr_byte,
  input  wire       valid,
  output wire       ready,
  output reg        presence,
  output reg  [7:0] rd_byte,
  output reg        rd_valid,
  input  wire       dq_i,
  output reg        dq_oe
);
  localparam integer US = CLK_HZ / 1_000_000;

  // timing in microseconds (parameters over magic numbers)
  localparam integer T_RST_LOW  = 480; // reset low time
  localparam integer T_PRES     = 70;  // presence sample after release
  localparam integer T_RST_HIGH = 480; // recovery after release
  localparam integer T_W1_LOW   = 6;   // write-1 low time
  localparam integer T_W0_LOW   = 60;  // write-0 low time
  localparam integer T_RD_LOW   = 6;   // read-slot low time
  localparam integer T_RD_SAMP  = 12;  // read sample point from slot start
  localparam integer T_SLOT     = 70;  // total bit-slot time
  localparam integer T_REC      = 5;   // inter-slot recovery

  localparam [2:0] C_RESET  = 3'd0, C_WBIT = 3'd1, C_RBIT = 3'd2,
                   C_WBYTE  = 3'd3, C_RBYTE = 3'd4;
  localparam [1:0] S_IDLE = 2'd0, S_RESET = 2'd1, S_SLOT = 2'd2, S_REC = 2'd3;

  // 2-FF synchronizer on the async bus input
  reg [1:0] sync;
  wire dq_s = sync[1];

  reg [1:0]  st;
  reg [31:0] tcnt;        // microsecond-tick counter within phase
  reg [3:0]  bits_left;
  reg        is_read;
  reg        byte_op;
  reg        cur_bit;
  reg [7:0]  sh;

  assign ready = (st == S_IDLE);

  wire [31:0] t_low  = is_read ? T_RD_LOW*US : (cur_bit ? T_W1_LOW*US : T_W0_LOW*US);
  wire [31:0] t_samp = T_RD_SAMP*US;

  always @(posedge clk) begin
    if (!rst_n) begin
      sync <= 2'b11; st <= S_IDLE; tcnt <= 32'd0; bits_left <= 4'd0;
      is_read <= 1'b0; byte_op <= 1'b0; cur_bit <= 1'b0; sh <= 8'h00;
      presence <= 1'b0; rd_byte <= 8'h00; rd_valid <= 1'b0; dq_oe <= 1'b0;
    end else begin
      sync <= {sync[0], dq_i};
      rd_valid <= 1'b0;
      case (st)
        S_IDLE: begin
          dq_oe <= 1'b0;
          tcnt  <= 32'd0;
          if (valid) begin
            case (cmd)
              C_RESET: begin
                st <= S_RESET; dq_oe <= 1'b1;
              end
              C_WBIT: begin
                st <= S_SLOT; dq_oe <= 1'b1; is_read <= 1'b0; byte_op <= 1'b0;
                cur_bit <= wr_byte[0]; bits_left <= 4'd1;
              end
              C_RBIT: begin
                st <= S_SLOT; dq_oe <= 1'b1; is_read <= 1'b1; byte_op <= 1'b0;
                bits_left <= 4'd1; sh <= 8'h00;
              end
              C_WBYTE: begin
                st <= S_SLOT; dq_oe <= 1'b1; is_read <= 1'b0; byte_op <= 1'b1;
                sh <= wr_byte; cur_bit <= wr_byte[0]; bits_left <= 4'd8;
              end
              C_RBYTE: begin
                st <= S_SLOT; dq_oe <= 1'b1; is_read <= 1'b1; byte_op <= 1'b1;
                bits_left <= 4'd8; sh <= 8'h00;
              end
              default: ;
            endcase
          end
        end

        S_RESET: begin
          tcnt <= tcnt + 32'd1;
          if (tcnt == T_RST_LOW*US - 1)
            dq_oe <= 1'b0;                                  // release
          if (tcnt == (T_RST_LOW + T_PRES)*US - 1)
            presence <= ~dq_s;                              // presence sample
          if (tcnt == (T_RST_LOW + T_RST_HIGH)*US - 1)
            st <= S_IDLE;
        end

        S_SLOT: begin
          tcnt <= tcnt + 32'd1;
          if (tcnt == t_low - 1)
            dq_oe <= 1'b0;                                  // release
          if (is_read && tcnt == t_samp - 1)
            sh <= {dq_s, sh[7:1]};                          // LSB first
          if (tcnt == T_SLOT*US - 1) begin
            tcnt <= 32'd0;
            if (bits_left == 4'd1) begin
              if (is_read) begin
                rd_byte  <= byte_op ? sh : {7'b0, sh[7]};
                rd_valid <= 1'b1;
              end
              st <= S_REC;
            end else begin
              bits_left <= bits_left - 4'd1;
              sh        <= is_read ? sh : {1'b0, sh[7:1]};
              cur_bit   <= is_read ? cur_bit : sh[1];
              dq_oe     <= 1'b1;                            // next slot
            end
          end
        end

        default: begin  // S_REC: inter-op recovery, bus released
          tcnt <= tcnt + 32'd1;
          if (tcnt == T_REC*US - 1) st <= S_IDLE;
        end
      endcase
    end
  end
endmodule
