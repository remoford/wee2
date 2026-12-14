"""Echo: UART channel B (the DE-9) sends back every byte it receives.
A test of the serial path both ways (cycle mode: make sim-echo). No video.
Each UART transaction is followed by 2 idle clocks: the SC16IS762 wants CS
high for at least 200 ns between transactions (tCSW), and a clock is 140 ns."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import wasm

CH = 1                                   # channel B
DIVISOR = 93                             # 14.31818 MHz / 16 / 93 = 9622 baud
RXLVL, RHR, THR = 0x80 | 9 << 3 | CH << 1, 0x80 | CH << 1, CH << 1

c = wasm.Code()
c.op({}, note="reset")
c.idle(4)
for reg, val in [(3, 0x80), (0, DIVISOR & 0xFF), (1, DIVISOR >> 8), (3, 0x03), (2, 0x07),
                 (3, 0xBF), (2, 0xD0), (3, 0x03), (4, 0x04), (6, 0x4C), (4, 0x00)]:
    c.spi_const("cs_uart_n", (reg << 3 | CH << 1) << 8 | val, 16)
    c.idle(2)
c.label("loop")
c.spi_const("cs_uart_n", RXLVL, 8)
c.spi_read("cs_uart_n", "n", 8)
c.op({}, step=lambda v, m: ({}, "loop") if v["n"] == 0 else ({}, None))
c.idle(1)
c.spi_const("cs_uart_n", RHR, 8)
c.spi_read("cs_uart_n", "b", 8)
c.idle(2)
c.spi_const("cs_uart_n", THR, 8)
c.spi_var("cs_uart_n", "b", 8, keep=False)
c.op({})
c.op({}, jump="loop")
a = c.assemble(start_label="nowhere", frame=None, sync_fn=None)
out = pathlib.Path(__file__).parent / "build"
out.mkdir(exist_ok=True)
a.write(out / "echo")
print(len(a), "states")
