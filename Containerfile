# Development environment for wee2's software and simulation: Verilator and
# Icarus Verilog (the board model, sim/verilog), Python with Pillow (the ROM
# compiler and the VT tables, scripts/ and sim/rom), ngspice (sim/spice).
# Debian 13: Verilator 5.032, the version sim/verilog/README.md was checked
# with, and Pillow >= 10.3 (font.py's load_default_imagefont).
#
#   podman build -t wee2-sim -f Containerfile .
#   podman run --rm -v "$PWD":/work:Z -w /work wee2-sim make vt
#
# Or use the Makefile wrappers: make container, make container-vt, ...
# atopile itself (ato build, the layout scripts) is not in here.
FROM docker.io/library/debian:trixie

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        verilator iverilog ngspice make g++ \
        python3 python3-pil emscripten xfonts-base \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /work
CMD ["make", "help"]
