`timescale 1ns/1ps
// The cycle-mode simulation top (WEE2_CYCLE): the board (wee2_top, the
// generated netlist, unchanged) and the ports a C++ harness drives. The
// machine clock mclk (7.15909 MHz) comes in here; the part models on the
// clock path (U2's '157, the APX811's timer, the UART's baud timing) and at
// the board's edges (DE-9, FT2232H channel A, the PS/2 jack) refer to these
// ports as $root.wee2_sim.*. One machine clock = mclk high, then low; the
// registers load on the rising edge.
module wee2_sim (
  input  wire       mclk,
  // DE-9 (J1), the RS-232 host, in line logic as the MAX3232 model has it
  // (1 = space, 0 = mark): RXD/CTS into the board, TXD/RTS out.
  input  wire       host_rxd, host_cts,
  output wire       host_txd, host_rts,
  // FT2232H channel A (USB console): its TXD into the board, the board's TX.
  input  wire       usb_txd,
  output wire       usb_rxd,
  // PS/2 keyboard: change kbd_seq to queue kbd_byte.
  input  wire [7:0] kbd_byte, kbd_seq,
  // Video: the buffered sync and luma (the composite DAC's inputs).
  output wire       sync, luma,
  output wire       reset_n
);
  wee2_top dut();
  assign host_txd = dut.T1OUT;
  assign host_rts = dut.peripherals_7;
  assign usb_rxd  = dut.console_tx;
  assign sync     = dut.sync_buf;
  assign luma     = dut.luma_buf;
  assign reset_n  = dut.reset_n;
endmodule
