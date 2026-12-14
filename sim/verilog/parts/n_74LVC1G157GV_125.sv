`timescale 1ns/1ps
// 74LVC1G157: 2-to-1 multiplexer, Y = S ? I1 : I0.
/* verilator lint_off UNUSEDSIGNAL */
module n_74LVC1G157GV_125 (input wire I0, I1, S, GND, VCC, output wire Y);
  assign Y = S ? I1 : I0;
endmodule
