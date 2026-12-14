`timescale 1ns/1ps
// Terminal test: a host on the DB9 (J1) sends +TEXT= (8N1, +BAUD=, default
// 9622), honouring RTS (pin 7) before each character, then after +FRAMES= frames one frame of video is dumped to +DUMP=
// ("sync luma" per clock, for sim/rom/video_to_pgm.py). Verilator only.
module tb_vt;
  wee2_top dut();
  string text = "Hello, World!", dump = "video.txt";
  int baud = 9622, frames = 0, fd;
  logic rx = 1;
  always @(rx) dut.J1.rxd = ~rx;     // TTL 1 = mark = line 0
  int held = 0;
  task automatic send(byte b);
    realtime bit_t = 1s / baud;
    if (dut.J1.pad_7 !== 1'b1) begin held++; wait (dut.J1.pad_7 === 1'b1); end
    rx = 0; #(bit_t/2); #(bit_t/2);
    for (int i = 0; i < 8; i++) begin rx = b[i]; #(bit_t); end
    rx = 1; #(bit_t);
  endtask
  initial begin
    void'($value$plusargs("TEXT=%s", text));
    foreach (text[i]) if (text[i] == "~") text[i] = 8'h0D; else if (text[i] == "^") text[i] = 8'h0A; else if (text[i] == "`") text[i] = 8'h1B;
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
    $display("DONE held=%0d rec=%h", held, %h %h fb0=%h %h %h %h %h %h %h %h fb1=%h %h %h", dut.U12.mem[512], dut.U12.mem[513], dut.U12.mem[514], dut.U12.mem[16384], dut.U12.mem[16384+64], dut.U12.mem[16384+128], dut.U12.mem[16384+192], dut.U12.mem[16384+256], dut.U12.mem[16384+320], dut.U12.mem[16384+384], dut.U12.mem[16384+448], dut.U12.mem[16385], dut.U12.mem[16385+64], dut.U12.mem[16385+192]);
    $finish;
  end
endmodule
