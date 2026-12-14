`timescale 1ns/1ps
// Abracon ASE 14.31818 MHz oscillator. Tri_State high or open = running;
// low = output high-Z.
/* verilator lint_off UNUSEDSIGNAL */
module ASE_14_31818MHZ_LR_T #(parameter real PERIOD_NS = 1000.0/14.31818) (
  input wire Tri_State, GND_Case, VDD, inout wire Output
);
  logic c = 1'b0;
  always #(PERIOD_NS/2 * 1ns) c = ~c;
  assign Output = (Tri_State === 1'b0) ? 1'bz : c;
endmodule
