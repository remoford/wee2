`timescale 1ns/1ps
// Programming path: the FT2232H's channel B (MPSSE) as the programmer will
// drive it, forced onto the board's nets here (its model is a stub): PROG
// low stops the oscillator and turns the control byte off; the clock is
// stepped through clk_2x (R25 from BCBUS1, not in the netlist); bus line 16
// is set through MISO (R1 from BCBUS2, not in the netlist); the '595s are
// shifted with SCK/MOSI and latched with STCP. The steps and checks come
// from sim/prog/gen_prog_test.py (build/tb_prog_ops.svh).
module tb_prog;
  wee2_top dut();
  int errors = 0;

  task automatic clk_pulse();
    force dut.clk_2x = 1'b1; #50; force dut.clk_2x = 1'b0; #50;
  endtask
  // one rising edge of the register clock (the divider halves clk_2x)
  task automatic reg_step();
    logic was;
    for (int i = 0; i < 3; i++) begin
      was = dut.P2CLK;
      clk_pulse();
      if (!was && dut.P2CLK) return;
    end
    $display("ERROR: no register clock edge"); errors++;
  endtask
  task automatic shift32(input logic [31:0] v);
    for (int s = 31; s >= 0; s--) begin
      force dut.mosi = v[s]; #20;
      force dut.sck = 1'b1; #20;
      force dut.sck = 1'b0; #20;
    end
    force dut.STCP = 1'b1; #20; force dut.STCP = 1'b0; #20;
  endtask
  task automatic write_cycle(input logic [31:0] addr_pat, input logic a16, input logic [31:0] data_pat);
    force dut.miso = a16;
    shift32(addr_pat);
    reg_step();                              // the register latches the address
    shift32(data_pat);
    #100 force dut.nor_we_n = 1'b0;
    #100 force dut.nor_we_n = 1'b1;
    #100;
  endtask
  task automatic check(input string chip, input logic [15:0] got, input logic [15:0] want);
    if (got !== want) begin $display("ERROR: %s holds %h, want %h", chip, got, want); errors++; end
  endtask
  `include "tb_prog_ops.svh"

  initial begin
    force dut.prog_n = 1'b0;                 // PROG: oscillator off, control byte off
    force dut.nor_oe_n = 1'b1;               // the NORs off the data bus
    force dut.nor_we_n = 1'b1;
    force dut.nOE = 1'b0;                    // the '595s on it
    force dut.STCP = 1'b0;
    force dut.sck = 1'b0;
    force dut.clk_2x = 1'b0;
    wait (dut.reset_n === 1'b1);
    repeat (4) reg_step();                   // the reset's re-timing flip-flop enables the address bytes
    program_all();
    check_all();
    if (errors == 0) $display("PASS: programmed both NORs through the board");
    else $display("FAIL: %0d errors", errors);
    $finish;
  end
endmodule
