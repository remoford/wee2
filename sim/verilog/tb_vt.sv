`timescale 1ns/1ps
// Terminal test: a host sends +TEXT= over console_rx (8N1, +BAUD=, default
// 9622), then after +FRAMES= frames one frame of video is dumped to +DUMP=
// ("sync luma" per clock, for sim/rom/video_to_pgm.py). Verilator only.
module tb_vt;
  wee2_top dut();
  string text = "Hello, World!", dump = "video.txt";
  int baud = 9622, frames = 0, fd;
  logic rx = 1;
  always @(rx) dut.U19.txd_a = rx;
  task automatic send(byte b);
    realtime bit_t = 1s / baud;
    rx = 0; #(bit_t/2); $display("%t tx %h RXA=%b", $realtime, b, dut.U13.RXA); #(bit_t/2);
    for (int i = 0; i < 8; i++) begin rx = b[i]; #(bit_t); end
    rx = 1; #(bit_t);
  endtask
  initial begin
    void'($value$plusargs("TEXT=%s", text));
    foreach (text[i]) if (text[i] == "~") text[i] = 8'h0D; else if (text[i] == "^") text[i] = 8'h0A;
    void'($value$plusargs("BAUD=%d", baud));
    void'($value$plusargs("DUMP=%s", dump));
    void'($value$plusargs("FRAMES=%d", frames));
    if (frames == 0) frames = text.len() / 15 + 4;
    wait (dut.reset_n === 1'b1);
    #(20ms);
    foreach (text[i]) send(text[i]);
  end
  initial begin
    fd = $fopen(dump, "w");
    wait (dut.reset_n === 1'b1);
    wait (dut.ctl_oe_n === 1'b0);
    repeat (frames * 455 * 262) @(negedge dut.P2CLK);
    repeat (2 * 455 * 262) begin @(negedge dut.P2CLK); $fwrite(fd, "%b%b\n", dut.sync_buf, dut.luma_buf); end
    $fclose(fd);
    $display("DONE rxn=%0d scratch=%h cur=%h %h fb=%h %h lcr=%h dll=%h", dut.U13.rxn[0], dut.U12.mem[768], dut.U12.mem[784], dut.U12.mem[785], dut.U12.mem[16384], dut.U12.mem[16384+64], dut.U13.lcr[0], dut.U13.dll[0]);
    $finish;
  end
endmodule
