// wee2sim: the cycle-mode simulation from the command line.
//
//   wee2sim +U3=lo.bin +U4=hi.bin [+U10=flash.bin] [+U12=sram.bin]
//           [--frames N] [--text S] [--console S] [--keys 1C,F0,1C]
//           [--baud N] [--no-rts] [--pgm out.pgm] [--dump out.txt]
//           [+T_RESET_NS=ns] [+UARTDBG]
//
// Images are binary (the NORs as romc writes them: 4M little-endian words).
// --text is sent from the RS-232 host on the DE-9 (~ is CR, ^ is LF, ` is
// ESC, as in tb_vt), --console from the USB console, --keys as PS/2 scan
// codes, all from the first frame after reset. Prints what the board sent
// on both lines, the speed, and writes the last complete frame as a PGM.
#include "wee2.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>

static std::string unescape(std::string s) {
  for (auto &c : s) c = c == '~' ? '\r' : c == '^' ? '\n' : c == '`' ? '\x1b' : c;
  return s;
}

int main(int argc, char **argv) {
  long frames = 4;
  int baud = 9622;
  std::string text, console, keys, pgm, dumpf;
  bool rts = true;
  for (int i = 1; i < argc; i++) {
    std::string a = argv[i];
    auto next = [&]() -> std::string { if (i + 1 >= argc) { fprintf(stderr, "%s needs a value\n", a.c_str()); exit(2); } return argv[++i]; };
    if (a[0] == '+') {
      auto eq = a.find('=');
      if (eq != std::string::npos && a.size() > 4 && a.compare(a.size() - 4, 4, ".bin") == 0) {
        if (!Wee2::image_file(a.substr(1, eq - 1), a.substr(eq + 1))) { fprintf(stderr, "cannot read %s\n", a.c_str()); return 1; }
      }
    } else if (a == "--frames") frames = atol(next().c_str());
    else if (a == "--text") text = unescape(next());
    else if (a == "--console") console = unescape(next());
    else if (a == "--keys") keys = next();
    else if (a == "--baud") baud = atoi(next().c_str());
    else if (a == "--no-rts") rts = false;
    else if (a == "--pgm") pgm = next();
    else if (a == "--dump") dumpf = next();
    else { fprintf(stderr, "unknown option %s\n", a.c_str()); return 2; }
  }
  Wee2 w(argc, argv);
  w.set_baud(baud, baud);
  w.respect_rts = rts;
  if (!dumpf.empty()) w.dump = fopen(dumpf.c_str(), "w");

  auto t0 = std::chrono::steady_clock::now();
  while (w.in_reset() || w.cycles < 10) w.clock();
  long start = w.cycles;
  w.run(Wee2::LINE * Wee2::LINES);  // one frame for the program to set up
  for (char c : text) w.host_tx.q.push_back((uint8_t)c);
  for (char c : console) w.usb_tx.q.push_back((uint8_t)c);
  for (const char *p = keys.c_str(); *p; ) {
    w.key((uint8_t)strtol(p, (char **)&p, 16));
    w.run(Wee2::LINE * 40);           // the keyboard sends ~1 ms a byte
    if (*p == ',') p++;
  }
  long end = start + frames * Wee2::LINE * Wee2::LINES;
  while (w.cycles < end) w.clock();
  double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();

  if (w.dump) fclose(w.dump);
  printf("host got   (%zu): %s\n", w.host_rx.got.size(), w.host_rx.got.c_str());
  printf("console got(%zu): %s\n", w.usb_rx.got.size(), w.usb_rx.got.c_str());
  printf("host unsent: %zu, frames: %ld, luma high during sync: %ld clocks\n", w.host_tx.q.size(), w.frames, w.sync_hits);
  double t = w.cycles / (Wee2::MHZ * 1e6);
  printf("%ld clocks: machine %.3f s, wall %.2f s -> %.0f%% real time, %.2f MHz\n",
         w.cycles, t, s, 100 * t / s, w.cycles / s / 1e6);
  if (!pgm.empty()) {
    FILE *f = fopen(pgm.c_str(), "wb");
    fprintf(f, "P5 %d %d 255\n", w.line, Wee2::LINES);
    fwrite(w.frame.data(), 1, w.frame.size(), f);
    fclose(f);
  }
  return 0;
}
