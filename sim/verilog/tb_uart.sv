`timescale 1ns/1ps
// SC16IS762 model test: SPI register access, TX->RX loopback on channel A,
// FIFO levels, LSR, and GPIO drive/readback (the PS/2 pins).
module tb_uart;
  logic xtal_r = 0, cs_r = 1, sck_r = 0, si_r = 0, rst_r = 0;
  wire xtal = xtal_r, cs_r = cs_r, sck_r = sck_r, si_r = si_r, rst = rst_r;
  always #(1000.0/14.31818/2) xtal_r = ~xtal_r;
  wire so, txa, txb, g0, g1;
  pullup (g0); pullup (g1); pullup (so);
  SC16IS762IPW_128 u(.XTAL1(xtal), .nA0_CS(cs), .SCL_SCLK(sck), .A1_SI(si),
    .n_c_SO(so), .nRESET(rst), .TXA(txa), .RXA(txa), .TXB(txb), .RXB(txb),
    .nGPIO0_DSRB(g0), .nGPIO1_DTRB(g1));
  int fails = 0;
  task automatic xfer(input logic [7:0] o, output logic [7:0] i);
    for (int b = 7; b >= 0; b--) begin si_r = o[b]; #70 sck_r = 1; i[b] = so; #70 sck_r = 0; end
  endtask
  task automatic wr(int ch, int a, logic [7:0] d); logic [7:0] x;
    cs_r = 0; xfer(8'(a << 3 | ch << 1), x); xfer(d, x); #70 cs_r = 1; #140;
  endtask
  task automatic rd(int ch, int a, output logic [7:0] d); logic [7:0] x;
    cs_r = 0; xfer(8'(8'h80 | a << 3 | ch << 1), x); xfer(8'h00, d); #70 cs_r = 1; #140;
  endtask
  task automatic chk(string what, logic [7:0] got, logic [7:0] want);
    if (got !== want) begin fails++; $display("%s = %h, want %h", what, got, want); end
  endtask
  logic [7:0] d;
  initial begin
    #500 rst_r = 1; #500;
    wr(0, 7, 8'h5A); rd(0, 7, d); chk("SPR", d, 8'h5A);
    wr(0, 3, 8'h80); wr(0, 0, 8'd8); wr(0, 1, 8'd0); wr(0, 3, 8'h03);   // ~112 kbaud 8N1
    rd(0, 3, d); chk("LCR", d, 8'h03);
    rd(0, 5, d); chk("LSR idle", d, 8'h60);
    wr(0, 0, 8'h41); wr(0, 0, 8'h1B);                                    // 'A', ESC
    rd(0, 8, d); if (d > 8'd63) begin fails++; $display("TXLVL %0d", d); end
    #250000;                                                             // 2 bytes at ~9 us/bit
    rd(0, 9, d); chk("RXLVL", d, 8'd2);
    rd(0, 5, d); chk("LSR ready", d, 8'h61);
    rd(0, 0, d); chk("RHR 1", d, 8'h41);
    rd(0, 0, d); chk("RHR 2", d, 8'h1B);
    rd(0, 9, d); chk("RXLVL after", d, 8'd0);
    // GPIO: inputs read the pull-ups; drive GPIO0 (PS/2 clock) low = inhibit
    rd(0, 11, d); chk("IOState in", d & 8'h03, 8'h03);
    wr(0, 11, 8'h00); wr(0, 10, 8'h01);
    #1; chk("ps2_clk driven", {7'b0, g0}, 8'h00);
    rd(0, 11, d); chk("IOState out", d & 8'h03, 8'h02);
    wr(0, 10, 8'h00); #1; chk("ps2_clk released", {7'b0, g0}, 8'h01);
    if (fails) $display("FAIL (%0d)", fails); else $display("PASS");
    $finish;
  end
endmodule
