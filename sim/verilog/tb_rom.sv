`timescale 1ns/1ps
// Whole-board test of the ROM compiler: run sim/rom/test/count.states on
// wee2_top and check spare[2:0] counts 0..7 with led0 toggling.
// From sim/verilog, after `python3 ../../scripts/romc.py ../rom/test/count.states -o ../rom/test/build/count`:
//   iverilog -g2012 -s tb_rom -o tb_rom tb_rom.sv wee2_top.sv parts/*.sv
//   vvp tb_rom +U3=../rom/test/build/count_lo.hex +U4=../rom/test/build/count_hi.hex +T_RESET_NS=500
module tb_rom;
  wee2_top dut();
  // Rails and the board's pull resistors (wee2_top leaves them undriven).
  assign dut.gnd = 1'b0;
  assign dut.vcc = 1'b1;
  assign (pull0, pull1) dut.prog_n = 1'b1;        // R34: run mode
  assign (pull0, pull1) dut.clk_fast_sel = 1'b0;  // R24: 7.16 MHz
  assign (pull0, pull1) dut.mr_n = 1'b1;
  assign (pull0, pull1) dut.miso = 1'b0;          // R29
  assign (pull0, pull1) dut.cs_flash_n = 1'b1;
  assign (pull0, pull1) dut.cs_sram_n = 1'b1;
  assign (pull0, pull1) dut.cs_uart_n = 1'b1;
  assign (pull0, pull1) dut.sync = 1'b1;
  assign (pull0, pull1) dut.nor_oe_n = 1'b0;      // R31: NOR always reading
  assign (pull0, pull1) dut.nor_we_n = 1'b1;
  assign (pull0, pull1) dut.nWP = 1'b1;
  assign (pull0, pull1) dut.nOE = 1'b1;           // 595 outputs off
  assign (pull0, pull1) dut.addr = '0;            // addr_pulldown[22]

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
