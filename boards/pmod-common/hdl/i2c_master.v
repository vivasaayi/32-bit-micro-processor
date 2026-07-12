// ===========================================================================
// i2c_master.v - I2C master, command-driven, clock stretching + repeated START
//
// Purpose:   Shared I2C engine for the AruviX PMOD module lines
//            (EEPROM/sensor/RTC module tops).
// Consumers: any pmod-* top needing I2C.
//
// Parameters:
//   CLK_HZ  system clock frequency in Hz          (default 25_000_000)
//   SCL_HZ  target SCL frequency                  (default 100_000)
//
// Command interface (latched when valid & ready):
//   cmd = 0 START  generate (repeated) START; legal from bus idle or
//                  between bytes (SCL held low), giving a repeated START
//   cmd = 1 WRITE  send wr_byte MSB first, sample ACK -> ack_error
//   cmd = 2 READ   receive a byte -> rd_byte/rd_valid; master drives the
//                  ACK bit: send_ack=1 ACK (more bytes), 0 NAK (last byte)
//   cmd = 3 STOP   generate STOP, release the bus
// Completion is signalled by ready returning high. Between commands the
// master holds SCL low, so a transaction is any command sequence.
//
// Ports:
//   clk       in         system clock
//   rst_n     in         synchronous active-low reset
//   cmd       in  [1:0]  command code (above)
//   wr_byte   in  [7:0]  write data
//   send_ack  in         READ: 1 = ACK (request more), 0 = NAK (last)
//   valid     in         command valid (valid/ready handshake)
//   ready     out        high when idle between commands
//   rd_byte   out [7:0]  read data
//   rd_valid  out        1-clk pulse after READ completes
//   ack_error out        1 if the last WRITE was not ACKed (updated per WRITE)
//   scl_i     in         SCL sense (async; 2-FF synchronized)
//   scl_o     out        constant 0 (open-drain low value)
//   scl_oe    out        1 drives SCL low; 0 releases (never drives high)
//   sda_i     in         SDA sense (async; 2-FF synchronized)
//   sda_o     out        constant 0
//   sda_oe    out        1 drives SDA low; 0 releases
//
// Clock stretching: whenever SCL is released, the high-time count starts
// only after scl_i is observed high, so a slave may hold SCL low as long
// as it needs. Timing uses quarter-period ticks TQ = CLK_HZ/(4*SCL_HZ).
// ===========================================================================
`timescale 1ns/1ps
module i2c_master #(
  parameter integer CLK_HZ = 25_000_000,
  parameter integer SCL_HZ = 100_000
) (
  input  wire       clk,
  input  wire       rst_n,
  input  wire [1:0] cmd,
  input  wire [7:0] wr_byte,
  input  wire       send_ack,
  input  wire       valid,
  output wire       ready,
  output reg  [7:0] rd_byte,
  output reg        rd_valid,
  output reg        ack_error,
  input  wire       scl_i,
  output wire       scl_o,
  output wire       scl_oe,
  input  wire       sda_i,
  output wire       sda_o,
  output wire       sda_oe
);
  localparam integer TQ = CLK_HZ / (4 * SCL_HZ);  // quarter SCL period, clks

  localparam [1:0] CMD_START = 2'd0, CMD_WRITE = 2'd1,
                   CMD_READ  = 2'd2, CMD_STOP  = 2'd3;
  localparam [2:0] S_IDLE = 3'd0, S_START = 3'd1, S_BIT = 3'd2, S_STOP = 3'd3;

  // 2-FF synchronizers on the async bus senses
  reg [1:0] scl_sync, sda_sync;
  wire scl_s = scl_sync[1];
  wire sda_s = sda_sync[1];

  reg        scl_lo, sda_lo;   // 1 = drive line low
  assign scl_o  = 1'b0;
  assign sda_o  = 1'b0;
  assign scl_oe = scl_lo;
  assign sda_oe = sda_lo;

  reg [2:0]  st;
  reg [1:0]  ph;         // quarter phase within the current step
  reg [31:0] tcnt;
  reg [3:0]  bitn;       // 0..8 (8 = ACK slot)
  reg [7:0]  sh;
  reg        is_read;
  reg        ack_lat;

  assign ready = (st == S_IDLE);

  // SDA level to present during phase 0 of the current bit slot
  wire drive_sda_low =
      is_read ? ((bitn == 4'd8) ? ack_lat : 1'b0)          // data: release
              : ((bitn == 4'd8) ? 1'b0    : ~sh[7]);       // ACK slot: release

  always @(posedge clk) begin
    if (!rst_n) begin
      scl_sync <= 2'b11; sda_sync <= 2'b11;
      scl_lo <= 1'b0; sda_lo <= 1'b0;
      st <= S_IDLE; ph <= 2'd0; tcnt <= 32'd0; bitn <= 4'd0;
      sh <= 8'h00; is_read <= 1'b0; ack_lat <= 1'b0;
      rd_byte <= 8'h00; rd_valid <= 1'b0; ack_error <= 1'b0;
    end else begin
      scl_sync <= {scl_sync[0], scl_i};
      sda_sync <= {sda_sync[0], sda_i};
      rd_valid <= 1'b0;

      case (st)
        // ------------------------------------------------------------------
        S_IDLE: begin
          tcnt <= 32'd0; ph <= 2'd0;
          if (valid) begin
            case (cmd)
              CMD_START: begin
                st <= S_START;
                sda_lo <= 1'b0;                    // phase 0: release SDA
              end
              CMD_WRITE: begin
                st <= S_BIT; is_read <= 1'b0;
                sh <= wr_byte; bitn <= 4'd0;
                scl_lo <= 1'b1;
              end
              CMD_READ: begin
                st <= S_BIT; is_read <= 1'b1;
                sh <= 8'h00; bitn <= 4'd0;
                ack_lat <= send_ack;
                scl_lo <= 1'b1;
              end
              CMD_STOP: begin
                st <= S_STOP;
                sda_lo <= 1'b1;                    // phase 0: SDA low
              end
            endcase
          end
        end

        // ------------------------------------------------------------------
        // START / repeated START: SDA release, SCL release (wait high),
        // SDA low, SCL low.
        S_START: begin
          case (ph)
            2'd0: begin
              if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd1;
                scl_lo <= 1'b0;                    // release SCL
              end else tcnt <= tcnt + 32'd1;
            end
            2'd1: begin                            // wait SCL high (stretch)
              if (!scl_s) tcnt <= 32'd0;
              else if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd2;
                sda_lo <= 1'b1;                    // SDA falls: START
              end else tcnt <= tcnt + 32'd1;
            end
            2'd2: begin
              if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd3;
                scl_lo <= 1'b1;                    // pull SCL low
              end else tcnt <= tcnt + 32'd1;
            end
            default: begin
              if (tcnt == TQ - 1) st <= S_IDLE;
              else tcnt <= tcnt + 32'd1;
            end
          endcase
        end

        // ------------------------------------------------------------------
        // One SCL cycle per bit slot; 9 slots per byte (8 data + ACK).
        // ph0: SCL low, set SDA. ph1: setup hold, then release SCL.
        // ph2: wait scl_s high (clock stretch), count half the high time,
        //      sample. ph3: rest of high time, then SCL low, next slot.
        S_BIT: begin
          case (ph)
            2'd0: begin
              sda_lo <= drive_sda_low;
              if (tcnt == TQ - 1) begin tcnt <= 32'd0; ph <= 2'd1; end
              else tcnt <= tcnt + 32'd1;
            end
            2'd1: begin
              if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd2;
                scl_lo <= 1'b0;                    // release SCL
              end else tcnt <= tcnt + 32'd1;
            end
            2'd2: begin                            // high (stretch-aware)
              if (!scl_s) tcnt <= 32'd0;
              else if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd3;
                // sample at mid-high
                if (is_read) begin
                  if (bitn != 4'd8) sh <= {sh[6:0], sda_s};
                end else if (bitn == 4'd8) begin
                  ack_error <= sda_s;              // NAK = 1
                end
              end else tcnt <= tcnt + 32'd1;
            end
            default: begin                         // ph3: finish high time
              if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd0;
                scl_lo <= 1'b1;                    // SCL low, end of slot
                if (bitn == 4'd8) begin
                  sda_lo <= 1'b0;                  // release SDA between cmds
                  if (is_read) begin
                    rd_byte <= sh; rd_valid <= 1'b1;
                  end
                  st <= S_IDLE;
                end else begin
                  bitn <= bitn + 4'd1;
                  if (!is_read) sh <= {sh[6:0], 1'b0};
                end
              end else tcnt <= tcnt + 32'd1;
            end
          endcase
        end

        // ------------------------------------------------------------------
        // STOP: SDA low, SCL release (wait high), SDA release, hold.
        default: begin // S_STOP
          case (ph)
            2'd0: begin
              if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd1;
                scl_lo <= 1'b0;                    // release SCL
              end else tcnt <= tcnt + 32'd1;
            end
            2'd1: begin
              if (!scl_s) tcnt <= 32'd0;
              else if (tcnt == TQ - 1) begin
                tcnt <= 32'd0; ph <= 2'd2;
                sda_lo <= 1'b0;                    // SDA rises: STOP
              end else tcnt <= tcnt + 32'd1;
            end
            default: begin
              if (tcnt == TQ - 1) st <= S_IDLE;    // bus free
              else tcnt <= tcnt + 32'd1;
            end
          endcase
        end
      endcase
    end
  end
endmodule
