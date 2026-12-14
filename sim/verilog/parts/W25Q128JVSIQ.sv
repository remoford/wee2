`timescale 1ns/1ps
// Winbond W25Q128JV 128 Mbit (16 MB) SPI NOR flash. Behavioural model of the
// standard single-bit READ only (03h + 24-bit address -> data, sequential
// for as long as CS# stays low, wrapping at the end). Other commands
// (program, erase, status, fast/dual/quad reads) are reported once and
// ignored. Mode 0: DI sampled on CLK rising, DO changes on CLK falling
// (~7 ns, tCLQV), high-Z while CS# is high.
// Image: +<instance>=file (e.g. +U10=font.hex), $readmemh bytes; blank = FF.
/* verilator lint_off UNUSEDSIGNAL */
module W25Q128JVSIQ (
  inout wire CLK, DI, DO, GND, IO2, IO3, VCC, nCS
);
`ifdef WEE2_CYCLE
  import "DPI-C" function int wee2_image_open(input string key);
  import "DPI-C" function int wee2_image_size(input int h);
  import "DPI-C" function int wee2_image_byte(input int h, input int i);
`endif
  logic [7:0]  mem [0:(1<<24)-1];
  logic [7:0]  cmd, sh_in, sh_out;
  logic [23:0] addr, abuf;
  int          nbit;
  logic        so_en = 0, so_bit = 0;
  bit          warned = 0;

  wire so_on, so_d;
  assign #7 so_on = so_en && !nCS;
  assign #7 so_d = so_bit;
  assign DO = so_on ? so_d : 1'bz;

  initial begin
    for (int i = 0; i < (1<<24); i++) mem[i] = 8'hFF;
`ifdef WEE2_CYCLE
    begin : load
      // Cycle mode: a binary image (little-endian words for the NORs),
      // handed over by the C++ harness under this instance's name.
      // (Set here, not by static initializers: those run once per program,
      // and the browser powers on a new machine in the same program.)
      string path, key;
      int cut, h, n;
      path = $sformatf("%m");
      key = "";
      cut = 0;
      for (int i = 0; i < path.len() - 5; i++) if (path[i] == ".") cut = i + 1;
      key = path.substr(cut, path.len() - 6);
      h = wee2_image_open(key);
      n = h < 0 ? 0 : wee2_image_size(h);
      for (int i = 0; i < n && i < $size(mem); i++) mem[i] = 8'(wee2_image_byte(h, i));
    end
`else
    begin : load
      static string f = "";
      static string path = $sformatf("%m");
      static string key = "";
      static int cut = 0;
      for (int i = 0; i < path.len() - 5; i++) if (path[i] == ".") cut = i + 1;
      key = path.substr(cut, path.len() - 6);
      void'($value$plusargs({key, "=%s"}, f));
      if (f != "") $readmemh(f, mem);
    end
`endif
  end

  always @(negedge nCS) begin nbit = 0; so_en <= 0; end
  always @(posedge nCS) so_en <= 0;

  always @(posedge CLK) if (!nCS) begin
    sh_in = {sh_in[6:0], DI};
    nbit++;
    if (nbit == 8) begin
      cmd = sh_in;
      if (cmd != 8'h03 && !warned) begin $display("%m: command %h not modelled", cmd); warned = 1; end
    end else if (cmd == 8'h03 && nbit > 8 && nbit <= 32) begin
      abuf = {abuf[22:0], DI};
      if (nbit == 32) addr = abuf;
    end
  end

  always @(negedge CLK) if (!nCS && cmd == 8'h03 && nbit >= 32) begin
    if ((nbit - 32) % 8 == 0) begin sh_out = mem[addr]; addr = addr + 24'd1; end
    so_bit <= sh_out[7 - (nbit - 32) % 8];
    so_en <= 1;
  end
endmodule
