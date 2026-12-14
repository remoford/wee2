`timescale 1ns/1ps
// SST39VF6401B 4M x16 parallel NOR flash (Microchip DS S71288).
// Read: DQ driven when CE#=OE#=0, WE#=1. Zero-delay (TAA 70 ns is not modelled;
// keep the bus cycle >= 70 ns in your timing checks).
// Write: SST command sequences on WE# rising edge (CE#=0). Command addresses
// are A10-A0 only (Microchip DS S71288 Table 6: "Address format A10-A0 (Hex).
// Addresses A11-A21 can be VIL or VIH, but no other value"):
//   AA@555, 55@2AA, A0@555, data@addr  -> Word-Program (bits only 1->0)
//   AA,55,80@555, AA,55, then 10@555    -> Chip-Erase
//                                  30@SA   -> Sector-Erase (2 KWord, A21..A11)
//                                  50@BA   -> Block-Erase  (32 KWord, A21..A15)
//   F0 at any address                      -> reset to read
// Programs and erases complete instantly (no toggle-bit busy period).
// INIT_FILE (or plusarg +<instance>=file): $readmemh image, one 16-bit word per line, loaded at time 0.
/* verilator lint_off UNUSEDSIGNAL */
module SST39VF6401B_70_4I_EKE #(parameter string INIT_FILE = "") (
  input  wire A0, A1, A2, A3, A4, A5, A6, A7, A8, A9, A10,
  input  wire A11, A12, A13, A14, A15, A16, A17, A18, A19, A20, A21,
  inout  wire DQ0, DQ1, DQ2, DQ3, DQ4, DQ5, DQ6, DQ7,
  inout  wire DQ8, DQ9, DQ10, DQ11, DQ12, DQ13, DQ14, DQ15,
  input  wire nCE, nOE, nWE, nRST, nWP,
  input  wire VDD, VSS_27, VSS_46, NC_15, NC_47
);
`ifdef WEE2_CYCLE
  import "DPI-C" function int wee2_image_open(input string key);
  import "DPI-C" function int wee2_image_size(input int h);
  import "DPI-C" function int wee2_image_byte(input int h, input int i);
`endif
  logic [15:0] mem [0:(1<<22)-1];
  wire  [21:0] a = {A21,A20,A19,A18,A17,A16,A15,A14,A13,A12,A11,
                    A10,A9,A8,A7,A6,A5,A4,A3,A2,A1,A0};
  wire  [15:0] din = {DQ15,DQ14,DQ13,DQ12,DQ11,DQ10,DQ9,DQ8,
                      DQ7,DQ6,DQ5,DQ4,DQ3,DQ2,DQ1,DQ0};
  wire  rd = !nCE && !nOE && nWE && nRST;
  wire  [15:0] dout = rd ? mem[a] : 16'hzzzz;
  assign {DQ15,DQ14,DQ13,DQ12,DQ11,DQ10,DQ9,DQ8,
          DQ7,DQ6,DQ5,DQ4,DQ3,DQ2,DQ1,DQ0} = dout;

  initial begin
    for (int i = 0; i < (1<<22); i++) mem[i] = 16'hFFFF;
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
      for (int i = 0; i < n / 2 && i < $size(mem); i++) mem[i] = 16'(wee2_image_byte(h, 2 * i) | wee2_image_byte(h, 2 * i + 1) << 8);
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

  // Command state: 0 idle, 1 got AA, 2 got 55, 3 program armed,
  // 4 got 80, 5 got 80+AA, 6 got 80+AA+55 (erase select)
  int st = 0;
  wire [10:0] lo = a[10:0];          // command addresses: A10-A0
  always @(posedge nWE or negedge nRST) if (!nRST) st <= 0;
  else if (!nCE) begin
    if (din[7:0] == 8'hF0) st <= 0;
    else case (st)
      0: st <= (lo == 11'h555 && din[7:0] == 8'hAA) ? 1 : 0;
      1: st <= (lo == 11'h2AA && din[7:0] == 8'h55) ? 2 : 0;
      2: st <= (lo == 11'h555 && din[7:0] == 8'hA0) ? 3 :
               (lo == 11'h555 && din[7:0] == 8'h80) ? 4 : 0;
      3: begin mem[a] <= mem[a] & din; st <= 0; end
      4: st <= (lo == 11'h555 && din[7:0] == 8'hAA) ? 5 : 0;
      5: st <= (lo == 11'h2AA && din[7:0] == 8'h55) ? 6 : 0;
      6: begin
           if (lo == 11'h555 && din[7:0] == 8'h10)
             for (int i = 0; i < (1<<22); i++) mem[i] <= 16'hFFFF;
           else if (din[7:0] == 8'h30)
             for (int i = 0; i < 2048; i++) mem[{a[21:11], 11'(i)}] <= 16'hFFFF;
           else if (din[7:0] == 8'h50)
             for (int i = 0; i < 32768; i++) mem[{a[21:15], 15'(i)}] <= 16'hFFFF;
           st <= 0;
         end
      default: st <= 0;
    endcase
  end
endmodule
