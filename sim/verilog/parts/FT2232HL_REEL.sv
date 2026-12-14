`timescale 1ns/1ps
// FT2232HL-REEL (.ato/cache/91f2fcce-e55f-400c-8a39-514a8ce90cb5@338f1b73252b93287303b115dfb0526f25983a93/FTDI_FT2232HL_REEL.ato)
// TODO: set port directions and add behaviour.
module FT2232HL_REEL (
  inout wire ACBUS0,
  inout wire ACBUS1,
  inout wire ACBUS2,
  inout wire ACBUS3,
  inout wire ACBUS4,
  inout wire ACBUS5,
  inout wire ACBUS6,
  inout wire ACBUS7,
  inout wire ADBUS0,
  inout wire ADBUS1,
  inout wire ADBUS2,
  inout wire ADBUS3,
  inout wire ADBUS4,
  inout wire ADBUS5,
  inout wire ADBUS6,
  inout wire ADBUS7,
  inout wire AGND,
  inout wire BCBUS0,
  inout wire BCBUS1,
  inout wire BCBUS2,
  inout wire BCBUS3,
  inout wire BCBUS4,
  inout wire BCBUS5,
  inout wire BCBUS6,
  inout wire BCBUS7,
  inout wire BDBUS0,
  inout wire BDBUS1,
  inout wire BDBUS2,
  inout wire BDBUS3,
  inout wire BDBUS4,
  inout wire BDBUS5,
  inout wire BDBUS6,
  inout wire BDBUS7,
  inout wire DM,
  inout wire DP,
  inout wire EECLK,
  inout wire EECS,
  inout wire EEDATA,
  inout wire GND_1,
  inout wire GND_11,
  inout wire GND_15,
  inout wire GND_25,
  inout wire GND_35,
  inout wire GND_47,
  inout wire GND_5,
  inout wire GND_51,
  inout wire OSCI,
  inout wire OSCO,
  inout wire REF,
  inout wire TEST,
  inout wire VCCIO_20,
  inout wire VCCIO_31,
  inout wire VCCIO_42,
  inout wire VCCIO_56,
  inout wire VCORE_12,
  inout wire VCORE_37,
  inout wire VCORE_64,
  inout wire VPHY,
  inout wire VPLL,
  inout wire VREGIN,
  inout wire VREGOUT,
  inout wire nPWREN,
  inout wire nRESET,
  inout wire nSUSPEND
);
  // UART mode: ADBUS0 is TXD. Testbenches set txd_a hierarchically (idle 1).
`ifdef WEE2_CYCLE
  // Cycle mode: channel A's TXD is the C++ harness's console (wee2_sim.usb_txd).
  wire txd_a = $root.wee2_sim.usb_txd;
`else
  logic txd_a = 1'b1;
`endif
  assign ADBUS0 = txd_a;
endmodule
