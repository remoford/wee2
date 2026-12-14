#include "wee2.h"
#include "Vwee2_sim.h"
#include "verilated.h"
#include <cstdio>
#include <map>

// ------------------------------------------------------- memory images (DPI)
static std::vector<std::vector<uint8_t>> g_img;
static std::map<std::string, int> g_key;

void Wee2::image(const std::string &key, std::vector<uint8_t> bytes) {
  g_key[key] = (int)g_img.size();
  g_img.push_back(std::move(bytes));
}
bool Wee2::image_file(const std::string &key, const std::string &path) {
  FILE *f = fopen(path.c_str(), "rb");
  if (!f) return false;
  std::vector<uint8_t> b;
  uint8_t buf[1 << 16];
  size_t n;
  while ((n = fread(buf, 1, sizeof buf, f)) > 0) b.insert(b.end(), buf, buf + n);
  fclose(f);
  image(key, std::move(b));
  return true;
}
void Wee2::free_images() {
  for (auto &v : g_img) std::vector<uint8_t>().swap(v);
}
extern "C" int wee2_image_open(const char *key) {
  auto it = g_key.find(key);
  return it == g_key.end() ? -1 : it->second;
}
extern "C" int wee2_image_size(int h) { return (int)g_img[h].size(); }
extern "C" int wee2_image_byte(int h, int i) { return g_img[h][i]; }

// ------------------------------------------------------------- serial lines
void SerialTx::clock(bool may_start) {
  if (i == -2) {
    if (q.empty() || !may_start) return;
    i = -1; t = 0; out = 0;
    return;
  }
  if (++t < bit) return;
  t -= bit;
  i++;
  if (i < 8) out = (q.front() >> i) & 1;
  else if (i == 8) out = 1;
  else { q.pop_front(); i = -2; }
}
void SerialRx::clock(int ttl) {
  if (i == -2) {
    if (prev && !ttl) { i = -1; t = 0; b = 0; }
  } else {
    double want = i == -1 ? bit / 2 : bit;
    if (++t >= want) {
      t -= want;
      if (i >= 0 && i < 8) b |= ttl << i;
      if (i == 8) { got += (char)b; i = -2; } else i++;
    }
  }
  prev = ttl;
}

// ------------------------------------------------------------------- board
Wee2::Wee2(int argc, char **argv) {
  ctx = new VerilatedContext;
  if (argc) ctx->commandArgs(argc, argv);
  top = new Vwee2_sim{ctx};
  top->mclk = 0;
  top->host_rxd = 0;              // mark (idle)
  top->host_cts = 1;              // space: clear to send
  top->usb_txd = 1;
  top->kbd_byte = 0;
  top->kbd_seq = 0;
  set_baud(9622, 9622);
}
Wee2::~Wee2() { top->final(); delete top; delete ctx; }

void Wee2::set_baud(int host, int console) {
  host_tx.bit = host_rx.bit = MHZ * 1e6 / host;
  usb_tx.bit = usb_rx.bit = MHZ * 1e6 / console;
}
void Wee2::key(uint8_t code) { keys.push_back(code); }
bool Wee2::in_reset() const { return !top->reset_n; }

void Wee2::clock() {
  // The host and console lines change with the clock's rising edge.
  host_tx.clock(!respect_rts || top->host_rts);
  usb_tx.clock(true);
  top->host_rxd = !host_tx.out;   // line logic: TTL 1 (mark) is line 0
  top->usb_txd = usb_tx.out;
  if (!keys.empty()) { top->kbd_byte = keys.front(); top->kbd_seq = ++seq; keys.pop_front(); }
  top->mclk = 1; top->eval();
  top->mclk = 0; top->eval();
  cycles++;
  host_rx.clock(!top->host_txd);
  usb_rx.clock(top->usb_rxd);

  // Video, sampled mid-cycle (after the falling edge), as tb_video does.
  int s = top->sync, l = top->luma;
  if (!s && l) sync_hits++;
  if (dump) fprintf(dump, "%d%d\n", s, l);
  // The line length: the distance between falling sync edges (a line's
  // hsync; the broad vsync pulses start a line too).
  if (prev_sync && !s) {
    long d = cycles - last_fall;
    if (last_fall >= 0 && d >= 400 && d <= 520 && d != line && idx < 0) line = (int)d;
    last_fall = cycles;
  }
  prev_sync = s;
  low = s ? 0 : low + 1;
  if (low == line / 2 + 1 && (idx < 0 || idx >= (long)line * 3)) {
    // a broad (vertical) sync pulse: the frame began where this run did
    idx = low - 1;
    cur.assign((size_t)line * LINES, 0);
  }
  if (idx >= 0) {
    if (idx < (long)cur.size()) cur[idx] = s ? (l ? 255 : 80) : 0;
    if (++idx == (long)cur.size()) { frame = cur; frames++; idx = -1; }
  }
}
