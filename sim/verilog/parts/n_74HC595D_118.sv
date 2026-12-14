`timescale 1ns/1ps
// 74HC595: 8-bit shift register (SHCP rising: Q0<-DS) with storage register
// (STCP rising), 3-state parallel outputs (nOE low = drive), async clear nMR.
// Q7S is the serial out (last shift stage), always driven.
/* verilator lint_off UNUSEDSIGNAL */
module n_74HC595D_118 (
  input wire DS, SHCP, STCP, nMR, nOE,
  inout wire Q0, Q1, Q2, Q3, Q4, Q5, Q6, Q7,
  output wire Q7S,
  input wire GND, VCC
);
  logic [7:0] sh = '0, st = '0;
  always @(posedge SHCP or negedge nMR)
    if (!nMR) sh <= '0; else sh <= {sh[6:0], DS};
  always @(posedge STCP) st <= sh;
  assign {Q7,Q6,Q5,Q4,Q3,Q2,Q1,Q0} = nOE ? 8'hzz : st;
  assign Q7S = sh[7];
endmodule
