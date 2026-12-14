`timescale 1ns/1ps
// SN74LVC1G240: inverting buffer, 3-state (nOE low = drive). tpd ~3 ns modelled:
// SCK falls just after the register clock rises, as on the board.
/* verilator lint_off UNUSEDSIGNAL */
module SN74LVC1G240DBVR (input wire A, nOE, GND, VCC, inout wire Y);
  assign #3 Y = nOE ? 1'bz : ~A;
endmodule
