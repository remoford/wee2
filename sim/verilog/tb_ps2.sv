`timescale 1ns/1ps
// PS/2 keyboard model test: host receives frames, then inhibits mid-frame
// and checks the byte is resent. Verilator: --binary --timing --top tb_ps2.
module tb_ps2;
  tri1 clk, data;              // board pull-ups
  logic h_clk_lo = 0;
  assign clk = h_clk_lo ? 1'b0 : 1'bz;
  ps2_keyboard kbd (.clk(clk), .data(data));
  byte unsigned got[$];
  int errs = 0;
  // Host receiver: sample data on each clk falling edge.
  initial forever begin
    logic [10:0] f;
    realtime last = 0;
    for (int i = 0; i < 11; i++) begin
      @(negedge clk);
      if (h_clk_lo) begin i = -1; continue; end             // our own inhibit
      if (i > 0 && $realtime - last > 200us) i = 0;         // stale partial frame
      f[i] = data; last = $realtime;
    end
    if (f[0] !== 0 || f[10] !== 1 || f[9] !== ~^f[8:1]) begin $display("frame error %b", f); errs++; end
    got.push_back(f[8:1]);
  end
  initial begin
    kbd.press(8'h1C); kbd.press(8'hF0);
    wait (got.size() == 2);
    kbd.press(8'h5A);
    #(400us); h_clk_lo = 1; #(200us); h_clk_lo = 0;   // inhibit mid-frame
    wait (got.size() == 3);
    #(1ms);
    if (got[0] != 8'h1C || got[1] != 8'hF0 || got[2] != 8'h5A) begin $display("got %p", got); errs++; end
    if (kbd.aborts != 1) begin $display("aborts=%0d", kbd.aborts); errs++; end
    $display("%s: %0d bytes, %0d abort", errs ? "FAIL" : "PASS", got.size(), kbd.aborts);
    $finish;
  end
  initial begin #(50ms); $display("FAIL timeout"); $finish; end
endmodule
