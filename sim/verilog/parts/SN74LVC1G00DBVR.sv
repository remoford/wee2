`timescale 1ns/1ps
// SN74LVC1G00: 2-input NAND.
/* verilator lint_off UNUSEDSIGNAL */
module SN74LVC1G00DBVR (input wire A, B, GND, VCC, output wire Y);
  assign Y = ~(A & B);
endmodule
