`timescale 1ns/1ps
// SN74LVC16374A: two 8-bit positive-edge D registers, 3-state outputs
// (nOE low = drive). Register loads even while outputs are off.
/* verilator lint_off UNUSEDSIGNAL */
module SN74LVC16374ADGGR (
  input wire P1CLK, P2CLK, n1OE, n2OE,
  input wire P1D1, P1D2, P1D3, P1D4, P1D5, P1D6, P1D7, P1D8,
  input wire P2D1, P2D2, P2D3, P2D4, P2D5, P2D6, P2D7, P2D8,
  inout wire P1Q1, P1Q2, P1Q3, P1Q4, P1Q5, P1Q6, P1Q7, P1Q8,
  inout wire P2Q1, P2Q2, P2Q3, P2Q4, P2Q5, P2Q6, P2Q7, P2Q8,
  input wire GND_4, GND_10, GND_15, GND_21, GND_28, GND_34, GND_39, GND_45,
  input wire VCC_7, VCC_18, VCC_31, VCC_42
);
  logic [7:0] r1 = '0, r2 = '0;
  always @(posedge P1CLK) r1 <= {P1D8,P1D7,P1D6,P1D5,P1D4,P1D3,P1D2,P1D1};
  always @(posedge P2CLK) r2 <= {P2D8,P2D7,P2D6,P2D5,P2D4,P2D3,P2D2,P2D1};
  assign {P1Q8,P1Q7,P1Q6,P1Q5,P1Q4,P1Q3,P1Q2,P1Q1} = n1OE ? 8'hzz : r1;
  assign {P2Q8,P2Q7,P2Q6,P2Q5,P2Q4,P2Q3,P2Q2,P2Q1} = n2OE ? 8'hzz : r2;
endmodule
