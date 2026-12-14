// wee2's cycle-mode simulation: the Verilated board (sim/verilog/wee2_sim.sv,
// built with WEE2_CYCLE) and everything at its edges: the machine clock, the
// RS-232 host on the DE-9, the USB console, a PS/2 keyboard and the video.
// Shared by the command-line runner (main.cpp) and the WebAssembly build.
#pragma once
#include <cstdint>
#include <deque>
#include <string>
#include <vector>

class Vwee2_sim;
class VerilatedContext;

// An asynchronous serial line, 8N1, timed in machine clocks.
struct SerialTx {                 // our side sends
  double bit = 744.0;             // machine clocks a bit (7159090 / baud)
  std::deque<uint8_t> q;
  int i = -2;                     // -2 idle, -1 start, 0..7 data, 8 stop
  double t = 0;
  int out = 1;                    // TTL level now (1 = mark, idle)
  void clock(bool may_start);
};
struct SerialRx {                 // our side receives
  double bit = 744.0;
  int i = -2;
  double t = 0;
  int prev = 1;
  uint8_t b = 0;
  std::string got;
  void clock(int ttl);
};

class Wee2 {
public:
  static constexpr int LINE = 455, LINES = 262;   // LINE: the default; `line` is measured
  static constexpr double MHZ = 7.15909;

  explicit Wee2(int argc = 0, char **argv = nullptr);
  ~Wee2();
  // Memory images by board designator (U3/U4 the NORs, little-endian words;
  // U10 the SPI flash; U12 the SPI SRAM). Before the first clock.
  static void image(const std::string &key, std::vector<uint8_t> bytes);
  static bool image_file(const std::string &key, const std::string &path);
  static void free_images();      // after the first clock: the models have copied them

  void clock();                   // one machine clock
  void run(long n) { while (n-- > 0) clock(); }
  void set_baud(int host, int console);

  // The RS-232 host on the DE-9: bytes to send (paced by the board's RTS
  // when respect_rts), and what the board sent.
  SerialTx host_tx;  SerialRx host_rx;  bool respect_rts = true;
  // The USB console (FT2232H channel A).
  SerialTx usb_tx;   SerialRx usb_rx;
  void key(uint8_t scan_code);    // queue a PS/2 scan code

  // Video: the last complete frame, LINES x line, 0 sync, 80 black, 255 lit.
  // line is the program's line length in clocks, measured from its sync
  // (455 for NTSC's colour timing; the terminal uses 456).
  int line = LINE;
  std::vector<uint8_t> frame = std::vector<uint8_t>(LINE * LINES, 0);
  long frames = 0, cycles = 0;
  // Luma is MISO itself (no gate): a device driving a 1 while sync is low
  // lifts the sync tip (~0.7 V through the DAC's resistors), which a TV
  // does not see as sync. Counted here, clock by clock.
  long sync_hits = 0;
  FILE *dump = nullptr;           // optional: "sync luma" per clock

  bool in_reset() const;
  Vwee2_sim *top;
private:
  VerilatedContext *ctx;
  std::vector<uint8_t> cur = std::vector<uint8_t>(LINE * LINES, 0);
  long idx = -1, low = 0;         // position in the frame (-1: not locked); sync-low run
  long last_fall = -1;            // the clock of the last falling sync edge
  int prev_sync = 1;
  uint8_t seq = 0;
  std::deque<uint8_t> keys;       // to the keyboard model, one a clock
};
