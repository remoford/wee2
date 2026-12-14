// The WebAssembly interface to wee2sim (see web/index.html): plain C
// functions over one Wee2. Strings and images go through the module's heap.
#include "wee2.h"
#include <emscripten.h>
#include <string>
#include <vector>

static Wee2 *w;
static std::string t_reset;

extern "C" {
// An image for a designator (U3, U4, U10, U12), from bytes at p (malloc'd by
// the page), before w2_start. Frees p.
EMSCRIPTEN_KEEPALIVE void w2_image(const char *key, uint8_t *p, int n) {
  Wee2::image(key, std::vector<uint8_t>(p, p + n));
  free(p);
}
// Power on: the reset supervisor holds reset for t_reset_ns.
EMSCRIPTEN_KEEPALIVE void w2_start(int t_reset_ns, int baud) {
  t_reset = "+T_RESET_NS=" + std::to_string(t_reset_ns);
  static char prog[] = "wee2";
  char *argv[] = {prog, (char *)t_reset.c_str(), nullptr};   // built each power-on
  w = new Wee2(2, argv);
  w->set_baud(baud, baud);
  w->clock();                     // the models load their images now
  Wee2::free_images();
}
// Power off: the machine and its memories are gone (w2_image and w2_start again).
EMSCRIPTEN_KEEPALIVE void w2_stop() { delete w; w = nullptr; }
// Run n machine clocks; returns the number of complete frames so far.
EMSCRIPTEN_KEEPALIVE int w2_run(int n) { w->run(n); return (int)w->frames; }
EMSCRIPTEN_KEEPALIVE const uint8_t *w2_frame() { return w->frame.data(); }
EMSCRIPTEN_KEEPALIVE double w2_sync_hits() { return (double)w->sync_hits; }
EMSCRIPTEN_KEEPALIVE int w2_line() { return w->line; }   // the frame's stride
EMSCRIPTEN_KEEPALIVE double w2_cycles() { return (double)w->cycles; }
// The RS-232 host on the DE-9 (port 0) and the USB console (port 1).
EMSCRIPTEN_KEEPALIVE void w2_send(int port, int b) { (port ? w->usb_tx : w->host_tx).q.push_back((uint8_t)b); }
EMSCRIPTEN_KEEPALIVE int w2_unsent(int port) { return (int)(port ? w->usb_tx : w->host_tx).q.size(); }
EMSCRIPTEN_KEEPALIVE int w2_recv(int port) {
  std::string &g = (port ? w->usb_rx : w->host_rx).got;
  if (g.empty()) return -1;
  int b = (uint8_t)g[0];
  g.erase(0, 1);
  return b;
}
EMSCRIPTEN_KEEPALIVE int w2_rts() { return w->top ? (int)w->in_reset() : 0; }
EMSCRIPTEN_KEEPALIVE void w2_key(int code) { w->key((uint8_t)code); }
}
