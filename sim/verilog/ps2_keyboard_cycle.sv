`timescale 1ns/1ps
// PS/2 keyboard (device side), clocked by the machine clock: the cycle-mode
// twin of ps2_keyboard.sv (same frame, clock period and inhibit behaviour),
// plugged into the Mini-DIN jack (MD_60SM) by wee2_sim.
// Open-collector: drives clk/data low or releases them (board pull-ups).
// Frame: start 0, 8 data bits LSB first, odd parity, stop 1; data changes
// while clk is high, the host samples on clk falling. CLK_US per clock
// period (80 us = 12.5 kHz; spec 60..100 us). Inhibit: while the host holds
// clk low the keyboard waits; pulled low mid-frame (before the 11th clock),
// it aborts and resends once clk has been released for 50 us.
// Input: the C++ harness sets wee2_sim.kbd_byte and changes wee2_sim.kbd_seq
// to queue a scan code. Host-to-keyboard commands are not modelled.
module ps2_keyboard_cycle #(parameter real CLK_US = 80.0, parameter real MHZ = 7.15909) (
  inout wire clk, inout wire data
);
  localparam int HALF = int'(CLK_US * MHZ / 2);      // machine clocks a half period
  localparam int QUARTER = HALF / 2;
  localparam int RELEASED = int'(50.0 * MHZ);         // 50 us of clk high before sending
  logic clk_lo = 0, dat_lo = 0;
  assign clk  = clk_lo ? 1'b0 : 1'bz;
  assign data = dat_lo ? 1'b0 : 1'bz;

  byte unsigned q[$];
  int sent = 0, aborts = 0;
  logic [7:0] seq = 0;
  int st = 0, t = 0, hi = 0, i = 0;    // st: 0 wait, 1 data set, 2 data held, 3 clk low
  logic [10:0] f;

  always @(posedge $root.wee2_sim.mclk) begin
    if ($root.wee2_sim.kbd_seq != seq) begin
      seq = $root.wee2_sim.kbd_seq;
      q.push_back($root.wee2_sim.kbd_byte);
    end
    hi = (clk === 1'b0) ? 0 : hi + 1;
    case (st)
      0: if (q.size() != 0 && hi >= RELEASED) begin
           f = {1'b1, ~^q[0], q[0], 1'b0};
           i = 0; st = 1; t = 0; dat_lo = ~f[0];
         end
      1: if (++t >= QUARTER) begin
           t = 0;
           if (clk === 1'b0) begin dat_lo = 0; aborts++; st = 0; end   // host inhibit
           else st = 2;
         end
      2: if (++t >= QUARTER) begin t = 0; clk_lo = 1; st = 3; end
      3: if (++t >= HALF) begin
           t = 0; clk_lo = 0;
           if (i == 10) begin dat_lo = 0; void'(q.pop_front()); sent++; st = 0; end
           else begin i++; dat_lo = ~f[i]; st = 1; end
         end
      default: st = 0;
    endcase
  end
endmodule
