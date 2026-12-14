`timescale 1ns/1ps
// Frame capture: samples sync_buf and luma_buf mid-cycle for NCLK clocks after
// reset and writes one "sync luma" line per clock to +DUMP=<file>.
// sim/rom/video_to_pgm.py turns the dump into an image.
module tb_video;
  wee2_top dut();
  int fd, nclk = 2 * 455 * 262;
  string dump = "video.txt";
  initial begin
    void'($value$plusargs("DUMP=%s", dump));
    void'($value$plusargs("NCLK=%d", nclk));
    fd = $fopen(dump, "w");
    wait (dut.reset_n === 1'b1);
    wait (dut.ctl_oe_n === 1'b0);
    for (int i = 0; i < nclk; i++) begin
      @(negedge dut.P2CLK);
      $fwrite(fd, "%b%b\n", dut.sync_buf, dut.luma_buf);
    end
    $fclose(fd);
    $display("DONE: %0d clocks", nclk);
    $finish;
  end
endmodule
