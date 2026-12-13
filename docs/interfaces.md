# Module interface contract

The plan is `plans/nor-state-machine-computer.html`. This file fixes the nets
between modules so each module can be written on its own. `src/main.ato`
composes the modules and joins ports of the same name.

## Conventions

- One module per file in `src/modules/`, type name as below. Each file also
  defines `<Type>Test`, a standalone build root (JLC stackup + `is_pcb`, a
  3.3 V `ELEC::V2::ElectricPowerBus` and, where used, a 5 V bus, one module
  instance). Build target names are already in `ato.yaml`.
- Rails: `.power_3v3` / `.power_5v` are `ELEC::V2::ElectricPowerInterface`
  (`.vcc`, `.gnd`). All grounds are common.
- Signals are raw `ELEC::Electrical` ports (arrays as `[N]ELEC::Electrical`).
- ICs are JLC library parts imported by catalog number
  (`@STD::Import { .org &= "jlc"; .project &= "C7665"; .version &= "0.1.0" }`)
  and wired pin by pin. Verify every pin against the datasheet.
- Passives: `ELEC::Resistor` / `ELEC::Capacitor` with value, tolerance and
  `PARTS::has_package_requirements` size 0402 (bulk caps larger as needed).
  Every IC supply pin gets a 100 nF decoupling cap.
- `_n` suffix = active low. Each pull resistor lives in the module named as its
  owner below; other modules must not add a second one.
- Logic is 3.3 V. Only the 5 V rail (USB, keyboard supply) exceeds it.

## Shared nets

| Net | Driven by | Used by | Pull (owner) |
|---|---|---|---|
| `addr[0..21]` | core: state register bytes 0–2 (run and PROG) | core: NOR A0–A21 | 10k down (core) |
| `data[0..31]` | core: NOR DQ (low NOR = 0–15, high NOR = 16–31); programmer: data 595s when `data_oe_n` low | core: register inputs | — |
| `clk` (core internal) | core: `clk_2x` ÷ 2 in a 74LVC2G80 flip-flop; DIP switch `clk_switch` (ON) selects `clk_2x` direct through a 74LVC1G157 mux | core: registers, SCK driver, reset synchroniser | — |
| `clk_2x` | core: 14.31818 MHz oscillator (stopped and Hi-Z while `prog_n` low); usb_power: `clk_step` through 1k (core) in PROG | core: divider and mux; peripherals: SC16IS762 XTAL1 (`uart_clk`) | — |
| `sck` | core: tristate inverter of `clk`, on only when `ctl_oe_n` low; usb_power: FT2232H BDBUS0 in PROG | peripherals, programmer (595 SRCLK) | 10k down (core) |
| `mosi` | core: register bit 24; usb_power: BDBUS1 in PROG | peripherals, programmer (595 SER) | — |
| `miso` | peripherals (flash, SRAM, UART SO); usb_power: `a21_set` through 1k (core) in PROG | core: register bit 21 D input (→ `addr[21]`); ps2_video: video luma buffer; usb_power: BDBUS2 | 47k down (core) |
| `cs_flash_n` | core: register bit 25; usb_power: BDBUS3 in PROG | peripherals | 10k up (core) |
| `cs_sram_n` | core: register bit 26; usb_power: BCBUS5 in PROG | peripherals | 10k up (core) |
| `cs_uart_n` | core: register bit 27 | peripherals (SC16IS762) | 10k up (core) |
| `sync` | core: register bit 28 (low = sync tip) | ps2_video | 10k up (core) |
| `ps2_clk`, `ps2_data` | keyboard (open collector); peripherals: SC16IS762 GPIO0 driven low to inhibit | peripherals: GPIO0 / GPIO1; ps2_video: Mini-DIN pins 5 / 1 | 10k up to 3.3 V (peripherals) |
| `reset_n` | core: supervisor output | core: reset synchroniser, `ctl_oe_n`; peripherals (SC16IS762 RESET) | — |
| `mr_n` | usb_power: BCBUS4 | core: supervisor manual reset | 10k up (core) |
| `prog_n` | usb_power: BDBUS4 (low = PROG mode) | core: oscillator tri-state pin, `ctl_oe_n` | 10k up (core) |
| `clk_step` | usb_power: BCBUS1 (PROG only; input otherwise) | core: `clk_2x` through 1k | — |
| `a21_set` | usb_power: BCBUS2 (PROG only; input otherwise) | core: `miso` through 1k | — |
| `nor_oe_n` | usb_power: BCBUS0 | core: both NOR OE# | 10k down (core) |
| `nor_we_n` | usb_power: BDBUS7 | core: both NOR WE# | 10k up (core) |
| `nor_ry_by_n` | core: both NOR RY/BY# (open drain) | usb_power: BCBUS3 | 10k up (core) |
| `latch` | usb_power: BDBUS5 | programmer: all 595 RCLK | 10k down (programmer) |
| `data_oe_n` | usb_power: BDBUS6 | programmer: 595 OE | 10k up (programmer) |
| `console_tx` | peripherals: SC16IS762 TXA | usb_power: FT2232H ADBUS1 (RXD) | — |
| `console_rx` | usb_power: FT2232H ADBUS0 (TXD) | peripherals: SC16IS762 RXA | — |

## Register bit map (= NOR data bit)

| Bits | Register byte / OE | Output |
|---|---|---|
| 0–20 | bytes 0–2, `addr_oe_n` | `addr[0..20]` (next state) |
| 21 | byte 2, `addr_oe_n` | `addr[21]`; D input is `miso`, not data[21] (MISO sample bit) |
| 22–23 | byte 2, `addr_oe_n` | `led[0..1]`: LEDs only |
| 24–28 | byte 3, `ctl_oe_n` | `mosi`, `cs_flash_n`, `cs_sram_n`, `cs_uart_n`, `sync` |
| 29–31 | byte 3, `ctl_oe_n` | `spare[0..2]`: 1x4 header, each also lights an LED |

NOR data bit 21 is ignored at run time.

LEDs: five red 0603 LEDs, active high (bit = 1 lights it), each output ->
1 kΩ -> LED -> GND, about 1.3 mA. Bits 22–23 stay driven in PROG, so those
LEDs flicker with the address loads; bits 29–31 go dark in PROG and reset.

Output enables (inside core):

- `addr_oe_n` = NOT `reset_n`, re-timed to rising `clk` by the second
  74LVC2G80 flip-flop. In reset the address pull-downs select address 0, so a
  run starts at ROM[0]. The address bytes stay enabled in PROG.
- `ctl_oe_n` = NAND(`prog_n`, `reset_n`). The control byte and the SCK driver
  are off in reset and in PROG, so the FT2232H owns `sck`, `mosi` and the
  chip selects while programming.

## Programming sequence (FT2232H channel B)

1. Pull `prog_n` low. The oscillator stops (Hi-Z); `clk_step` (BCBUS1) and
   `a21_set` (BCBUS2) become outputs; `nor_oe_n` (BCBUS0) high.
2. For each word: shift 32 bits MSB first into the 595s with
   data[20:0] = A20..A0, pulse `latch`, drive `data_oe_n` low, set `a21_set`
   to A21, then give `clk_step` two rising edges (one is enough with the DIP
   switch in fast mode; the second re-latches the same value). The address
   is now on `addr[0..21]`.
3. Run the SST command cycles (unlock 5555h/2AAAh, then program) the same
   way: each cycle is an address load as in step 2, then shift and latch the
   cycle's data word and pulse `nor_we_n` (BDBUS7) low. Poll
   `nor_ry_by_n` (BCBUS3) or DQ7 for completion.
4. To finish, set `data_oe_n` high, `nor_oe_n` low, `clk_step` and
   `a21_set` back to inputs, and release `prog_n`; pulse `mr_n` to restart
   from ROM[0].

There is no readback path. To verify, read through the SPI flash/console at
run time or re-program.

SPI flash programming: with `prog_n` low, the FT2232H drives `sck`, `mosi`,
`cs_flash_n` and reads `miso` as an ordinary MPSSE SPI master. Keep
`a21_set` an input (Hi-Z) then, or it loads `miso`.

## Modules and ports

| Type (file) | Ports |
|---|---|
| `Core` (core.ato) | power_3v3, addr[22], data[32], clk, clk_2x, clk_step, a21_set, sck, mosi, miso, cs_flash_n, cs_sram_n, cs_uart_n, sync, reset_n, mr_n, prog_n, nor_oe_n, nor_we_n, nor_ry_by_n |
| `Peripherals` (peripherals.ato) | power_3v3, sck, mosi, miso, cs_flash_n, cs_sram_n, cs_uart_n, reset_n, console_tx, console_rx, uart_clk, ps2_clk, ps2_data |
| `UsbPower` (usb_power.ato) | power_5v, power_3v3 (both sourced here), sck, mosi, miso, cs_flash_n, cs_sram_n, prog_n, latch, data_oe_n, nor_we_n, nor_oe_n, clk_step, a21_set, nor_ry_by_n, mr_n, console_tx, console_rx |
| `Programmer` (programmer.ato) | power_3v3, data[32], sck, mosi, latch, data_oe_n |
| `Ps2Video` (ps2_video.ato) | power_3v3, power_5v, miso, sync, ps2_clk, ps2_data |
