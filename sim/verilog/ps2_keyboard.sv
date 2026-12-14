`timescale 1ns/1ps
// PS/2 keyboard (device side), testbench model.
// Open-collector: drives clk/data low or releases them (pull-ups on the board).
// Frame: start 0, 8 data bits LSB first, odd parity, stop 1; the device
// changes data while clk is high and the host samples on clk falling.
// Clock period CLK_US (default 80 us = 12.5 kHz; spec 60..100 us).
// Inhibit: while the host holds clk low the device waits. If the host pulls
// clk low during a frame before the 11th clock, the device aborts and resends
// the byte once clk has been released for 50 us (as real keyboards do).
// Use: kbd.press(8'h1C) queues a scan code; `sent` counts completed bytes.
module ps2_keyboard #(parameter real CLK_US = 80.0) (inout wire clk, inout wire data);
  logic clk_lo = 0, dat_lo = 0;
  assign clk  = clk_lo ? 1'b0 : 1'bz;
  assign data = dat_lo ? 1'b0 : 1'bz;

  byte unsigned q[$];
  int sent = 0, aborts = 0;
  task automatic press(byte unsigned b); q.push_back(b); endtask

  // Wait until clk has been released (high) for 50 us continuously.
  task automatic wait_released();
    forever begin
      wait (clk !== 1'b0);
      fork : w
        begin #(50us); disable w; end
        begin @(negedge clk); end
      join_any
      disable w;
      if (clk !== 1'b0) return;
    end
  endtask

  // Send one byte; returns 0 if the host inhibited mid-frame.
  task automatic send(byte unsigned b, output bit ok);
    logic [10:0] f = {1'b1, ~^b, b, 1'b0};
    real half = CLK_US * 1000.0 / 2;
    ok = 0;
    for (int i = 0; i < 11; i++) begin
      dat_lo = ~f[i];
      #(half / 2 * 1ns);
      if (clk === 1'b0) begin dat_lo = 0; return; end   // host inhibit
      #(half / 2 * 1ns);
      clk_lo = 1; #(half * 1ns); clk_lo = 0;            // host samples here
    end
    dat_lo = 0;
    ok = 1;
  endtask

  initial forever begin
    bit ok;
    wait (q.size() != 0);
    wait_released();
    send(q[0], ok);
    if (ok) begin void'(q.pop_front()); sent++; end else aborts++;
  end
endmodule
