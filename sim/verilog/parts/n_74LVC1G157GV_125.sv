`timescale 1ns/1ps
// 74LVC1G157: 2-to-1 multiplexer, Y = S ? I1 : I0.
/* verilator lint_off UNUSEDSIGNAL */
module n_74LVC1G157GV_125 (input wire I0, I1, S, GND, VCC, output wire Y);
`ifdef WEE2_CYCLE
  // Cycle mode: the board's only '157 (U2) makes the machine clock; the model
  // takes it from the top (wee2_sim.mclk), so a simulated clock is two
  // evaluations, not the oscillator's four. The DIP switch stays OFF (/2).
  assign Y = $root.wee2_sim.mclk;
`else
  assign Y = S ? I1 : I0;
`endif
endmodule
