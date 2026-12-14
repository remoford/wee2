`timescale 1ns/1ps
// DS1037-09MNAKT74-0CC (.ato/cache/64a14131-8e9b-4baa-8102-01d7ec5cf89d@8665cd1109a206290f65ccfe9024aab485ccba57/CONNFLY_Elec_DS1037_09MNAKT74_0CC.ato)
// DB9 male (DTE): 2 RXD in, 3 TXD out, 5 GND, 7 RTS out, 8 CTS in.
// Testbenches act as the far end by setting rxd/cts hierarchically. Line
// logic sense as in the MAX3232 model: 1 = space, 0 = mark. Idle: RXD mark,
// CTS space (asserted).
module DS1037_09MNAKT74_0CC (
  inout wire MH1,
  inout wire MH2,
  inout wire pad_10,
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
  // Cycle mode: the far end is the C++ harness (wee2_sim's host_* ports).
  wire rxd = $root.wee2_sim.host_rxd, cts = $root.wee2_sim.host_cts;
`else
  logic rxd = 1'b0, cts = 1'b1;
`endif
  assign pad_2 = rxd;
  assign pad_8 = cts;
endmodule
