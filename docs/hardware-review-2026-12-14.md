# wee2 hardware review before ordering (2026-12-14)

The board as generated on the atopile-board branch (manufacturing outputs of
12-14 06:47, `manufacturing/default/default.jlcpcb/`) was taken through a
JLCPCB quote. Its parts were checked against their makers' datasheets, its
nets (passives included) rebuilt from the layout, and its NOR programming
path simulated. Datasheets came from LCSC and the makers; FTDI's FT2232H
datasheet from a mirror (FTDI's site refuses automated downloads).

**Verdict: do not order this revision.** The FT2232H's default pin states
fight the machine's own signals (section 1), which needs a layout change.

Everything else checked out:

- every IC's pinout against its datasheet;
- the supplies, the USB wiring, the connectors and the LEDs' polarity;
- every passive's value;
- the bus timing (but for the UART's tCSS);
- the video levels;
- power-up and reset (ngspice);
- a simulation of the NOR programming path (section 5).

## Fixes for the next revision

Must:

1. **Isolate the FT2232H's channel B from the machine** (section 1): SCK,
   MOSI, MISO, the flash chip select and `a21_set` (R1 onto MISO) through a
   bus switch or tri-state buffer enabled only in programming mode; PROG and
   MR on channel B pins with no serial-mode function (BCBUS5/6); PWRSAV#
   (BCBUS7) tied high. Keep the `a21_set` path itself: the NORs' unlock
   cycles need it (section 5). With item 8's decoder (no enable: its three
   chip-select outputs always drive) that is 7 lines: two 4-bit switches,
   made 2:1 multiplexers (SN74CB3Q3257) so they also carry the buddy
   header (item 16, section 9).
2. **Regenerate the placement file (CPL)** with U3, U4, U11, U19 and U20 at
   the layout's rotation (section 2).
3. **Put the checked replacement parts in the design** (section 3), or source
   the originals.

Decided (remo, 2026-12-14; details in section 8):

4. **A USB keyboard and mouse instead of PS/2.** Add a CH9350L (USB
   keyboard and mouse to serial, lower-machine mode, state 2, 38400 baud,
   RXD grounded) with a USB-A socket for the keyboard (a wireless
   keyboard-and-mouse receiver also works there). The second port's socket
   and ESD chip are laid out but not placed (DNP), for a wired mouse later:
   the CH9350L takes no external hub. Its TXD into a UART channel of
   its own (item 16: the MAX14830's channel 1). Remove the PS/2 jack (CN1,
   whose footprint was also wrong) and its pull-ups.
5. ~~One host link, chosen by a slide switch.~~ Superseded by item 16
   (2026-12-15): with four UART channels, USB and the DE-9 each have their
   own, both live at once; no switch.
6. **Remove the fast-clock switch:** SW1 and R24. Feed the divider's
   output straight to the register clock. **U2 stays** (changed
   2026-12-15, item 19): rewired to feed only SCK (through U8), choosing
   1× or 2× (14.318 MHz) for the cycle stealer's pixels; the stealer
   drives its select. A '157 in stock replaces the original.
7. ~~Read the NORs back with 74HC299s.~~ Dropped (remo, 2026-12-15): the
   readback chain finds hardware faults at bring-up and little else (wee2sim
   is cycle-exact, so ROM bugs show in simulation; programming waits the
   datasheet's times and needs no reads). The four 74HC595s stay, which also
   removes a sourcing risk (TI's '299 had 90 in stock, Nexperia's none).
   Lost with it: the board's whole 32-bit state each step, and save and
   restore of the state (live microcode update).
8. **A debugger through the FT2232H** (section 8): a CLK_EXT line into a
   glitch-free clock gate (a flip-flop on the oscillator's falling edge
   gating the machine's clock: stop between clocks, resume on one), the
   oscillator kept free-running for the UART's clock; PROG no longer stops
   the oscillator. The three SPI chip selects from two FT2232H pins through
   a 2-to-4 decoder (74LVC1G139). This gives a clean pause and resume,
   single-stepping with MISO read each step (against wee2sim), and bus
   takeover at safe points (all chip selects high) with access to the SRAM,
   flash and UART. No data-in mux (item 7 dropped). No debug header: the
   FT2232H is the logic analyser.
9. **The FT2232H as a video card's host, and live SRAM access** (section
   8): a "bus free" output from the ROM (the **interruptible** bit, item
   17) to an FT2232H input,
   and **sync swapped with `led[1]`** (U6.P2Q5 to U6.P1Q8). U6's second
   half (MOSI, the chip selects, sync) is disabled by `ctl_oe_n` in reset
   or programming; its first half (address bits, the LEDs) by `addr_oe_n`
   in reset only. With sync on the first half, the PC can take the SPI bus
   while the machine keeps clocking and the picture keeps its sync; that
   LED goes dark meanwhile. No chip. `romc.py` reads the bit assignment from
   the netlist, so the ROM tables follow; regenerate `docs/bit_map.md`.
   With item 19, sync comes from the stealer's counters instead, and the
   swap is moot.

Should:

10. **Decoupling:** two 100 nF capacitors beside U6, one at U5 pin 18 (section 4).
11. **Keep 555H and 2AAH common to both NORs** in any change to the address
   bus's permutation; `sim/prog/gen_prog_test.py` checks it (section 5).
12. **USB D+/D-:** confirm the routing of the USB pairs (the FT2232H's and
   the CH9350L's two) for about 90 Ω differential.
13. **Signal integrity** (section 4): when re-routing, keep inner 1 a solid
    ground plane under the top layer's clocks and buses; keep `reset_n` away
    from `clk_2x`. (`clk_fast_sel`, the weakest node, goes with item 6.)

Could:

14. **UART tCSS** (70 against 100 ns): for example, delay the UART's chip
    select by half a clock with a flip-flop (section 6). Gone with item 16:
    the MAX14830's tCSS is 0 ns.
15. **The AP2112K's heat** (+63 to +72 °C; the CH9350L and a keyboard add
    some): if the board will be closed in a case, a SOT-89 or SOT-223
    regulator, or copper under it.

Decided (remo, 2026-12-15; details in section 9):

16. **A quad UART and a buddy header.** A MAX14830 (atto's UART; LCSC
    C2653202, 1,554 in stock, about $13) replaces the SC16IS762 on the same
    chip select, clocked from the 14.318 MHz oscillator: channel 0 the DE-9,
    1 the keyboard (item 4), 2 the USB console (the FT2232H's channel A), 3
    a **buddy header** (2×12, crossover): UART with RTS/CTS, buddy present,
    and **SRAM taking**: a board halts its buddy at an interruptible moment
    and reads or writes the buddy's SRAM over SPI. Two boards pair on it;
    pairs chain over their DE-9s. No switch of its own: item 1's two
    switches, made 2:1 (FT2232H or buddy), carry its SCK, MOSI, MISO and
    SRAM CS. The halt gate shares a dual AND with item 8's clock gating; U7
    becomes a 3-input NAND; the switches' enable and select may need one
    more small gate (to settle in the source and simulation). Item 5's
    switch and item 14 go.
17. **The spare bits, the LEDs and H1** (section 9). The five LEDs (D1, D3,
    D5, D7, D9), their resistors (R36-R40) and the 1×4 header H1 go. The
    three spare register bits become **interruptible** (item 9's "bus free"
    too), **take** (halt my buddy) and **peer CS** (my buddy's SRAM).
    `led[0..1]` stay unconnected register bits. The MAX14830's 16 GPIOs:
    a **mode switch** (2-position DIP), **USB host present** (the
    FT2232H's PWREN#), **buddy present**, HALTED, a **bell** (a piezo on a
    timer output), one **status LED**, **VBLANK** (item 19), and **8 on a GPIO
    header** (2×6: 8 GPIOs, 3.3 V, 3 GND), each header pin through about
    100 Ω.
18. **A power switch** (remo, 2026-12-15): a slide switch between F1 (the
    USB polyfuse) and the 5 V rail, rated 1 A or more at 6 V or more (F1
    holds 0.5 A). It switches the whole board: the LDO, the CH9350L and the
    keyboard's 5 V, and the FT2232H, so the PC sees the board unplugged
    while it is off. It is also how a hung board is restarted without a
    PC (there is no buddy reset). A **power LED** on the 3.3 V rail (LED
    and resistor) shows the switch's state; the status LED on GPIO6 is the
    software's.

Decided in principle (remo, 2026-12-15; details in section 10; to model in
the source and simulate before the board):

19. **A cycle stealer: 80×24 video in hardware.** Counters make the video
    timing and sync; each visible line the stealer halts the machine at an
    interruptible moment (item 8's clock gate), reads that line's entry from
    a **line table** in main memory and relays it, as a whole READ command,
    into a **second 23LC1024 that holds the framebuffer**, then clocks 640
    pixels out at 14.318 MHz (U2, item 6) onto luma, and lets the machine
    go. A ROM ignores video: it writes the framebuffer and the line table,
    keeps each SPI transfer short, and may wait for VBLANK (GPIO7) for
    tear-free changes. The table gives smooth scrolling, split screens,
    page flipping and the VT100's double-height and double-width lines.
    About +10 to +12 chips.

Proposed (remo, 2026-12-15; section 11; to design and model):

20. **A parallel SRAM: wee2 as a small 8-bit CPU.** A 64K×8 async SRAM read
    and written in one step. The table's 21 state bits become a 4-bit
    opcode, an 8-bit accumulator, an 8-bit operand (where a read lands on
    the next clock) and a phase bit: one lookup sees all three, so ALU
    operations take one step, and fetch, read, execute and write-back about
    one step each. A PC counter, a data pointer, buffers and a decoder:
    about +8 to +12 chips, wee2 near atto's size. Option: a **byte
    engine** (SEND, RECEIVE: a 74HC299 shifting one SPI byte while the
    clock gate holds the machine), about +2 to +3 more, which frees the
    MOSI bit and turns the MISO address bit into a carry flag.

## 1. Blocking: the FT2232H's channel B pins are outputs by default

The design assumes that the FT2232H's channel B pins stay high-impedance until
the programmer uses them, and wires them straight onto the machine's signals.
FTDI's datasheet (FT2232H, FT_000061 v2.6) says otherwise:

- "If no EEPROM is connected (or the EEPROM is blank), the FT2232H will
  default to dual serial ports." (EEPROM interface section.) The board has no
  EEPROM (EECS, EECLK and EEDATA go nowhere).
- In that mode, Table 3.5 ("Channel A and Channel B RS232 Configured Pin
  Descriptions") makes TXD, RTS#, DTR#, TXDEN, RXLED# and TXLED# outputs.
  Only the pins marked ** in the pin table "default to tri-stated inputs with
  an internal 75KΩ (approx.) pull up resistor to VCCIO".

On this board:

| FT2232H pin | serial-mode function | net | effect while the machine runs |
|---|---|---|---|
| 38 BDBUS0 | TXD, output, idles high | `sck` | fights U8 (the SCK driver): SPI clock corrupted |
| 40 BDBUS2 | RTS#, output, high when idle | `miso` | holds MISO high against every SPI device; MISO is also luma: white picture, corrupt reads, spoiled sync |
| 43 BDBUS4 | DTR#, output | `prog_n` | high (run) when idle; any program opening channel B's port asserts DTR and stops the machine |
| 55 BCBUS4 | TXLED#, output | `mr_n` | pulses low when channel B transmits: resets the machine |
| 54 BCBUS3 | RXLED#, output | `nor_ry_by_n` | harmless (NOR pin 15 is NC on the SST39VF6401B) |
| 48 BCBUS0 | TXDEN, output, low | `nor_oe_n` | drives the run level; harmless |
| 59 BCBUS7 | PWRSAV#, input | unconnected | "PWRSAV# = 0: FT2232H forced into SUSPEND mode". The datasheet doesn't mark it ** (pulled up), so it floats: tie it high |
| 53 BCBUS2 | ** input, ~75 kΩ pull-up (40-190 kΩ) | `a21_set`, through R1 (1 kΩ) to **`miso`** | against MISO's 47 kΩ pull-down (R29), an undriven MISO sits at about **1.26 V**: neither 0 nor 1 for the register (LVC: ≤ 0.8 V, ≥ 2.0 V), and a raised black level and sync tip in the video |

Not confirmed: whether these outputs drive before USB configuration (FTDI's
AN_184 on pin states could not be downloaded). The board's only power is a
PC's USB port, so in practice the chip is configured and they drive.

The simulation missed this because its FT2232H model (`sim/verilog/parts/
FT2232HL_REEL.sv`) is a stub that drives nothing.

**Suggested fix** (atopile):

- Put channel B's SPI lines (SCK, MOSI, MISO, the chip selects) behind a bus
  switch or tri-state buffer (e.g. a 74CBTLV3257 or 74LVC125) that connects
  them only in programming mode.
- Move PROG and MR to channel B pins with no serial-mode function (the **
  pins, BCBUS5/6: inputs with pull-ups after reset), so a blank, idle or
  enumerated FT2232H leaves the machine running.
- Decide PWRSAV# (BCBUS7): tie high, or to VBUS as the datasheet suggests.
- Keep `a21_set` (BCBUS2, through R1) off MISO except in programming mode,
  for example behind the same switch, so the FT2232H's pull-up can't hold
  an undriven MISO between levels.
- Alternatively, add a 93LC56 EEPROM. It doesn't change the RS232 outputs by
  itself, though, so the isolation is still needed.

## 2. Placement rotations

In `default.cpl.csv`, 40 parts are at exactly 180° from the layout's own
pick-and-place rotation. 34 of them don't care (resistors, capacitors, a
ferrite, the header, SW1). Five polarised ICs do: **U3, U4 (the NORs), U11
(MAX3232), U19 (FT2232H) and U20 (AP2112K)**. JLC's preview showed the NORs
wrong.

Pin 1 from the copper pads (top view, Gerber coordinates, which match the CPL):

| part | pin 1 at | CPL vs layout |
|---|---|---|
| U3, U4 (TSOP-48) | bottom-right; pins 1-24 up the right edge | 180° off |
| U19 (LQFP-64) | top-right; pins 1-16 along the top, right to left | 180° off |
| U11 (SOIC-16) | top-left | 180° off |
| U20 (SOT-23-5) | top-left | 180° off |
| U5, U6 (TSSOP-48) | top-right | same |
| U1, U9, U10, U12, U13, U14-U17, U18, D11, OSC1 | bottom-left | same |
| U2, U7, U8 | bottom-right | same |

Regenerate the CPL, or correct these in JLC's placement preview, with "confirm
parts placement" on.

## 3. Out-of-stock parts and replacements

The JLC quote (2 and 5 boards assembled: $207.91 and $348.42) showed these
lines short. Everything else, including the NORs, FT2232H, SC16IS762, W25Q128
and 23LC1024, was in stock.

| line | part | short | replacement | checked |
|---|---|---|---|---|
| C53, C54 (FT2232H crystal load caps) | CL05C300JB5NNNC, 30 pF C0G 0402 50 V | no stock | **Yageo CC0402JRNPO9BN300**: 30 pF NP0 0402 50 V ±5% | exact equivalent (part number decoded) |
| 10 kΩ ×50 (pull-ups and pull-downs) | RT0402DRE0710KL, 0.5% thin film | 6 of 260 | **UNI-ROYAL 0402WGF1002TCE**, 0402 10 kΩ ±1% (believed C25744; check the listing) | same value and size; 0.5% was never needed |
| R58 (video luma, 240 Ω) | CR0402FF2400G | 3 of 20 | enough for 2 boards; else **0402WGF2400TCE** (240 Ω ±1%) | same value and tolerance |
| R59 (video sync, 560 Ω) | CR0402FF5600G | 5 of 20 | enough for 2 boards; else **0402WGF5600TCE** (560 Ω ±1%) | same value and tolerance |
| F1 (USB polyfuse) | JK-mSMD050-15, 1812, 0.5 A hold, 1 A trip, 15 V | no stock | source the exact part; or any 1812 PTC, 0.5 A hold, about 1 A trip, ≥ 6 V | spec only |
| U2 (clock mux) | 74LVC1G157GV,125 (SOT457) | no stock | **AiP74LVC1G157GB236.TR, C52120895** (SOT-23-6); also fits: SN74LVC1G157DB(LX), C22469914 | datasheet pinout 1 I1, 2 GND, 3 I0, 4 Y, 5 VCC, 6 S, Y = I0 when S low: matches the netlist exactly |
| OSC1 (14.31818 MHz master clock) | Abracon ASE-14.31818MHZ-LR-T | no stock | **YXC OT322514.31818MJBA4SL, C2831383** | YSO110TR datasheet: CMOS, 1.8-3.3 V, 3225, #1 tri-state (enabled high or floating, disabled low), #2 GND, #3 OUT, #4 VDD: matches |
| CN1 (PS/2 Mini-DIN-6) | CUI MD-60SM, C22359735 | no stock | **global-source the exact MD-60SM** so JLC fits it (no hand soldering) | footprint is mechanical: no substitute without checking its drawing |

Rejected: **TAITIEN XXHCCLNANF-14.31818MHZ** (C5382668), offered as a
14.31818 MHz 3225 part, is a passive crystal ("Crystal 14.31818MHz ±20ppm
20pF"), not an oscillator, so it would give no clock. Also rejected:
TP74LVC1G157S6 (listed as an analog switch; datasheet unreadable).

Superseded by the decisions in section 8: U2 and SW1 go (the fast-clock
switch is removed), and CN1 goes (USB keyboard instead of PS/2). The CN1 and
U2 lines above then don't matter. The CH9350L is a new part to check first:
LCSC shows 102 (C109472).

Optional for this revision as it stands: **SW1 do-not-place** (saves $11.88). It only selects the out-of-spec
14.318 MHz mode, and its pull-down (R24) keeps the machine at 7.16 MHz with it
absent.

At JLC, short parts are bought in Parts Manager → Order Parts (Global Sourcing
or pre-order) and used once they arrive. JLC's terms on mixing pre-ordered and
global-sourced parts in one order conflict; check before buying.

## 4. Pinout and power audit

Every IC's pad-to-pin mapping (from the netlist generated from the routed
layout) was compared with its maker's datasheet, and every net, passives
included, was rebuilt from the layout's own net table
(`layouts/default/default.pcb.hl/electrical.ato.json`). The simulation's
netlist leaves out passives, D11 and the supply pins' effect, so this is
the first check of those.

| part | datasheet | result |
|---|---|---|
| U3, U4 SST39VF6401B (TSOP-48) | Microchip, Figure 1 | all 48 pins match; pin 15 is NC (the RY/BY# pull-up there is harmless: the programmer must time out writes) |
| U5, U6 SN74LVC16374A (TSSOP-48) | TI, DGG pinout | all 48 match |
| U19 FT2232HL (LQFP-64) | FTDI FT_000061 v2.6 | pin numbering matches; VREGIN 3.3 V, VREGOUT and VCORE ×3 together with their capacitors, VCCIO ×4 3.3 V, VPHY and VPLL through ferrites L1/L2 with capacitors, TEST to GND, REF 12 kΩ, RESET# pulled up. Pin functions: section 1 |
| U13 SC16IS762 (TSSOP-28) | NXP, pin table | all 28 match; pin 9 low selects SPI ("SPI interface is selected if this pin is at logic LOW"); XTAL2 open, as required with an external clock |
| U11 MAX3232 (SOIC-16) | standard pinout | matches; charge-pump capacitors C20-C23 in place (datasheet not downloaded) |
| U12 23LC1024 (SOIC-8) | Microchip | matches; HOLD and SIO2 pulled up |
| U10 W25Q128JV (SOIC-8 208 mil) | Winbond, Figure 1a | matches; /WP and /HOLD pulled up |
| U14-U17 74HC595 (SO-16) | Nexperia | matches |
| U1 SN74LVC2G80 (DCT) | TI | matches |
| U7 SN74LVC1G00, U8 SN74LVC1G240 (DBV) | TI | match |
| U18 SN74LVC2G34 (DBV) | TI | matches |
| U9 APX811 (SOT143) | Diodes | matches (1 GND, 2 RESET, 3 MR, 4 VCC) |
| U20 AP2112K-3.3 (SOT25) | Diodes | matches (1 VIN, 2 GND, 3 EN, 4 NC, 5 VOUT); VIN and EN on the 5 V rail |
| D11 USBLC6-2SC6 (SOT-23-6) | ST | matches: D+ on I/O1 (1, 6), D- on I/O2 (3, 4), VBUS 5 on the 5 V rail, GND 2 |
| X1 12 MHz crystal (3225) | YXC YSX321SL | matches: crystal #1-#3, GND #2/#4; ESR ≤ 80 Ω at 12 MHz |
| U2, OSC1 replacements | (section 3) | match |

Supplies: every IC's ground pins are on `gnd` and every 3.3 V supply pin on
`vcc`. USB-C: D+ on A6/B6, D- on A7/B7, 5.1 kΩ on CC1 (A5) and CC2 (B5),
VBUS through F1 to the 5 V rail, which feeds the LDO, D11 and the PS/2 jack
(pin 4; pin 3 GND, 1 data, 5 clock).

### Connectors and LEDs (against their drawings)

| part | result |
|---|---|
| J1 DE-9 male (CONNFLY DS1037-09MNAKT74) | correct: it faces the top edge, the wide row (1-5) is the back row, pin 1 at the east end, top-left from the front (the male, DTE, view); RXD 2, TXD 3, GND 5, RTS 7, CTS 8 |
| AV1 RCA (AV-5) | correct: the drawing puts the outer conductor's tab at the front and the centre pin 3.9 mm behind; pad 1 (front) is GND, pad 2 is `video_out` |
| CN1 Mini-DIN-6 (CUI MD-60SM) | **footprint mixes two versions.** CUI changed the part in 2022 ("Date Codes prior to / after 03/03/2022"). The footprint's side and centre ground pads are the new slots (0.9 × 1.6 mm at 13.5 mm; 0.7 × 1.6 mm), but its four outer signal pins are at the old spacing, 6.50 mm, where the new part's are at **6.8 mm**: 0.15 mm off per side, in 0.914 mm holes. A pin around 0.4 mm thick may still enter, but only just. Fix the footprint to 6.8 mm |
| D1-D9 LEDs (Kingbright APT1608SURCK) | correct: the symbol puts the cathode (bar) at pin 1; pad 1 goes to GND, pad 2 through 1 kΩ to the register output |
| USBC1 (HRO TYPE-C-31-M-12) | pins by name: D+ A6/B6, D- A7/B7, CC 5.1 kΩ, VBUS, GND, as USB-C wants. The pad geometry against HRO's drawing was not checked (image-only datasheet) |

### Passives, decoupling and layers

Every passive was checked against the net it sits on. The values fit:

- **Pull-ups and pull-downs** set the run-mode levels: NOR OE# low, WE# high, PROG high, MR high, the clock switch off, the chip selects high.
- **AP2112K:** 10 + 4.7 µF in and out.
- **FT2232H:** VCORE, VPHY and VPLL with 4.7 µF + 100 nF each.
- **MAX3232:** 100 nF pumps (right for 3.3 V).
- **Crystal:** 30 pF loads.
- **REF:** 12 kΩ 1%.
- **USB-C CC:** 5.1 kΩ.
- **LEDs:** 1 kΩ (about 1.3 mA).
- **Video:** 240/560 Ω.
- **Channel A:** CTS# (pin 19) pulled down by R62, so the console's flow control is always granted.

31 100 nF capacitors serve about 31 supply pins; most within about 4 mm.
**U6 (the second '16374) has none near:** its supply pins are 12-18 mm
from the nearest capacitor (U5's pin 18, 12.9 mm). The inner layers are
GND and 3.3 V pours mixed with signal traces (83 and 170 filled regions),
not solid planes, so add two 100 nF capacitors beside U6 (and one at U5
pin 18).

### Timing (datasheet figures; 7.16 MHz, 139.7 ns a clock)

| path | needs | has | |
|---|---|---|---|
| register → NOR → register | 4.5 ns ('16374 CLK→Q, 3.3 V) + 70 ns (NOR tAA) + 1.9 ns (tsu) = 76 ns | 139.7 ns | ok (63 ns spare) |
| 23LC1024: tCSS / tCSH / tCSD / tHI, tLO / tSU | 25 / 50 / 25 / 25 / 10 ns | 70 / 70 / 140 / 70 / about 65 ns | ok |
| 23LC1024: tV (output valid after SCK low), then the register samples | 25 ns | about 110 ns left | ok |
| W25Q128JV: tSLCH / tCLQV / tSHSL (read, write) / fR (03h) | 3 / 6 / 10, 50 ns / 50 MHz | 70 / 140 / 140 ns / 7.16 MHz | ok |
| SC16IS762: tCSS | 100 ns | about 70 ns | **short** (section 6) |
| SC16IS762: tCSW (CS high) | 200 ns | 2 clocks if software keeps it | software |
| '16374 hold (1.9 ns) against the NOR's tOH (0 ns min) | | | formally unmet at the fastest corner; in practice the NOR's outputs don't move for many ns after an address change |

### Signal integrity (from the gerbers' tracks, by net)

All four layers carry signals: 3209 mm on top, 1425 mm on inner 1 (with
ground pours), 1158 mm on inner 2 (3.3 V pours), 2847 mm on bottom. In
JLC04161H-3313, top and inner 1 (and inner 2 and bottom) are 0.1 mm apart,
tightly coupled; the inner layers are 1.27 mm apart. Measured, for clock
and control nets: the length beside another net on the same layer (edge gap
≤ 0.25 mm), and directly over or under one on the tightly coupled layer
(≤ 0.25 mm), both parallel.

| net | length | beside | over/under | main neighbours |
|---|---|---|---|---|
| P2CLK (register clock) | 105 mm | 3.6 mm | 11.1 mm | data[12] 4.6, sync 2.7, data[31] 2.7 |
| clk_2x (14.318 MHz) | 123 mm | 32 mm | 12.7 mm | reset_n 18.5 beside; clk_fast_sel 10.2 over/under |
| SCK | 196 mm | 6.7 mm | 22.7 mm | MISO 7.4-7.9 over/under |
| STCP, the CS lines, PROG, MR, WE# | 46-129 mm | 0-19 mm | 1-16 mm | assorted |

With LVC edges of about 1 ns, crosstalk reaches its full value only over
about 75 mm of coupling; these stretches are 4-20 mm, so the estimates are
tens of mV against LVC noise margins of about 0.8 V. The data and address
buses matter least: they're sampled only at the register clock edge, about
63 ns after they settle.

The weak spots are high-impedance nets beside a busy one:

- **`clk_fast_sel`**, held only by 10 kΩ, runs 10 mm over/under `clk_2x`:
  about 0.5 pF against about 7 pF gives spikes of about 0.25 V at each
  oscillator edge, a third of the threshold. The closest margin found.
- **`reset_n`** beside `clk_2x` for 18.5 mm: driven hard by the APX811, so
  under 0.1 V.
- **MISO under SCK:** sampled as SCK falls; held only by 47 kΩ when no device
  drives it. About 0.05 V.

More likely than crosstalk: **ground bounce**. Signals on every layer
leave the returns partial pours, and each '16374 can switch 16 outputs at
once; U6 has no nearby decoupling.

### Video, power, mechanical

- **Video DAC** (240 Ω luma, 560 Ω sync, 75 Ω load): sync tip 0 V, black
  0.306 V (NTSC blanking 0.286 V), white 1.02 V. Correct.
- **3.3 V load**, from the datasheets:
  - FT2232H about 70 mA (core) + 30-60 mA (PHY),
  - the NORs up to 18 mA each (read, 5 MHz),
  - the rest about 35 mA.

  That's roughly **170-215 mA**. The AP2112K is rated 600 mA. Heat is the
  limit: (5.0-5.25 V - 3.3 V) × 0.2 A is 0.34-0.39 W, which at 184 °C/W
  (SOT25) is **+63 to +72 °C** above ambient. That's fine on a bench, warm in
  a closed case. A keyboard adds up to about 100 mA on 5 V; the USB total
  stays under the 0.5 A polyfuse.
- **Power-up** (ngspice, `sim/spice/startup.cir`: the agent's behavioural
  models of the AP2112K and APX811, USB 5 V ramping over 1 ms):

  | case | rail at the end | 98 % of 3.3 V | reset releases |
  |---|---|---|---|
  | 5.0 V, 150 mA | 3.300 V | 0.85 ms | 240.6 ms |
  | 5.0 V, 220 mA | 3.300 V | 0.85 ms | 240.6 ms |
  | 4.75 V through a 1 Ω polyfuse, 220 mA | 3.300 V | 0.87 ms | 240.7 ms |
  | the design's limits | 3.2-3.4 V | ≤ 3 ms | 200-300 ms |

  The rail is up within about 1 ms, and reset (the machine and the UART)
  holds about 240 ms longer. These are models, not vendor models: the real
  APX811's delay varies (its datasheet says "200ms" and "at least 240ms"),
  and nothing on wee2 depends on its exact length.
- **The design-rule "body overhangs"** are the four connectors, matched by
  position: AV1 10.8 mm, J1 7.6 mm, CN1 1.5 mm, USBC1 1.3 mm. Intended.

## 5. The programming path, simulated

`sim/verilog/tb_prog.sv` (`make test`) drives the nets the FT2232H's channel
B will drive in programming mode, forced (the FT2232H model is a stub), and
writes both NORs through the real netlist:

- PROG low (oscillator off, control byte off);
- an address loaded through the state register (the '595s put it on the
  data bus, a register clock step latches it, bus line 16 comes from MISO,
  standing in for R1);
- the word put on the data bus by the '595s, then WE# pulsed;
- Microchip's Word-Program sequence, for 8 words at bus addresses including
  000000, 3FFFFF, 155555 and 2AAAAA.

**PASS:** both NORs hold every word. Broken on purpose (wrong unlock data;
the '595 shift order reversed) it fails all 16 checks.

Found on the way:

- **The NOR model was wrong:** it unlocked at 5555H/2AAAH on A15-A0 (the old
  SST convention). The SST39VF6401B uses **555H/2AAH on A10-A0** (Table 6:
  "Address format A10-A0 (Hex). Addresses A11-A21 can be VIL or VIH").
  Fixed in `sim/verilog/parts/SST39VF6401B_70_4I_EKE.sv`.
- **Both NORs share WE#, CE# (grounded) and every address line, each in its
  own order,** so every command cycle must give both chips the command
  address at once. It works for 555H and 2AAH: the six lines the chips'
  A10-A0 share happen to want the same values. It fails for other addresses
  (554H conflicts on bus line 16). Any change to the bus permutation must
  keep 555H and 2AAH common to both chips; `gen_prog_test.py` checks this.
  One of the shared lines (bus line 16) is the one loaded from MISO through
  R1, so the unlock depends on the `a21_set` path. Keep it, switched (section 1).

## 6. Other findings

- **SC16IS762 CS-to-SCLK setup (tCSS) is 100 ns minimum** (NXP Table 39);
  wee2 gives about 70 ns (CS changes with the register clock, and SCK rises
  half a 140 ns cycle later). It's in the hardware; it may work in practice.
  Also tCSW (CS high) is ≥ 200 ns: software must deselect the UART for 2
  clocks between transactions.
- **Luma is MISO, ungated:** any read during sync spoils the sync tip (about
  0.7 V through the DAC). The 08:32 VT program does this (1124 clocks while
  drawing 45 characters); wee2sim now counts it. Software, not hardware.
- **Fast clock mode** (SW1 on, 14.318 MHz): the NOR path is about 78 ns
  against a 69.8 ns cycle. Out of spec; unused.
- **Design-rule check:** "1 unresolved": the 4 body overhangs, all
  connectors and intended (section 4), and an IPC clearance note (no
  voltages are given between nets, so their spacing isn't checked). 120
  silkscreen flags, cosmetic: JLC clips silk off pads.
- **Outputs vs design:** the outputs are from 06:47; the 07:11 change adds
  only SPICE models and a power-up simulation. The outputs cite an atopile
  workspace commit (59ecdff) that isn't in this repository.
- **USB D+/D- impedance:** no target recorded (High Speed wants about 90 Ω
  differential).
- **No programming tool exists yet:** the boards arrive with blank NORs and a
  blank SPI flash. The NOR path it will drive is simulated (section 5); the
  tool itself is software to write, and depends on the section 1 fix.

## 7. JLCPCB order settings (as worked through)

- Base material FR-4, 4 layers, 68.4 × 67 mm, single board
- Thickness 1.6 mm; mask green; silkscreen white; FR-4 TG135
- Finish: OSP (if JLC assembles straight away) or ENIG; not HASL with lead (0.5 mm-pitch parts)
- Outer copper 1 oz, inner 0.5 oz
- Specify layer sequence: L1 front_conductor, L2 inner_1_conductor, L3 inner_2_conductor, L4 back_conductor
- Specify stackup: JLC04161H-3313; impedance control: no
- Vias plugged (JLC's free upgrade from tented); plating: horizontal electroless copper; min via 0.3 mm (smallest drill in the files: 0.300 mm)
- Outline tolerance ±0.2 mm; confirm production file: yes
- No gold fingers, castellations, press-fit, edge plating, blind slots, backdrill or humidity indicator
- PCB remark: the layer order and stackup above
- PCBA: Standard, top side, 2 boards, tooling holes by JLC, edge rails if asked, confirm placement: yes
- Solder paste: high temperature (SAC305); no baking, cleaning, coating, special stencil, flying probe, nitrogen or function test; depanel and remove rails
- Assembly remark: connectors overhang the edge on purpose; check pin 1 of U3/U4, U5/U6, U11, U19 and U20
- BOM: the replacements in section 3; CN1 global-sourced (no hand soldering); SW1 do-not-place if wanted

## 8. Proposals for the revision: keyboard, host link, clock

### A USB keyboard through a CH9350L

PS/2 on the UART's GPIO pins left the keyboard's bit timing to wee2's
software, and its jack (CN1) was both out of stock and on a wrong footprint.
WCH's **CH9350L** (LCSC C109472, LQFP-48) is a USB keyboard and mouse host
that sends what it receives over a serial line.

From its manual (Chinese, V2.3):

- **Standalone use is documented:** "used alone, to turn USB keyboards,
  mice, scanners into serial data… no need to handle the USB protocol;
  mostly lower-machine mode, state 0 or state 2".
- **Use state 2** (lower-machine mode is the default; S0, pin 4, low; S1,
  pin 5, high). It sends a frame on each change and needs no replies; state
  0 sends a status request every second that expects an answer.
- **One-way:** "lower machine in state 2/3/4, RXD pin grounded".
- **Keyboard frame**, 11 bytes: `57 AB 01` then the standard 8-byte USB boot
  report (modifiers, reserved, six key codes). The manual's example:
  `57 AB 01 00 00 2C 00 00 00 00 00` is the space bar pressed; all zeros is
  "released". A mouse on its second port sends `57 AB 02` and 4 bytes.
- **Supply and clock:** 3.3 V (VDD33 tied to VIN5), "built-in crystal
  oscillator and power-on reset". USB full and low speed; wireless receivers
  and keyboards with a built-in hub are supported.
- **Baud**, strapped by BAUD1/BAUD0: 115200 (default), 57600, 38400 or
  300000. From wee2's 14.318 MHz the UART makes 115200 and 57600 only 2.9 %
  slow, so use **38400** (BAUD1 high, BAUD0 low): divisor 23, 38,909 baud,
  +1.3 %. A frame is about 3 ms.

**A mouse (2026-12-15): laid out, not placed.** The keyboard is what wee2
needs. A second USB-A socket on the CH9350L's other port, its pair routed
like the first (item 12) and its 5 V protected like the first, is on the
board as DNP. A wired mouse needs it: the manual (V2.3) supports a hub only
inside a single keyboard or mouse, not an external hub with both behind it.
A wireless keyboard-and-mouse receiver is one device and works on the
keyboard's socket. Mouse frames are `57 AB 02` and 4 bytes (buttons, X, Y, wheel),
many more of them than a keyboard's. With item 16's MAX14830, whose
fractional divider makes 115,200 baud at +0.23 % from 14.318 MHz, the
CH9350L can keep its default 115,200 (BAUD1, BAUD0 open): a frame in about
1 ms instead of 3.

Software then does:

- find frames by their 57 AB header;
- translate key code plus modifiers to characters with a flash lookup;
- spot the newly pressed key (the boot report lists held keys, new ones
  appended);
- make auto-repeat itself (USB keyboards don't repeat; hosts do).

All of that is bytes from a FIFO, read in the vertical blanking. There's
no bit timing.

Stock is thin (LCSC 102; JLC lists the part): secure it first.

### One host link, chosen by a switch

*Superseded by item 16 (section 9): with four UART channels, USB and the
DE-9 each have their own. Kept for the reasoning.*

UART channel B becomes the keyboard's, so channel A serves the host: the PC
over USB (the FT2232H's channel A) or a machine on the DE-9. Only one is
used at a time.

A **DPDT slide switch** selects channel A's **RX** (the FT2232H's TXD, or the
MAX3232's R1OUT) and **CTS** (the DE-9's CTS, or tied asserted). TX drives
both outputs. CTS must switch with RX: from the DE-9 permanently, an
unplugged cable reads "not clear to send" and the UART's automatic flow
control would silence the USB console.

The switch's position goes to one of the UART GPIO pins freed from PS/2, so
software knows the link. It can pick the mode from it, for example DE-9 for
mode 1 (terminal) and USB for mode 3 (headless).

Rejected: merging the two RX lines with an AND gate. CTS would still need a
choice, and two talking hosts would garble each other.

### Remove the fast-clock switch

At 14.318 MHz (69.8 ns a clock):

- the NOR path needs about 76 ns worst case;
- the UART's tCSS (100 ns) gets about 35 ns.

The ROM can't read the switch, so the other position runs every line timing
wrong, and fast mode would need its own ROM image. Moving the switch while
running can give a runt clock. Its net, `clk_fast_sel`, is the board's
weakest for crosstalk. U2 was out of stock, and SW1 is the costliest small
part.

The speed it would buy is bounded by the read windows in the vertical
blanking anyway; real speed comes from the architecture (wee4).

Remove SW1, U2 and R24, and drive the register clock from the divider.

### A debugger through the FT2232H

The FT2232H already steps the clock for programming. Made into a debugger
it replaces a logic analyser (remo has none, so there is no debug header).

- **Pause and resume, cleanly.** Today PROG stops the clock by tri-stating
  the oscillator, which can leave a runt pulse. Instead, CLK_EXT drives a
  flip-flop clocked on the oscillator's falling edge, which gates the
  machine's clock, as atto does. The machine stops between clocks and
  resumes on one. Only the machine's clock is gated; the UART's XTAL1 stays
  on the free-running oscillator, so serial timing holds and incoming bytes
  (host, keyboard) wait in the FIFOs.
- **Single-step with MISO.** Step, read MISO each step on MPSSE data-in.
  SCK is the step itself. Rough rate (MPSSE batches; to be measured): about
  0.5-1 M steps/s. Replayed against wee2sim (the same ROM, cycle-exact), the
  first step where the board's MISO differs points at the fault.
  (Readback of the whole data bus each step, through a 74HC299 chain and a
  data-in mux, was dropped with item 7 on 2026-12-15: it mostly finds
  assembly faults at bring-up.)
- **Bus takeover at safe points.** Step until all three chip selects are
  high, then take the bus (PROG): read or write the SRAM (framebuffer,
  records), the SPI flash, the UART's status registers (reading RHR would
  pop the FIFO); hand the bus back and resume. A transaction open at the
  pause (the picture's READ) would be lost, so the ROM should offer an
  idle moment each frame.
- ~~Save and restore the state~~ (atto's "live microcode update": read the
  32-bit state, reprogram the NORs, drive the state back through the '299s)
  went with item 7.
- **Optional:** feed the step input from MPSSE's TCK (a 2:1 mux) to clock
  the machine continuously at 60 MHz divided by an even number (7.5, 6,
  5 MHz...) from the FT2232H.

Channel B's pins (16; BCBUS7 is PWRSAV#, tied high):

| function | pins |
|---|---|
| SCK, MOSI, data in (MPSSE) | 3 |
| device select, 2 bits into a 74LVC1G139 (none, flash, SRAM, UART) | 2 |
| PROG, CLK_EXT, clock step, MR, `a21_set` | 5 |
| NOR WE#, NOR OE# | 2 |
| "bus free" input (next section) | 1 |
| total | 13 of 15 |

Two pins spare (with the '299 chain gone).

### The FT2232H as a video card's host

With bus takeover, wee2 can show what a PC draws. The machine runs a ROM
that only scans out the framebuffer; in the non-picture time (about 102
lines, roughly 6.5 ms a frame) it stays off the bus and raises a "bus free"
output; the FT2232H writes the framebuffer over SPI meanwhile, the PC having
laid out each line (57-byte lines, blanking as zeros, the wrap marker).

At about 1.8 MB/s while the bus is free, that is about 12 KB a frame, more
than the 9 KB framebuffer: full-screen updates at 60 frames a second, as an
estimate.

Two hardware needs:

- **A "bus free" signal:** a spare output bit of the ROM to an FT2232H input,
  so neither side pauses or guesses.
- **Sync must survive the takeover:** today sync shares the control byte's
  output enable with the chip selects and MOSI, so handing over the bus would
  stop the sync pulses. Chosen (2026-12-15): swap sync with `led[1]`. U6's
  second half is disabled by `ctl_oe_n` = NAND(`prog_n`, `reset_n`), in
  reset or programming; its first half by `addr_oe_n` (U1, from `reset_n`),
  in reset only. On the first half, sync keeps running while the PC has the
  bus; `led[1]`, on the second half, goes dark meanwhile. No chip. (The
  alternative was a tri-state buffer for SCK, MOSI and the chip selects.)

The same takeover is a debugging tool: the PC can read or poke the SRAM
(the terminal's text, the framebuffer) while the machine runs and the
picture stays up.

Without these, the same is possible slowly through the machine: the PC sends
pixels down the USB console, and the ROM copies them from the UART to the
SRAM in the vertical blanking, about 10 KB/s (a second a screen).


### A serial video card over the DE-9 (software only)

No hardware change: the ROM relays UART bytes straight into the SRAM
framebuffer. In the blanking window it checks RXLVL, sends an SRAM WRITE for
the address the stream is at, burst-reads RHR and relays each byte (MISO →
machine → MOSI) into the SRAM, about 8 clocks a byte. Any machine with a
serial port (a PC, atto, wee8, wee32) can then draw on wee2's screen, with
an address-plus-data protocol.

The limit is the UART's 64-byte FIFO emptied once a frame: 64 × 60 = 3,840
B/s, exactly 38,400 baud. A full 9 KB screen takes about 2.4 s; sending only
changes feels live. A second read window in overscan-hidden bottom lines
would double it. Line limits: DE-9 at 38,400 to a PC, about 112 kbaud
between two wee2s (same crystal; MAX3232E allows about 224 kbaud); the USB
console reaches about 895 kbaud but hits the same FIFO. Headless (no video),
the machine absorbs about 900 KB/s, so the line is always the limit.

## 9. A quad UART and a buddy header (decided 2026-12-15)

wee2s should be able to talk to each other: pass messages and reach into
each other's SRAM. The simple way: every link gets a UART channel of
its own, and two boards pair on a small **buddy header**.

### Four channels, one chip

| MAX14830 channel | link |
|---|---|
| 0 | DE-9 (through the MAX3232) |
| 1 | keyboard and mouse (CH9350L, item 4) |
| 2 | USB console (the FT2232H's channel A) |
| 3 | buddy header |

USB and the DE-9 are both live at once, so item 5's slide switch goes:
software listens on both and answers whichever talks.

**Pairs and chains.** The buddy header joins two boards. Each board also has
its DE-9, so pairs chain: buddy, DE-9 null modem, buddy, DE-9, ... A message
for a board further along goes from UART to UART (store and forward, in
software). The DE-9 hops run at RS-232 speed (about 112 kbaud through the
MAX3232, about 224 with the MAX3232E), the buddy hops at up to 895 kbaud.

### The MAX14830

The MAX14830 replaces the SC16IS762 (U13) on the same chip select. From its
datasheet (micro-inputs/parts/ics/max14830.pdf):

- **Clock:** XIN takes an external clock of 0.5 to 35 MHz, so wee2's
  14.318 MHz oscillator drives it; no second crystal. Rates: 38,400 baud at
  -0.04 %, 115,200 to 460,800 at +0.23 %, at most 894,886 baud (16×
  sampling; 4× mode to 3.58 Mbaud). The CH9350L can keep its default
  115,200.
- **SPI:** mode 0, as the SC16IS762. tDO 20 ns, tCSS 0 ns (item 14 goes),
  tCSH 30 ns, SCLK to 26 MHz: within what wee2 gives today. To add to
  section 4's timing table.
- **FIFOs** of 128 words (the SC16IS762's are 64): the serial video card's
  limit (section 8) doubles to 7,680 B/s.
- **16 GPIOs** (20 mA): one reads HALTED, 15 go to the GPIO header (item 17).
- **Package:** TQFN-48 (7 mm, exposed pad): assembly at JLC; hard to rework
  by hand. Stock: the reel part MAX14830ETM+T (C2653202) 1,554, $13.19
  each ($10.63 at 100); the tube part (C1519122) none.
- **Software:** a different command byte ([W/R][U1 U0][A4..A0]) and register
  map, so the UART parts of the ROMs change (the VT program, the echo test,
  the terminal). atto's model (`rtl/spi_uart_max14830.sv`) is a start for
  wee2sim's.

### The buddy header: 2×12, outputs on odd pins

| pins | odd (out) | even (in) |
|---|---|---|
| 1, 2 | PRESENT (3.3 V, ~10 kΩ) | PRESENT (to GPIO3) |
| 3, 4 | TX | RX |
| 5, 6 | RTS | CTS |
| 7, 8 | GND | GND |
| 9, 10 | GND | GND |
| 11, 12 | HALT (my take bit) | HALT (halts me) |
| 13, 14 | HALTED (I am halted) | HALTED (to a MAX14830 GPIO) |
| 15, 16 | SCK (mine) | SCK (into my switch) |
| 17, 18 | MOSI (mine) | MOSI (into my switch) |
| 19, 20 | CS (my peer CS bit) | CS (into my switch, to my SRAM) |
| 21, 22 | MISO (my SRAM, through my switch) | MISO (onto my MISO) |
| 23, 24 | GND | GND |

The cable swaps the rows (pin 2k-1 to pin 2k): a 24-way ribbon with one IDC
connector crimped on the other face, so each output meets its partner's
input, as in a null modem cable. A straight cable would join outputs to
outputs: every output gets a series resistor (about 100 Ω, also for the
ribbon's edges). Label the crossover cables.

- **UART** (channel 3), with RTS/CTS flow control, at up to 895 kbaud.
- **No shared clock** (dropped 2026-12-15): running a pair in lockstep from
  one oscillator would take a clock-source mux and a clock-out buffer (two
  chips) for a curiosity; SRAM taking and the UART don't need it. Pins 7
  and 8 are a second ground pair instead.
- **No buddy reset** (dropped 2026-12-15). Wiring each board's `reset_n` to
  the other's MR would loop through the crossover: at power-up each holds
  the other in reset, and neither starts. A reset driven by a spare GPIO
  (open drain, released whenever its own board resets) would avoid that at
  no chip, but it only helps a pair running without a PC, and a hung board
  can be restarted over USB or by its power switch (item 18). Pins 9 and 10
  are a third ground pair.
- **Power** isn't carried: each board keeps its own USB supply (sharing 5 V
  would need a diode or jumper against two supplies feeding each other).

### Taking the buddy's SRAM

A board (A) reads and writes its buddy's (B's) SRAM directly, at SPI speed
(about 900 KB/s against the UART's 90), by halting B for the transfer:

1. A sets its **take** bit: HALT on the header.
2. B halts when HALT is in **and** its own **interruptible** bit is set: a
   2-input AND into item 8's clock-gate flip-flop, which stops B between
   clocks and holds it stopped until HALT drops (the interruptible bit sits
   on U6's second half and goes undriven once B's drivers let go, so the
   flip-flop, not the bit, holds the halt). The halt also releases B's SPI
   drivers (U7 becomes a 3-input NAND: `prog_n`, `reset_n`, not halted)
   and closes B's **bus switch** (SN74CB3Q3257, C397142, 1,253 in stock,
   about $1): the header's SCK, MOSI, CS and MISO onto B's SRAM.
3. B's HALTED goes out on the header to a GPIO of A's MAX14830; A polls it
   over SPI.
4. A transfers with its own SCK and MOSI and its **peer CS** bit; its own
   SRAM, on `cs_sram_n`, stays deselected, so only B's SRAM answers on
   MISO. A clears take; B resumes on the next clock.

A drives the header's SCK and MOSI all the time; they end at B's open
switch, so A needs no buffer. B's ROM sets interruptible only where a pause
costs nothing it can't stand: no SPI transaction open; for the terminal,
the blanking interval (B's sync stops while it is halted, so its picture
glitches for each transfer). A board that is taking keeps its own
interruptible clear, so two boards asking each other at once both wait;
the ROMs back off and retry. The same interruptible bit is item 9's "bus
free" for the FT2232H.

### The spare bits, the LEDs and a GPIO header (item 17)

The three spare register bits (U6's second half, on `ctl_oe_n` like the chip
selects) were LEDs and a 1×4 header; no ROM used them. Now:

| bit | use |
|---|---|
| `spare[0]` | **interruptible**: my bus may be taken now (buddy, FT2232H) |
| `spare[1]` | **take**: HALT to my buddy |
| `spare[2]` | **peer CS**: my buddy's SRAM |

Only interruptible must be a register bit: as a UART GPIO, clearing it would
need the bus, and a buddy could halt the board during that very write.

The five LEDs and H1 go. The MAX14830 has 16 GPIOs (on VEXT, here 3.3 V;
push-pull or open drain, 20 mA; not 5 V tolerant; a weak pull-down each),
four to each UART, the group a GPIO data register reads or writes at once:

| group | GPIO | use |
|---|---|---|
| UART0's (GPIO0-3) | 0, 1 | **mode switch**: a 2-position DIP switch to 3.3 V, read at boot (terminal, standalone Forth, headless, spare) |
| | 2 | **USB host present**: the FT2232H's PWREN#, low once a PC has configured it |
| | 3 | **buddy present**: the buddy's 3.3 V through a resistor, over the header; 1 only with a powered buddy plugged in |
| UART1's (GPIO4-7) | 4 | HALTED, from the buddy header |
| | 5 | **bell**: a piezo on UART1's timer output (the keyboard channel's 115,200-baud clock / 1024 / N: 900 Hz at N = 2, 600 Hz at N = 3); the ROM only turns it on and off |
| | 6 | **status LED** (with its resistor) |
| | 7 | **VBLANK** from the cycle stealer (item 19): a ROM that wants tear-free changes waits for it |
| UART2's and UART3's (GPIO8-15) | 8-15 | **GPIO header** (2×6: 8 GPIOs, 3.3 V, 3 GND), each pin through about 100 Ω; GPIO9 and GPIO13 can carry timer clocks |

The four status inputs share one group: one SPI read gets them all. The
inputs need no resistors (the internal pull-downs; the DIP switch closes to
3.3 V). Buddy present takes one pin pair of the buddy header, PRESENT out
(3.3 V through about 10 kΩ) and in, in place of a ground pair.

The header's pins go straight to the MAX14830, so each gets a series
resistor (about 100 Ω, 8 resistors or two 4-resistor arrays): it limits the
current when a wrong cable joins two outputs, or when one board is powered
and the other isn't, and damps a ribbon's edges.

### A third neighbour over the GPIO header (software only)

Two boards' GPIO headers, joined by a crossover cable, carry a slow message
link, so a board can have three neighbours (buddy header, DE-9, GPIO
header): a ring or a small grid. No hardware beyond the cable.

- **Pins:** UART2's group, GPIO8-11, as outputs (3 data bits and a strobe);
  UART3's group, GPIO12-15, as inputs (the neighbour's 3 data bits and its
  strobe, which is the acknowledge). The cable joins each board's 8-11 to
  the other's 12-15.
- **Protocol:** two-phase. Write 3 bits and flip the strobe (one SPI write
  of UART2's GPIO data register); read UART3's group until the neighbour's
  strobe matches (one or two reads); about 3 µs a transaction. Roughly
  100-150 kbit/s raw, 10-20 KB/s once the ROM's own work is counted: about a
  DE-9 hop's rate, below the buddy UART's 90 KB/s.
- **Not carried:** SRAM taking (it needs the buddy header's SPI and halt
  path), a hardware reset (a GPIO input can't pull MR; a board can
  only ask its neighbour to restart itself).
- **A convention, not hardware:** the pin pairing and handshake live in the
  ROMs, so they are written down once (here) for every board to speak.

### Cost

The MAX14830 in place of the SC16IS762 (about $11 more); no bus switch of
its own: item 1 needs two 4-bit switches anyway (SCK, MOSI, MISO,
`a21_set` and the decoder's three chip selects), and as 2:1 multiplexers
(SN74CB3Q3257) they connect the machine's bus to the FT2232H or to the buddy:

| channel | FT2232H side | buddy side |
|---|---|---|
| SCK | MPSSE SCK | buddy SCK |
| MOSI | MPSSE MOSI | buddy MOSI |
| MISO | MPSSE data in | buddy MISO |
| SRAM CS | decoder | buddy CS |
| flash CS, UART CS, `a21_set` | decoder, R1 | open (the bus's pull-ups hold the chip selects high) |
| eighth | spare | spare |

Enabled while the machine is halted for an outside master (from item 8's
clock-gate flip-flop, its inverted output); selecting the buddy while the
buddy's HALT is in. A 2-input AND (with item 8's clock gating, one dual
AND); U7 a 3-input NAND in place of the 2-input: **0 chips, or one small
gate** if the enable and select don't fit the gates already counted. A 2×12 buddy header and a 2×6 GPIO header; about 20 series
resistors. Gone: item
5's DPDT switch, five LEDs, five resistors and H1.

### Weighed and not chosen: lending without halting

Lending the SRAM while the lender keeps running (its video undisturbed)
needs more: the lender's SRAM switched between its own bus and the port, and
arbitration if two ports ask. Three designs were weighed (2026-12-15), with
their extra chips a board:

| version | extra ICs | note |
|---|---|---|
| one port (pairs), the lender pauses | about 2 | item 8's clock gate and bus release; a buffer on the requester's outputs; the lender's picture hiccups |
| two ports, the lender pauses | 4-5 | plus arbitration between two neighbours |
| two ports, the lender keeps running | about 9 | two bus switches (SN74CB3Q3257, C397142) lend only the SRAM; the three spare bits encoded as port, request and select |

Chosen instead: one port, the lender halts (above), at about two chips.
The others stay candidates for a later revision, or for wee4, whose core
differs.

## 10. The cycle stealer: 80×24 video in hardware (decided in principle 2026-12-15)

Today every wee2 ROM is a raster program: it counts every clock of every
line, makes sync, streams the pixels, and fits its real work into the 19
lines of vertical blanking. That is most of what makes the terminal hard to
write. A **cycle stealer** makes the picture in hardware, borrowing the bus
for a burst each line; the ROM only writes the framebuffer.

### Per visible line

1. **Request early.** About K clocks before the line's table read, the
   stealer asks for the bus.
2. **Halt at an interruptible moment.** Item 8's clock-gate flip-flop stops
   the machine at its next **interruptible** step (item 17's bit: no SPI
   transfer open), which also releases its SPI drivers (U7, a 3-input
   NAND). The stealer then waits, idle, for the exact start of the line's
   sequence, so the picture never jitters.
3. **Read the line table.** The stealer selects main memory (U12) and sends
   a READ whose command is wired on the board (a "mask ROM": the 0x03 and
   the table's base address tied high and low) and whose line-number bits
   come from the line counter, through one 74HC165.
4. **Relay the entry into the framebuffer SRAM.** It selects both SRAMs:
   main memory's MISO goes into the framebuffer SRAM's SI (through a
   74LVC1G157 on that SI, or a spare channel of item 1's bus switches), 32
   bits at 1× SCK (25 ns out, 10 ns setup, in 70 ns). The entry **is** a
   READ command for the framebuffer: 0x03 and the line's address.
5. **Paint.** Main memory deselected, U2 switches SCK to 14.318 MHz and the
   framebuffer SRAM streams 640 pixels (80 bytes) onto MISO, which is luma,
   in 44.7 µs of the line's 52.6 µs active time.
6. **Release.** The framebuffer SRAM deselected, SCK back to 1×, the clock
   gate lets the machine go on its next clock.

### What the board gets

- **80 × 24** text in an 8-pixel font (one byte per character per
  scanline): 640 × 240, NTSC's visible height. Framebuffer 80 bytes a line,
  19.2 KB a frame, in its own 128 KB SRAM: room for many pages.
- **A line table**, one 4-byte entry per displayed scanline (a complete
  READ command), in main memory:
  - **smooth scrolling:** a one-scanline scroll rewrites the table (240
    entries), not the framebuffer;
  - **hard scrolling and page flipping:** entries pointing at another
    region;
  - **split screens**, a fixed status line;
  - **double-height lines** (the VT100's DECDHL): two entries, one line;
  - **double-width lines** (DECDWL), as an option: the 23LC1024 ignores
    address bits A23-A17, so an entry can carry flags there; the stealer
    latches one as it relays (a flip-flop) and paints that line at 1× SCK,
    every pixel twice as wide.
- **128 KB more memory**: main memory keeps the ROM's data, text and table.
- **More machine time than today:** the pixels take 320 of 456 clocks a
  visible line, the table read, relay and margins about 60 more; the rest
  of each line and all of the vertical blanking (the stealer takes nothing
  there) are the machine's: about a quarter of all clocks, against about 7 %
  for today's raster ROMs.

### What a ROM must do

- **Reach an interruptible point at least every K clocks** (K about 64: a
  few bytes): long transfers are split. The stealer asks K clocks ahead.
- **Keep the line table and the framebuffer** where the board expects them
  (the table's base is wired into the stealer's command).
- **Optionally wait for VBLANK** (GPIO7, read over SPI from the MAX14830)
  before changing the table or animating, to avoid tearing; a terminal
  rarely needs to.

### Hardware

| part | chips | role |
|---|---|---|
| line and frame counters (0-455, 0-261) | 4-5 | the timing |
| decoding | 2-3 | sync, request, table read, relay, pixels, VBLANK |
| 74HC165 | 1 | the table read's address: the line counter's bits |
| 74LVC1G157 on the framebuffer's SI | 0-1 | MOSI, or main memory's MISO during the relay (or a spare switch channel) |
| sequencing flip-flops | 1 | request, halted, phase; sharing item 8's clock gate where it can |
| 23LC1024 | 1 | the framebuffer |
| U2 | (kept, item 6) | SCK at 1× or 2× |

About **+10 to +12 chips**: rev B about 39-41 in all. The stealer is a
third master on the SPI bus (with the FT2232H and the buddy): it drives SCK
(through U2), MOSI (the '165), main memory's and the framebuffer's chip
selects; how it shares item 1's switches, or has buffers of its own, is to
settle in the model. Sync comes from the counters (U18's sync input); item
9's swap is moot. Luma is still MISO: other reads show only outside the
pixels, and U18 as a 2G08 (luma AND pixels) blanks them if wanted.

### Caveats

- **Composite bandwidth:** 14.318 MHz pixels carry detail to 7.16 MHz; a
  TV's composite input passes about 4.2 MHz, so 80 columns are soft on a
  TV and sharp on a monochrome composite monitor. The video output network
  is to be checked at that rate.
- **U2's select** must change while both clocks are in the same state, or
  SCK gets a runt: to prove with the timing model.
- **Software:** the terminal is rewritten for 80 × 24 (no raster code;
  atto's Unscii-8 font fits); the VT program and the tests change with it.
- **Not one SRAM:** a single SRAM would need the stealer to compose each
  line's command (a 74HC299 and a MOSI mux): about the same chips, more
  logic, and no extra memory. A frame-long READ paused by HOLD would lock
  the ROM out of its own memory for the visible frame.

### Next

Model the stealer in `wee2_top.sv` with real 74-series parts, a test ROM
that only writes the framebuffer, and wee2sim; the chip count and the
timing come out of that before the board.

## 11. Proposal: a parallel SRAM, and wee2 as an 8-bit CPU (to design)

wee2 is bit-serial: every SPI bit is a table step, so a memory read is about
40 steps and the state has to count them, which is why a table CPU needs
many control phases (atto spends its 8-bit control code on them). With a
**parallel SRAM**, a read or write is one step, and a CPU needs only a few
phases: wee2's 64 Mbit table is then enough for one.

### The core

| field | state bits | holds |
|---|---|---|
| opcode | 4 | 16 instructions |
| accumulator | 8 | the working byte |
| operand | 8 | where a parallel read lands |
| phase | 1 | fetch / execute (more steps by looping) |

21 bits, plus MISO: the table's 22-bit address. A read strobe puts the
SRAM's byte on the operand field's register inputs (the NOR's outputs for
those bits switched off by a tri-state buffer), and the register loads it on
the next clock; the next lookup sees opcode, accumulator and operand at
once, so add, logic, compare and shift take one step. atto does the same
with its A and D, in a table 8 times larger (25 address bits) that also
keeps 256 control phases for its bit-serial SPI.

### Addressing

- **PC:** a 16-bit counter (2-4 chips); a fetch reads at PC and increments
  it, one step.
- **Data pointer**, two ways to weigh:
  - (a) a second 16-bit counter or latch, loaded a byte at a time from the
    accumulator: more chips, the accumulator stays free;
  - (b) the accumulator and operand together as the address (atto's A:D),
    muxed onto the SRAM's address bus against the PC (4 × '157): fewer
    chips, but the write data then needs a source of its own.
- **Memory operations,** encoded: with item 19 sync comes from the stealer,
  so `sync`, `led[0]` and `led[1]` are three free register bits; through a
  '138, eight operations: none, fetch (read at PC, increment), read at the
  pointer, write at the pointer, load PC high, load PC low, load pointer
  high, load pointer low.
- **Buffers:** the NOR to the operand's register inputs (off during a
  read), the register's outputs to the SRAM's data pins (for writes).

### Cost

| part | chips |
|---|---|
| 64K×8 async SRAM | 1 |
| PC counter | 2-4 |
| data pointer (a) or address mux (b) | 2-4 |
| buffers | 2 |
| operation decoder ('138) | 1 |
| write-pulse gating | 0-1 |

About **+8 to +12**: with items 1-19, wee2 near 50 chips, atto's size, and a
different machine: a minimal 8-bit CPU on a 64 Mbit table, with hardware
video and the peripherals, where today it is a state machine with
peripherals.

### To settle

- Pointer (a) or (b).
- **U12 stays** as video-side memory: the stealer's line table relays from
  it into the framebuffer SRAM (item 19); the parallel SRAM is the CPU's.
- **The instruction set** (16 opcodes): load, store, add, subtract, and,
  or, xor, shift, jump, jump if zero, call and return through the pointer,
  SPI in and out (the UART, flash and keyboard stay bit-serial: short
  software loops of shift steps).
- **Speed** against atto (about 44K Forth instructions a second): from a
  test program on the model.
- **Software:** an assembler and the terminal, weeforth and the tests for
  the new instruction set; the raster state tables go (with item 19 they
  would anyway).

### Option: a byte engine (SEND and RECEIVE)

Without it, the SPI devices (UART, flash, U12, keyboard) are reached by
software shift loops, a table step or more a bit. SPI moves bytes, so two
engine operations cover it, the chip selects staying the ROM's register
bits as now:

- **SEND:** the accumulator is loaded into a shift register, which clocks
  its 8 bits out on MOSI.
- **RECEIVE:** 8 bits are clocked in from MISO, and the byte lands in the
  operand field on the next clock, as a parallel SRAM read does.

**Hardware, about +2 to +3 chips:**

| part | chips | role |
|---|---|---|
| 74HC299 | 1 | the shift register; its three-state parallel I/O on the internal data bus with the SRAM: loaded from the accumulator (SEND), driving the operand's register inputs (RECEIVE); its serial output is MOSI |
| 3-bit counter | 1 | the 8 clocks |
| gating | 0-1 | item 8's clock gate holds the machine for the 8 clocks (4 at U2's 2× clock), as the stealer does |

No transfer counter, device latch or pointer involvement: a bulk transfer is
a short loop (receive, store at the pointer, repeat), about 12 clocks a
byte.

**Two state bits come free:**

1. **MOSI** always comes from the '299, so its register bit is free: a
   fourth operation-select bit, 16 memory and engine operations through two
   decoders (SEND and RECEIVE beside the eight of item 20).
2. **The MISO address bit becomes the carry.** Register bit 21 latches MISO
   and feeds it back as the table's 22nd address bit, so every step today
   branches on the last SPI bit. With every read through the engine, that
   bit can latch a NOR output instead: a 22nd state bit, the **carry**,
   which item 20's split (4 + 8 + 8 + 1, no room) lacks. The core becomes a
   4-bit opcode, carry, an 8-bit accumulator, an 8-bit operand and a phase
   bit: 22 bits, the whole 64 Mbit table.

Lost: branching on single MISO bits mid-byte; a byte-wide CPU doesn't need
it.

**Against atto's design A:** design A's engine does counted transfers
between devices and a small register-file RAM, with a 10-bit transfer
counter, a 3-bit device latch and decoder, a pointer, muxes into A and D and
decoded block lengths (about 15-18 chips; about even with what it
replaces). This one moves one byte per operation and leaves the rest to the
CPU, which can afford it because its memory is a one-step parallel SRAM:
2-3 chips. The same idea may suit wee4.

With item 20 and the byte engine, wee2 is about 52-53 chips: a byte-wide
CPU with one-step memory, byte-wide SPI and a carry flag, on a 64 Mbit
table.
