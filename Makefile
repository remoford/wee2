# wee2's software and simulation. Everything runs in the wee2-sim container
# (Containerfile): make container once, then make container-<target>.
#
#   make vt              the VT program: NOR images and the SPI flash tables
#   make sim-smoke       the part models' smoke test (prints PASS)
#   make sim-vt          the board runs the VT program; TEXT is typed into
#                        the DE-9; a frame of video to build/vt.pgm
#   make container-vt    any target, inside the container
#   make container-run CMD="..."   any command inside the container
#
# Outputs go to build/ (ignored by git).

PYTHON ?= python3
B      := build
V      := sim/verilog
PARTS  := $(wildcard $(V)/parts/*.sv)
VFLAGS := --binary --timing -Wno-fatal -j 0

# What sim-vt types: ~ is CR, ^ is LF, ` is ESC (tb_vt.sv).
TEXT   ?= Hello, World!
FRAMES ?=

.PHONY: help vt sim-smoke sim-vt clean container container-run

help:
	@sed -n '2,13p' Makefile

# --- the VT program (sim/rom/vt) ---
VT_OUT := sim/rom/vt/build
$(VT_OUT)/vt_lo.hex $(VT_OUT)/vt_hi.hex $(VT_OUT)/flash.hex &: sim/rom/vt/*.py scripts/wasm.py scripts/romc.py $(V)/wee2_top.sv
	cd sim/rom/vt && $(PYTHON) vt.py
vt: $(VT_OUT)/vt_lo.hex

# --- simulation ---
$(B)/smoke/Vtb_smoke: $(V)/tb_smoke.sv $(PARTS)
	mkdir -p $(B)
	verilator $(VFLAGS) -Mdir $(B)/smoke --top tb_smoke $^
sim-smoke: $(B)/smoke/Vtb_smoke
	$<

$(B)/vt/Vtb_vt: $(V)/tb_vt.sv $(V)/wee2_top.sv $(V)/ps2_keyboard.sv $(PARTS)
	mkdir -p $(B)
	verilator $(VFLAGS) -Mdir $(B)/vt --top tb_vt $^
sim-vt: $(B)/vt/Vtb_vt $(VT_OUT)/vt_lo.hex
	$< +U3=$(VT_OUT)/vt_lo.hex +U4=$(VT_OUT)/vt_hi.hex +U10=$(VT_OUT)/flash.hex \
	   +T_RESET_NS=1000 '+TEXT=$(TEXT)' $(if $(FRAMES),+FRAMES=$(FRAMES)) +DUMP=$(B)/vt.txt
	$(PYTHON) sim/rom/video_to_pgm.py $(B)/vt.txt $(B)/vt.pgm

clean:
	rm -rf $(B) $(VT_OUT)

# --- container (podman) ---
PODMAN ?= podman
IMAGE  ?= wee2-sim
RUN    := $(PODMAN) run --rm -v "$(CURDIR)":/work:Z -w /work $(IMAGE)

container:
	$(PODMAN) build -t $(IMAGE) -f Containerfile .
container-run:
	$(RUN) $(CMD)
container-%:
	$(RUN) make $* $(if $(TEXT),'TEXT=$(TEXT)') $(if $(FRAMES),FRAMES=$(FRAMES))
