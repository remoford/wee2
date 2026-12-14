`timescale 1ns/1ps
// SN74LVC1G240: inverting buffer, 3-state (nOE low = drive).
/* verilator lint_off UNUSEDSIGNAL */
module SN74LVC1G240DBVR (input wire A, nOE, GND, VCC, inout wire Y);
  assign Y = nOE ? 1'bz : ~A;
endmodule
