`timescale 1ns/1ps
// Abracon ASE 14.31818 MHz oscillator. Tri_State high or open = running;
// low = output high-Z.
/* verilator lint_off UNUSEDSIGNAL */
module ASE_14_31818MHZ_LR_T #(parameter real PERIOD_NS = 1000.0/14.31818) (
  input wire Tri_State, GND_Case, VDD, inout wire Output
);
  logic c = 1'b0;
`ifndef WEE2_CYCLE
  // (Cycle mode: no oscillator edges; the machine clock comes from the top
  // through U2, and the UART counts two XTAL1 cycles per machine clock.)
  always #(PERIOD_NS/2 * 1ns) c = ~c;
`endif
  assign Output = (Tri_State === 1'b0) ? 1'bz : c;
endmodule
