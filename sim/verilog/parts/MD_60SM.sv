`timescale 1ns/1ps
// MD-60SM (.ato/cache/4484396b-69fb-4d35-962a-3ec99a8d7725@a36c131312e8e1f51632681fe042a7b8157873aa/CUI_MD_60SM.ato)
// Mini-DIN-6 PS/2 jack: 1 data, 5 clock (pull-ups R46, R45 on the board).
// In cycle mode a PS/2 keyboard is plugged in, fed by the C++ harness.
module MD_60SM (
  inout wire pad_1,
  inout wire pad_2,
  inout wire pad_3,
  inout wire pad_4,
  inout wire pad_5,
  inout wire pad_6,
  inout wire pad_7,
  inout wire pad_8,
  inout wire pad_9
);
`ifdef WEE2_CYCLE
  ps2_keyboard_cycle kbd (.clk(pad_5), .data(pad_1));
`endif
endmodule
