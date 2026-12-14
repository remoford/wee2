`timescale 1ns/1ps
// SN74LVC2G34: dual buffer.
/* verilator lint_off UNUSEDSIGNAL */
module SN74LVC2G34DBVR (input wire P1A, P2A, GND, VCC, output wire P1Y, P2Y);
  assign P1Y = P1A;
  assign P2Y = P2A;
endmodule
