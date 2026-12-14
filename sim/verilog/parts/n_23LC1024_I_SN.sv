`timescale 1ns/1ps
// Microchip 23LC1024 1 Mbit (128 KB) SPI SRAM. Written from the Microchip
// 23LC1024 datasheet (DS20005142); the library part ships no PDF here.
//
// SPI mode 0/3: SI sampled on SCK rising edge, SO changes on SCK falling edge,
// SO is high-Z while CS# is high. Instructions:
//   03 READ  + 24-bit address -> data out      02 WRITE + 24-bit address -> data in
//   05 RDMR  -> mode register                  01 WRMR  + mode byte
// Mode register bits 7:6 = 00 byte, 10 page (32-byte wrap), 01 sequential
// (default: wraps at the end of the array). Address bits 23:17 are ignored.
// Dual/quad I/O (3B EDIO, 38 EQIO, FF RSTIO) and HOLD# are not modelled;
// a dual/quad command is reported once and ignored.
//
// For video: in sequential READ the array streams one bit per SCK for as long
// as CS# stays low; `bits_out` counts the bits served since CS# fell.
/* verilator lint_off UNUSEDSIGNAL */
module n_23LC1024_I_SN #(parameter string INIT_FILE = "") (
  input  wire nCS, SCK, SI_SIO0,
  inout  wire SO_SIO1,
  input  wire SIO2, HOLDh_SIO3, VCC, VSS
);
`ifdef WEE2_CYCLE
  import "DPI-C" function int wee2_image_open(input string key);
  import "DPI-C" function int wee2_image_size(input int h);
  import "DPI-C" function int wee2_image_byte(input int h, input int i);
`endif
  logic [7:0]  mem [0:131071];
  logic [7:0]  mode = 8'h40;          // sequential
  logic [7:0]  cmd, sh_in, sh_out;
  logic [16:0] addr;
  logic [23:0] abuf;
  int          nbit;                  // SCK rising edges since CS# fell
  logic        so_en = 0, so_bit = 0;
  int unsigned bits_out;
  bit          warned = 0;

  // SO valid ~15 ns after SCK falls (datasheet tV <= 25 ns). The registers
  // latch miso on the clock edge just before SCK falls, so they capture the
  // bit driven during the previous cycle, as on the board.
  wire so_on, so_d;
  assign #15 so_on = so_en && !nCS;
  assign #15 so_d = so_bit;
  assign SO_SIO1 = so_on ? so_d : 1'bz;

  initial begin
    for (int i = 0; i < 131072; i++) mem[i] = 8'h00;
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
      // +<instance>=file (e.g. +U3=rom_lo.hex) overrides INIT_FILE. Needed
      // because hierarchical defparam is not supported by every simulator.
      static string f = INIT_FILE;
      static string path = $sformatf("%m");
      static string key = "";
      static int cut = 0;
      // %m is tb.dut.U3.load; take the segment before ".load".
      for (int i = 0; i < path.len() - 5; i++) if (path[i] == ".") cut = i + 1;
      key = path.substr(cut, path.len() - 6);
      void'($value$plusargs({key, "=%s"}, f));
      if (f != "") $readmemh(f, mem);
    end
`endif
  end

  function automatic logic [16:0] next(input logic [16:0] a);
    case (mode[7:6])
      2'b10:   return {a[16:5], 5'(a[4:0] + 5'd1)};   // page: wrap in 32 bytes
      2'b00:   return a;                               // byte mode: no advance
      default: return a + 17'd1;                       // sequential
    endcase
  endfunction

  always @(negedge nCS) begin nbit = 0; so_en <= 0; bits_out = 0; end
  always @(posedge nCS) so_en <= 0;

  // Input side: sample SI on rising SCK.
  always @(posedge SCK) if (!nCS) begin
    sh_in = {sh_in[6:0], SI_SIO0};
    nbit++;
    if (nbit == 8) begin
      cmd = sh_in;
      if ((cmd == 8'h3B || cmd == 8'h38 || cmd == 8'hFF) && !warned) begin
        $display("%m: dual/quad command %h not modelled", cmd); warned = 1;
      end
    end else if ((cmd == 8'h03 || cmd == 8'h02) && nbit > 8 && nbit <= 32) begin
      abuf = {abuf[22:0], SI_SIO0};
      if (nbit == 32) addr = abuf[16:0];
    end else if (cmd == 8'h02 && nbit > 32 && nbit % 8 == 0) begin
      mem[addr] = sh_in;
      addr = next(addr);
    end else if (cmd == 8'h01 && nbit == 16) begin
      mode = sh_in;
    end
  end

  // Output side: shift out on falling SCK, MSB first.
  always @(negedge SCK) if (!nCS) begin
    if (cmd == 8'h03 && nbit >= 32) begin
      if ((nbit - 32) % 8 == 0) begin
        sh_out = mem[addr];
        addr   = next(addr);
      end
      so_bit <= sh_out[7 - (nbit - 32) % 8];
      so_en <= 1;
      bits_out++;
    end else if (cmd == 8'h05 && nbit >= 8) begin
      so_bit <= mode[7 - (nbit - 8) % 8];
      so_en <= 1;
    end
  end
endmodule
