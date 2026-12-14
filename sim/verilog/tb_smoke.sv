`timescale 1ns/1ps
// Smoke test of the core models alone (not the board): flash program + read,
// '16374 latch, '595 shift. Run: iverilog -g2012 / verilator --binary --timing.
module tb_smoke;
  logic [21:0] a; wire [15:0] dq; logic [15:0] dqd; logic de;
  logic ce=1, oe=1, we=1;
  assign dq = de ? dqd : 'z;
  SST39VF6401B_70_4I_EKE f(.A0(a[0]),.A1(a[1]),.A2(a[2]),.A3(a[3]),.A4(a[4]),.A5(a[5]),
    .A6(a[6]),.A7(a[7]),.A8(a[8]),.A9(a[9]),.A10(a[10]),.A11(a[11]),.A12(a[12]),.A13(a[13]),
    .A14(a[14]),.A15(a[15]),.A16(a[16]),.A17(a[17]),.A18(a[18]),.A19(a[19]),.A20(a[20]),.A21(a[21]),
    .DQ0(dq[0]),.DQ1(dq[1]),.DQ2(dq[2]),.DQ3(dq[3]),.DQ4(dq[4]),.DQ5(dq[5]),.DQ6(dq[6]),.DQ7(dq[7]),
    .DQ8(dq[8]),.DQ9(dq[9]),.DQ10(dq[10]),.DQ11(dq[11]),.DQ12(dq[12]),.DQ13(dq[13]),.DQ14(dq[14]),.DQ15(dq[15]),
    .nCE(ce),.nOE(oe),.nWE(we),.nRST(1'b1),.nWP(1'b1),.VDD(1'b1),.VSS_27(1'b0),.VSS_46(1'b0),.NC_15(),.NC_47());
  task automatic wr(input [21:0] ad, input [15:0] d);
    a=ad; dqd=d; de=1; ce=0; #10 we=0; #40 we=1; #10 ce=1; de=0; #10;
  endtask
  task automatic rd(input [21:0] ad, output [15:0] d);
    a=ad; ce=0; oe=0; #80 d=dq; oe=1; ce=1; #10;
  endtask
  logic [15:0] v; int fails = 0;
  // '595
  logic ds, sh=0, stc=0; wire [7:0] q; wire q7s;
  n_74HC595D_118 s(.DS(ds),.SHCP(sh),.STCP(stc),.nMR(1'b1),.nOE(1'b0),
    .Q0(q[0]),.Q1(q[1]),.Q2(q[2]),.Q3(q[3]),.Q4(q[4]),.Q5(q[5]),.Q6(q[6]),.Q7(q[7]),.Q7S(q7s),.GND(),.VCC());
  // 23LC1024
  logic scs=1, sck=0, ssi=0; wire sso; logic [7:0] rb;
  n_23LC1024_I_SN sram(.nCS(scs),.SCK(sck),.SI_SIO0(ssi),.SO_SIO1(sso),
    .SIO2(1'b1),.HOLDh_SIO3(1'b1),.VCC(1'b1),.VSS(1'b0));
  task automatic sx(input [7:0] o, output [7:0] i);
    for (int b = 7; b >= 0; b--) begin ssi = o[b]; #70 sck=1; i[b] = sso; #70 sck=0; end
  endtask
  initial begin
    de=0;
    rd(22'h123, v);            if (v !== 16'hFFFF) begin fails++; $display("erased read %h", v); end
    wr(22'h5555,16'hAA); wr(22'h2AAA,16'h55); wr(22'h5555,16'hA0); wr(22'h123,16'hBEEF);
    rd(22'h123, v);            if (v !== 16'hBEEF) begin fails++; $display("program read %h", v); end
    wr(22'h5555,16'hAA); wr(22'h2AAA,16'h55); wr(22'h5555,16'h80);
    wr(22'h5555,16'hAA); wr(22'h2AAA,16'h55); wr(22'h000,16'h30);
    rd(22'h123, v);            if (v !== 16'hFFFF) begin fails++; $display("sector erase %h", v); end
    for (int i = 7; i >= 0; i--) begin ds = 1'((8'hA5 >> i) & 1); #5 sh=1; #5 sh=0; end
    #5 stc=1; #5 stc=0; #1;    if (q !== 8'hA5) begin fails++; $display("595 %h", q); end
    // SRAM: write 4 bytes at 1FFFE (wraps to 0 in sequential mode), stream them back
    scs=0; sx(8'h02,rb); sx(8'h01,rb); sx(8'hFF,rb); sx(8'hFE,rb);
    sx(8'h11,rb); sx(8'h22,rb); sx(8'h33,rb); sx(8'h44,rb); scs=1; #10;
    scs=0; sx(8'h03,rb); sx(8'h01,rb); sx(8'hFF,rb); sx(8'hFE,rb);
    for (int k = 0; k < 4; k++) begin
      sx(8'h00,rb);
      if (rb !== 8'h11 * (k+1)) begin fails++; $display("sram seq read %0d = %h", k, rb); end
    end
    if (sram.bits_out != 32) begin fails++; $display("sram bits_out %0d", sram.bits_out); end
    scs=1; #10;
    scs=0; sx(8'h05,rb); sx(8'h00,rb); scs=1; #10;
    if (rb !== 8'h40) begin fails++; $display("sram mode %h", rb); end
    if (fails) $display("FAIL (%0d)", fails); else $display("PASS"); $finish;
  end
endmodule
