`timescale 1ns/1ps
// APX811-29: reset supervisor, active-low push-pull nRESET, manual reset nMR.
// Supply is not modelled: nRESET is held low for T_RESET_NS after time 0 and
// after nMR is released (datasheet tRP 240 ms typ; shorten it for simulation
// with the parameter or the plusarg +T_RESET_NS=<ns>).
/* verilator lint_off UNUSEDSIGNAL */
module APX811_29UG_7 #(parameter longint T_RESET_NS = 240_000_000) (
  input wire nMR, GND, VCC, output wire nRESET
);
  logic r = 1'b0;
  assign nRESET = r;
  longint t_reset = T_RESET_NS;
`ifdef WEE2_CYCLE
  // Cycle mode: the hold time counted in machine clocks (7.15909 MHz).
  longint n = 0;
  initial void'($value$plusargs("T_RESET_NS=%d", t_reset));
  always @(posedge $root.wee2_sim.mclk) begin
    if (nMR === 1'b0) begin n = 0; r = 1'b0; end
    else if (!r) begin n++; if (n * 1000 >= t_reset * 7159) r = 1'b1; end
  end
`else
  initial begin
    void'($value$plusargs("T_RESET_NS=%d", t_reset));
    forever begin
      r = 1'b0;
      wait (nMR !== 1'b0);  // released (high, or floating: MR# has an internal pull-up)
      #(t_reset * 1ns);
      r = 1'b1;
      @(negedge nMR);
    end
  end
`endif
endmodule
