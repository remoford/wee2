# wee2's software and simulation. Everything runs in the wee2-sim container
# (Containerfile): make container once, then make container-<target>.
#
#   make vt              the VT program: NOR images and the SPI flash tables
#   make sim             wee2sim, the standard simulation (cycle mode: the
#                        board's Verilog without --timing, clocked from C++,
#                        faster than real time; sim/cycle, sim/verilog/wee2_sim.sv)
#   make sim-vt          the VT program on wee2sim; TEXT on the USB console
#                        line (for now), FRAMES frames; the last frame to build/vt.pgm
#   make sim-echo        the serial echo test (sim/rom/test/echo.py) on wee2sim
#   make test            the part tests, and wee2sim against the reference
#   make board           check the board's source, sim/verilog/wee2_top.sv
#                        (scripts/svboard.py): nets, pads, pull resistors
#   make review          pre-order checks of the board (tools/review): build/review/,
#                        including that atopile's layout matches wee2_top.sv
#   make ref-vt          the VT program on the reference model (--timing)
#   make web             wee2sim in WebAssembly with a page, in build/web
#                        (the VT program's images); make serve: on :8000
#   make container-vt    any target, inside the container
#   make kicad           KiCad's PCB editor on your screen (the wee2-kicad
#                        container: make kicad-image once); make kicad-run
#                        CMD="..." runs a command beside it (its API socket)
#   make container-run CMD="..."   any command inside the container
#
# The reference model is the same Verilog with --timing: event-driven, the
# 14.318 MHz oscillator and delays included, ~10x slower. `make test` checks
# that wee2sim gives the same picture. Outputs go to build/ (ignored by git).

PYTHON ?= python3
B      := build
V      := sim/verilog
PARTS  := $(wildcard $(V)/parts/*.sv)
O3     := -MAKEFLAGS OPT_FAST=-O3 -MAKEFLAGS OPT_GLOBAL=-O3
VFLAGS := --binary --timing -Wno-fatal -j 0 $(O3)

# What sim-vt sends: ~ is CR, ^ is LF, ` is ESC.
TEXT   ?= Hello, World!
FRAMES ?= 8

.PHONY: review board kicad kicad-image kicad-run help vt sim sim-vt sim-echo test test-parts test-cycle ref-vt web serve clean container container-run

help:
	@sed -n '2,27p' Makefile

# --- ROM programs ---
VT_OUT := sim/rom/vt/build
$(VT_OUT)/vt_lo.bin $(VT_OUT)/vt_hi.bin $(VT_OUT)/flash.bin &: sim/rom/vt/*.py scripts/wasm.py scripts/romc.py $(V)/wee2_top.sv
	cd sim/rom/vt && $(PYTHON) vt.py
vt: $(VT_OUT)/vt_lo.bin

T_OUT := sim/rom/test/build
$(T_OUT)/echo_lo.bin: sim/rom/test/echo.py scripts/wasm.py scripts/romc.py $(V)/wee2_top.sv
	$(PYTHON) sim/rom/test/echo.py
$(T_OUT)/count_lo.hex: sim/rom/test/count.states scripts/romc.py $(V)/wee2_top.sv
	$(PYTHON) scripts/romc.py sim/rom/test/count.states -o $(T_OUT)/count
SC_OUT := sim/rom/scanout/build
$(SC_OUT)/scanout_lo.bin $(SC_OUT)/pattern.bin &: sim/rom/scanout/*.py scripts/wasm.py scripts/romc.py $(V)/wee2_top.sv
	cd sim/rom/scanout && $(PYTHON) scanout.py && $(PYTHON) pattern.py

# --- the standard simulation: wee2sim (cycle mode) ---
CYCLE_SV  := $(V)/wee2_sim.sv $(V)/wee2_top.sv $(V)/ps2_keyboard_cycle.sv $(PARTS)
CYCLE_CPP := sim/cycle/wee2.cpp sim/cycle/main.cpp
WEE2SIM   := $(B)/cycle/wee2sim
$(WEE2SIM): $(CYCLE_SV) $(CYCLE_CPP) sim/cycle/wee2.h
	mkdir -p $(B)
	verilator --cc --exe --build --no-timing -DWEE2_CYCLE -O3 -Wno-fatal -j 0 $(O3) \
	  --top-module wee2_sim -Mdir $(B)/cycle -CFLAGS -I$(CURDIR)/sim/cycle -o wee2sim \
	  $(CYCLE_SV) $(CYCLE_CPP)
sim: $(WEE2SIM)

sim-vt: $(WEE2SIM) $(VT_OUT)/vt_lo.bin
	$(WEE2SIM) +U3=$(VT_OUT)/vt_lo.bin +U4=$(VT_OUT)/vt_hi.bin +U10=$(VT_OUT)/flash.bin \
	  +T_RESET_NS=1000 --console '$(TEXT)' --frames $(FRAMES) --pgm $(B)/vt.pgm

sim-echo: $(WEE2SIM) $(T_OUT)/echo_lo.bin
	$(WEE2SIM) +U3=$(T_OUT)/echo_lo.bin +U4=$(T_OUT)/echo_hi.bin +T_RESET_NS=1000 \
	  --text 'Hello from the host!' --frames 4 | tee $(B)/echo.out
	grep -q '^host got   (20): Hello from the host!$$' $(B)/echo.out && echo "echo: PASS"

# --- tests ---
test: test-parts test-cycle

# The part models' own tests and the ROM compiler's, on the reference model.
REF_TBS := tb_smoke tb_uart tb_ps2 tb_rom
$(B)/ref/tb_smoke/Vtb_smoke: $(V)/tb_smoke.sv $(PARTS)
$(B)/ref/tb_uart/Vtb_uart: $(V)/tb_uart.sv $(PARTS)
$(B)/ref/tb_ps2/Vtb_ps2: $(V)/tb_ps2.sv $(V)/ps2_keyboard.sv $(PARTS)
$(B)/ref/tb_rom/Vtb_rom: $(V)/tb_rom.sv $(V)/wee2_top.sv $(PARTS)
$(B)/ref/tb_video/Vtb_video: $(V)/tb_video.sv $(V)/wee2_top.sv $(V)/ps2_keyboard.sv $(PARTS)
$(B)/ref/tb_vt/Vtb_vt: $(V)/tb_vt.sv $(V)/wee2_top.sv $(V)/ps2_keyboard.sv $(PARTS)
# The programming path (FT2232H MPSSE emulated): sim/prog/gen_prog_test.py.
$(B)/tb_prog_ops.svh: sim/prog/gen_prog_test.py scripts/romc.py $(V)/wee2_top.sv
	$(PYTHON) sim/prog/gen_prog_test.py
$(B)/ref/tb_prog/Vtb_prog: $(V)/tb_prog.sv $(V)/wee2_top.sv $(PARTS) $(B)/tb_prog_ops.svh
	mkdir -p $(dir $@)
	verilator $(VFLAGS) -I$(B) -Mdir $(dir $@) --top tb_prog $(filter %.sv,$^) >$@.log 2>&1 || (tail -20 $@.log; false)
$(B)/ref/%:
	mkdir -p $(dir $@)
	verilator $(VFLAGS) -Mdir $(dir $@) --top $(notdir $(patsubst %/,%,$(dir $@))) $^ >$@.log 2>&1 || (tail -20 $@.log; false)
test-parts: $(foreach t,$(REF_TBS),$(B)/ref/$(t)/V$(t)) $(T_OUT)/count_lo.hex $(B)/ref/tb_prog/Vtb_prog
	$(B)/ref/tb_smoke/Vtb_smoke | grep -q PASS && echo "tb_smoke: PASS"
	$(B)/ref/tb_uart/Vtb_uart | grep -q PASS && echo "tb_uart: PASS"
	$(B)/ref/tb_ps2/Vtb_ps2 | grep PASS
	$(B)/ref/tb_rom/Vtb_rom +U3=$(T_OUT)/count_lo.hex +U4=$(T_OUT)/count_hi.hex +T_RESET_NS=500 | grep PASS
	$(B)/ref/tb_prog/Vtb_prog +T_RESET_NS=1000 | grep PASS

# wee2sim against the reference: the same scanout frame, byte for byte, and
# the echo test.
test-cycle: $(WEE2SIM) $(B)/ref/tb_video/Vtb_video $(SC_OUT)/scanout_lo.bin sim-echo
	$(B)/ref/tb_video/Vtb_video +U3=$(SC_OUT)/scanout_lo.hex +U4=$(SC_OUT)/scanout_hi.hex \
	  +U12=$(SC_OUT)/pattern.hex +T_RESET_NS=1000 +DUMP=$(B)/ref_scan.txt >/dev/null
	$(PYTHON) sim/rom/video_to_pgm.py $(B)/ref_scan.txt $(B)/ref_scan.pgm >/dev/null
	$(WEE2SIM) +U3=$(SC_OUT)/scanout_lo.bin +U4=$(SC_OUT)/scanout_hi.bin +U12=$(SC_OUT)/pattern.bin \
	  +T_RESET_NS=1000 --frames 3 --pgm $(B)/cyc_scan.pgm >/dev/null
	cmp $(B)/cyc_scan.pgm $(B)/ref_scan.pgm && echo "test-cycle: wee2sim's frame == the reference's"

# --- the reference model (--timing) ---
ref-vt: $(B)/ref/tb_vt/Vtb_vt $(VT_OUT)/vt_lo.bin
	$< +U3=$(VT_OUT)/vt_lo.hex +U4=$(VT_OUT)/vt_hi.hex +U10=$(VT_OUT)/flash.hex \
	   +T_RESET_NS=1000 '+TEXT=$(TEXT)' +FRAMES=$(FRAMES) +DUMP=$(B)/ref_vt.txt
	$(PYTHON) sim/rom/video_to_pgm.py $(B)/ref_vt.txt $(B)/ref_vt.pgm

# --- the browser build: wee2sim in WebAssembly (emscripten) ---
WEB   := $(B)/web
VLINC := $(shell verilator --getenv VERILATOR_ROOT 2>/dev/null)/include
$(WEB)/wee2.js: $(CYCLE_SV) sim/cycle/wee2.cpp sim/cycle/wee2.h sim/cycle/web.cpp
	mkdir -p $(B)/wasm/gen $(WEB)
	verilator --cc --no-timing -DWEE2_CYCLE -O3 -Wno-fatal --top-module wee2_sim -Mdir $(B)/wasm/gen $(CYCLE_SV) >/dev/null
	em++ -O3 -std=c++20 -I$(B)/wasm/gen -I$(VLINC) -I$(VLINC)/vltstd -Isim/cycle -DVL_IGNORE_UNKNOWN_ARCH -include cstdint \
	  $(B)/wasm/gen/Vwee2_sim*.cpp $(VLINC)/verilated.cpp $(VLINC)/verilated_dpi.cpp $(VLINC)/verilated_threads.cpp \
	  sim/cycle/wee2.cpp sim/cycle/web.cpp \
	  -sMODULARIZE -sEXPORT_NAME=Wee2Module -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=134217728 \
	  -sEXPORTED_FUNCTIONS=_malloc,_free -sEXPORTED_RUNTIME_METHODS=HEAPU8,stringToNewUTF8 -o $@
$(WEB)/index.html: sim/web/index.html
	mkdir -p $(WEB) && cp $< $@
$(WEB)/roms.json: $(VT_OUT)/vt_lo.bin
	mkdir -p $(WEB)
	for f in vt_lo vt_hi flash; do gzip -9 -c $(VT_OUT)/$$f.bin > $(WEB)/$$f.bin.gz; done
	printf '%s\n' '{"title": "the terminal (an early version)", "baud": 9622, "port": 1, "keys": 1,' \
	  ' "note": "This early terminal reads text from the USB console line; it has no keyboard support yet, so your typing goes down that line.",' \
	  ' "images": {"U3": "vt_lo.bin", "U4": "vt_hi.bin", "U10": "flash.bin"}}' > $@
web: $(WEB)/wee2.js $(WEB)/index.html $(WEB)/roms.json
serve: web
	cd $(WEB) && $(PYTHON) -m http.server 8000

# --- the board: sim/verilog/wee2_top.sv is its source, edited by hand ---
board:
	$(PYTHON) scripts/svboard.py

# --- pre-order review of the board (layout, BOM, CPL, gerbers) ---
review:
	$(PYTHON) tools/review/review.py

clean:
	rm -rf $(B) $(VT_OUT) $(T_OUT) $(SC_OUT)

# --- container (podman) ---
PODMAN ?= podman
IMAGE  ?= wee2-sim
RUN    := $(PODMAN) run --rm -v "$(CURDIR)":/work:Z -w /work $(IMAGE)

container:
	$(PODMAN) build -t $(IMAGE) -f Containerfile .
container-run:
	$(RUN) $(CMD)
container-%:
	$(RUN) make $* 'TEXT=$(TEXT)' FRAMES=$(FRAMES)

# --- KiCad (Containerfile.kicad): the GUI on the host's display, scripts beside it ---
KIMAGE ?= wee2-kicad
KIHOME := build/kicad/home
KIGUI  := --userns=keep-id -e DISPLAY=$(DISPLAY) -e XAUTHORITY=/tmp/.xauth -e GDK_BACKEND=x11 \
          -e NO_AT_BRIDGE=1 -e LIBGL_ALWAYS_SOFTWARE=1 -e HOME=/work/$(KIHOME) \
          -v $(XAUTHORITY):/tmp/.xauth:ro -v /tmp/.X11-unix:/tmp/.X11-unix:ro
# Software OpenGL: Debian 13's Mesa doesn't know newer Intel GPUs, and GL
# through the GPU hangs there.

kicad-image:
	$(PODMAN) build -t $(KIMAGE) -f Containerfile.kicad .
$(KIHOME)/.config/kicad/9.0/kicad_common.json:
	mkdir -p $(dir $@)
	$(PODMAN) run --rm $(KIMAGE) cat /usr/share/kicad/template/fp-lib-table > $(dir $@)fp-lib-table
	printf '(sym_lib_table\n  (version 7)\n)\n' > $(dir $@)sym-lib-table
	printf '{"api": {"enable_server": true, "interpreter_path": "/opt/py/bin/python3"},\n "system": {"first_run_shown": true}}\n' > $@
kicad: $(KIHOME)/.config/kicad/9.0/kicad_common.json
	-$(PODMAN) rm -f wee2-kicad-gui >/dev/null 2>&1
	rm -f kicad/~*.lck   # left by a KiCad that was stopped, not closed
	$(PODMAN) run -d --name wee2-kicad-gui $(KIGUI) -v "$(CURDIR)":/work:Z -w /work $(KIMAGE) pcbnew $(BOARD)
kicad-run:
	$(PODMAN) exec wee2-kicad-gui $(CMD)
