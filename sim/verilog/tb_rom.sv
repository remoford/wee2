`timescale 1ns/1ps
// Whole-board test of the ROM compiler: run sim/rom/test/count.states on
// wee2_top and check spare[2:0] counts 0..7 with led0 toggling.
// From sim/verilog, after `python3 ../../scripts/romc.py ../rom/test/count.states -o ../rom/test/build/count`:
//   iverilog -g2012 -s tb_rom -o tb_rom tb_rom.sv wee2_top.sv parts/*.sv
//   vvp tb_rom +U3=../rom/test/build/count_lo.hex +U4=../rom/test/build/count_hi.hex +T_RESET_NS=500
module tb_rom;
  wee2_top dut();
  // Rails and pull resistors are driven inside wee2_top.

  int fails = 0, n = 0;
  logic [2:0] expect_sp;
  logic expect_led;
  initial begin
    wait (dut.reset_n === 1'b1);
    wait (dut.ctl_oe_n === 1'b0);
    // Align on the first state c0 (led0=1, spare=0), then follow the loop.
    @(posedge dut.P2CLK); #1;
    while (!(dut.led[0] === 1'b1 && dut.spare === 3'd0)) begin
      @(posedge dut.P2CLK); #1;
      n++;
      if (n > 20) begin $display("FAIL: never reached c0"); $finish; end
    end
    expect_sp = 0; expect_led = 1;
    for (int i = 0; i < 40; i++) begin
      if (dut.spare !== expect_sp || dut.led[0] !== expect_led) begin
        fails++;
        $display("t=%0t step %0d: spare=%b led0=%b, expected %b %b",
                 $time, i, dut.spare, dut.led[0], expect_sp, expect_led);
      end
      @(posedge dut.P2CLK); #1;
      expect_sp++; expect_led = ~expect_led;
    end
    if (fails) $display("FAIL (%0d)", fails); else $display("PASS: 40 states, 5 loops");
    $finish;
  end
  initial begin #100000; $display("FAIL: timeout"); $finish; end
endmodule
