`timescale 1ns/1ps
// SN74LVC2G80: dual positive-edge D flip-flop, inverted outputs only.
/* verilator lint_off UNUSEDSIGNAL */
module SN74LVC2G80DCTR (input wire P1CLK, P1D, P2CLK, P2D, GND, VCC,
                        output wire n1Q, n2Q);
  logic q1 = 1'b0, q2 = 1'b0;
  always @(posedge P1CLK) q1 <= P1D;
  always @(posedge P2CLK) q2 <= P2D;
  assign n1Q = ~q1;
  assign n2Q = ~q2;
endmodule
