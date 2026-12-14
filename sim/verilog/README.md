# wee2 logic simulation (SystemVerilog / Verilator)

A gate- and chip-level SystemVerilog model of the wee2 board, generated from the
routed layout so it matches the board exactly (including the address/data bus
permutation). Use it to check the hardware against a microstate emulator, cycle
by cycle.

## Files

| Path | What it is |
| --- | --- |
| `wee2_top.sv` | **Generated.** Structural netlist: one `wire` per board net, one instance per chip/connector. Do not edit. |
| `parts/<MPN>.sv` | One module per part type. Behavioural models for the core chips; port-only stubs for the rest. Never overwritten by the generator. |
| `tb_smoke.sv` | Self-checking smoke test of the flash, '16374 and '595 models on their own. |
| `../../scripts/gen_verilog.py` | The generator. |

## Regenerate the netlist

After any change to wiring or routing, from the project root:

```sh
ato build                                  # refresh the design and layout
"$(ato --python-path)" scripts/gen_verilog.py
```

It reads the live layout (designator, source address, pad → net), takes pin names
from each part's `.ato` definition and MPNs from the JLCPCB BOM. It creates a stub
only for a new part type; existing `parts/*.sv` files are left alone.

Netlist conventions:

- `addr[21:0]`, `data[31:0]`, `led[1:0]`, `spare[2:0]` are vectors; other nets are scalars.
- Each instance is commented with its design address (`// U5: core.reg[0]`) and each
  connection with its pad number.
- Passives are not instantiated. A net with a pull-up/down resistor says so in a
  comment on its `wire`; model the pull in your testbench if it matters
  (e.g. `tri1`/`tri0`, or a weak `assign (weak1, weak0)`).
- Names that start with a digit get an `n_` prefix (`74HC595D` → `n_74HC595D_118`).
- `gnd` and `vcc` are ordinary wires; drive them `0`/`1` from the testbench.

## Models

| Designator | Part | Model |
| --- | --- | --- |
| U3, U4 | SST39VF6401B 4M×16 NOR flash | Read when CE#=OE#=0, WE#=1. SST command sequences on WE# rising: word program (1→0 only), chip / sector (2 KW) / block (32 KW) erase, F0 reset. Starts erased; `INIT_FILE` parameter loads a `$readmemh` image. |
| U5, U6 | SN74LVC16374A 16-bit register | Two 8-bit positive-edge registers, 3-state outputs. |
| U14–U17 | 74HC595 | Shift (SHCP), storage (STCP), 3-state outputs, async clear, serial out Q7S. |
| U7 | LVC1G00 | NAND. |
| U8 | LVC1G240 | Inverting 3-state buffer. |
| U18 | LVC2G34 | Dual buffer. |
| U1 | LVC2G80 | Dual D flip-flop, inverted outputs. |
| U2 | LVC1G157 | 2:1 mux, `Y = S ? I1 : I0`. |
| U12 | 23LC1024 128 KB SPI SRAM | SPI mode 0/3: READ/WRITE/RDMR/WRMR; byte, page and sequential modes (sequential default, wraps at 128 KB). Streams one bit per SCK while CS# stays low, which is the composite video path. `bits_out` counts bits served since CS# fell. Dual/quad I/O and HOLD# not modelled. `INIT_FILE` loads a byte image. |
| U13 | SC16IS762 dual UART | SPI register access (R/nW, A[3:0], CH[1:0]; FIFO bursts), DLL/DLH baud from XTAL1 (14.318 MHz), 5–8N1, 64-byte FIFOs, LSR/TXLVL/RXLVL, GPIO IODir/IOState (PS/2 clock on GPIO0, data on GPIO1; output drives, input is high-Z). Channel A = console, B = RS-232. No interrupts, RTS/CTS or parity. Verilator only: Icarus 12 compiles it but crashes at run time (internal assertion) when the UART task loops run; `tb_rom` still passes in Icarus. Test: `tb_uart.sv`. |
| U9 | APX811-29 | Reset held low `T_RESET_NS` (default 240 ms) after start and after MR# release. |
| OSC1 | 14.31818 MHz oscillator | Free-running clock; Hi-Z when its enable pin is low. |

**Stubs (no behaviour):** FT2232H (U19), W25Q128 SPI flash,
SC16IS762 UART, MAX3232, AP2112K regulator, crystal and connectors. These are the
board's edges: drive and observe their nets from the testbench (SPI/UART
transactions), or write models in their stub files.

Limitations:

- **Zero delay.** Flash access time (70 ns), gate delays and program/erase busy
  time are not modelled. Check bus timing separately against the datasheets.
- Supply pins are ignored; there is no power-up or brown-out behaviour beyond the
  APX811 timer.
- Tri-state buses are `inout`; multiple enabled drivers resolve to `x`.

## Running

Needs Verilator ≥ 5 (for `--timing`) or Icarus. In the atopile IDE workspace
(Debian, no root), install both into `~/.local/eda` and load them:

```sh
bash scripts/install_eda.sh
source ~/.local/eda/env.sh
```

Verified there: the smoke test prints `PASS` in Verilator 5.032 and Icarus 12.0,
and `wee2_top` elaborates in both (`verilator --lint-only --timing --top wee2_top …`).

Smoke test:

```sh
verilator --binary --timing -Wno-fatal sim/verilog/tb_smoke.sv sim/verilog/parts/*.sv --top tb_smoke
./obj_dir/Vtb_smoke            # prints PASS
# or
iverilog -g2012 -o smoke sim/verilog/tb_smoke.sv sim/verilog/parts/*.sv && vvp smoke
```

Whole board: write a testbench that instantiates nothing and references
`wee2_top` hierarchically, or (simpler) make `wee2_top` your top and add an
`initial` block in a separate file bound to it. For example:

```systemverilog
module tb;
  wee2_top dut();
  assign dut.gnd = 1'b0;
  assign dut.vcc = 1'b1;
  defparam dut.U3.INIT_FILE = "rom_lo.hex";   // NOR tables
  defparam dut.U4.INIT_FILE = "rom_hi.hex";
  defparam dut.U9.T_RESET_NS = 1000;          // short reset for simulation
  always @(posedge dut.U5.P1CLK) $display("%t addr=%h data=%h", $time, dut.addr, dut.data);
endmodule
```

Compare that trace with your microstate emulator's.

Note the image layout: because the board's bus is permuted, the flash sees
`addr`/`data` bit *i* on whatever pin the routing chose. Build ROM images
through the same permutation (it is visible in `wee2_top.sv`: e.g. `.A21(addr[11])`),
or generate them from the netlist.

## Linting without a simulator

`slang` parses and elaborates the whole set:

```sh
pip install pyslang
python -c "import pyslang,glob;c=pyslang.ast.Compilation();[c.addSyntaxTree(pyslang.syntax.SyntaxTree.fromFile(f)) for f in glob.glob('sim/verilog/**/*.sv',recursive=True)];print([str(d.code) for d in c.getAllDiagnostics() if d.isError()])"
```
