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
   cycles need it (section 5).
2. **Regenerate the placement file (CPL)** with U3, U4, U11, U19 and U20 at
   the layout's rotation (section 2).
3. **Put the checked replacement parts in the design** (section 3), or source
   the originals.

Decided (remo, 2026-12-14; details in section 8):

4. **A USB keyboard instead of PS/2.** Add a CH9350L (USB keyboard to
   serial, lower-machine mode, state 2, 38400 baud, RXD grounded) with a
   USB-A socket, its TXD into UART channel B. Remove the PS/2 jack (CN1,
   whose footprint was also wrong) and its pull-ups. This needs item 5.
5. **One host link, chosen by a slide switch.** A DPDT switch picks USB (the
   FT2232H's channel A) or the DE-9 (the MAX3232) for UART channel A's RX
   and CTS. TX drives both. The switch's position goes to a UART GPIO pin
   (freed from PS/2), so software can tell which link is selected.
6. **Remove the fast-clock switch:** SW1, U2 (the '157 mux) and R24. Feed
   the divider's output straight to the register clock.
7. **Read the NORs back:** replace the four 74HC595s with four 74HC299
   universal shift registers (TI CD74HC299M96, LCSC C2649412, 90 in stock;
   Nexperia's 74HC299D shows 0). One chain then writes the data bus and
   captures it, shifted out to the FT2232H's MPSSE data-in through the
   channel-B switch (item 1), which chooses between the chain and the SPI
   flash's output. This allows verifying the programming, reading the NORs'
   IDs (00BFh, 236Dh) at bring-up, and single-step tracing (after each clock
   step the data bus holds the next state). Fallback if the '299 goes out of
   stock: add four 74HC165s beside the '595s.
8. **A debugger through the FT2232H** (section 8): a CLK_EXT line into a
   glitch-free clock gate (a flip-flop on the oscillator's falling edge
   gating the machine's clock: stop between clocks, resume on one), the
   oscillator kept free-running for the UART's XTAL1; the '299 chain on the
   FT2232H's side of the channel-B switch; a 2:1 mux on MPSSE data-in (MISO
   or the chain); the three SPI chip selects from two FT2232H pins through
   a 2-to-4 decoder (74LVC1G139). This gives a clean pause and resume,
   lockstep stepping with full readback, bus takeover at safe points (all
   chip selects high) with access to the SRAM, flash and UART, and save and
   restore of the machine's 32-bit state (so even the NORs can be patched
   and the machine resumed). No debug header: the FT2232H is the logic
   analyser.
9. **The FT2232H as a video card's host** (section 8): a "bus free" output
   from the ROM (a spare bit) to an FT2232H input, and the SPI drivers
   (SCK, MOSI, chip selects) on an output enable separate from sync's, so
   the FT2232H can write the framebuffer while the machine keeps clocking
   and the picture keeps its sync.

Should:

10. **Decoupling:** two 100 nF capacitors beside U6, one at U5 pin 18 (section 4).
11. **Keep 555H and 2AAH common to both NORs** in any change to the address
   bus's permutation; `sim/prog/gen_prog_test.py` checks it (section 5).
12. **USB D+/D-:** confirm the routing of both USB pairs (the FT2232H's and
   the CH9350L's) for about 90 Ω differential.
13. **Signal integrity** (section 4): when re-routing, keep inner 1 a solid
    ground plane under the top layer's clocks and buses; keep `reset_n` away
    from `clk_2x`. (`clk_fast_sel`, the weakest node, goes with item 6.)

Could:

14. **UART tCSS** (70 against 100 ns): for example, delay the UART's chip
    select by half a clock with a flip-flop (section 6). Gone if item 16
    replaces the SC16IS762 (the MAX14830's tCSS is 0 ns).
15. **The AP2112K's heat** (+63 to +72 °C; the CH9350L and a keyboard add
    some): if the board will be closed in a case, a SOT-89 or SOT-223
    regulator, or copper under it.

To decide:

16. **Peer ports: wee2s wired to each other** (section 9). Two identical
    2×12 headers, "left" and "right", so boards chain or ring by ribbon
    cable: each can borrow a neighbour's SRAM (the neighbour keeps running),
    talk to it over a UART of its own, and share its clock (lockstep) and
    reset. Needs a quad UART, a MAX14830 (LCSC C2653202, 1,554 in stock,
    about $13), in place of the SC16IS762: host, keyboard, left, right. Uses
    all three spare register bits.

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
- **Lockstep with readback.** Step, capture the data bus (the NORs' output:
  the next state and every output bit, including MOSI and the chip selects)
  into the '299s, shift it out. Read MISO each step through the data-in mux.
  SCK is the step itself. Rough rates (MPSSE batches; to be measured): full
  readback about 50-300 k steps/s, a video frame in 0.5-2 s; MISO only about
  0.5-1 M steps/s. Replayed against wee2sim (the same ROM, cycle-exact), the
  first cycle where board and simulation differ points at the fault.
- **Bus takeover at safe points.** Step until all three chip selects are
  high, then take the bus (PROG): read or write the SRAM (framebuffer,
  records), the SPI flash, the UART's status registers (reading RHR would
  pop the FIFO); hand the bus back and resume. A transaction open at the
  pause (the picture's READ) would be lost, so the ROM should offer an
  idle moment each frame.
- **Save and restore the state.** Read the 32-bit state, program the NORs
  (which loads addresses through the state register), then put the state
  back: the '299s drive it on the bus, bit 21 through `a21_set`, and one
  clock step latches it. The machine resumes with its new table: atto's
  "live microcode update".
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
| '299 S0, S1, OE | 3 |
| total | 15 of 15 |

The "bus free" input of the next section needs one more: derive the '299's
OE from its mode pins (or from PROG), freeing one.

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
  stop the sync pulses. Move sync to a register half that stays enabled, or
  give SCK, MOSI and the chip selects their own tri-state buffer.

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

## 9. Proposal: peer ports (to decide)

Two wee2s side by side should be able to talk: share memory, pass messages,
run on one clock. Each board gets two identical **peer ports**, "left" and
"right" (2×12 shrouded headers), so boards chain or close into a ring with
ribbon cables. A board can reach only its two neighbours; a message for a
board further along goes through the mailboxes between (store and forward,
in software), as in a transputer array.

### What a port carries

| link | purpose |
|---|---|
| SRAM lending (REQ, CS, SCK, MOSI, MISO, GRANT) | A reads and writes B's SRAM while B runs |
| UART (TX, RX, RTS, CTS) | messages and doorbells, at up to 895 kbaud |
| clock (CLK) | one oscillator for a whole chain: lockstep |
| reset (RST) | start or restart the neighbour |

Every link has its own wire in each direction, so no two outputs ever share
a wire and the only switching is on the receiving side.

### Pinout: outputs on odd pins, their inputs beside them

| pins | odd (out) | even (in) |
|---|---|---|
| 1, 2 | GND | GND |
| 3, 4 | REQ | REQ |
| 5, 6 | CS (the neighbour's SRAM select) | CS |
| 7, 8 | SCK | SCK |
| 9, 10 | MOSI | MOSI |
| 11, 12 | MISO (my SRAM's data, while lent) | MISO |
| 13, 14 | GRANT (I am lending to you) | GRANT |
| 15, 16 | TX | RX |
| 17, 18 | RTS | CTS |
| 19, 20 | CLK | CLK |
| 21, 22 | RST | RST |
| 23, 24 | GND | GND |

The cable swaps the rows (pin 2k-1 to pin 2k): a 24-way ribbon with one IDC
connector crimped on the other face. Each output then meets its partner's
input, as in a null modem cable. A straight cable would join outputs to
outputs. The outputs that matter (SCK, MOSI, CS) are three-stated unless
the board is requesting through that port (one 74LVC125 a port), and all
outputs get series resistors (about 100 Ω, also for the ribbon's edges).
Label the crossover cables.

### SRAM lending

**The three spare register bits** (`spare[0..2]`, reg[1] P2Q6-Q8, on the
control byte's output enable like the chip selects) become P, REQ and CS:

| P | REQ | CS | meaning |
|---|---|---|---|
| 0 | 0 | x | idle, my SRAM busy |
| 1 | 0 | x | idle, **my SRAM is free**: a neighbour may borrow it (item 9's "bus free") |
| 0 | 1 | CS | requesting the left neighbour; CS is its SRAM select |
| 1 | 1 | CS | requesting the right neighbour |

A board uses one port at a time (it has one SPI bus), so three bits cover
both ports and the "SRAM free" signal.

**Only the SRAM is lent.** Two SN74CB3Q3257 bus switches (4-bit 2:1, LCSC
C397142, 1,253 in stock, about $1) connect the SRAM's CS, SCK, SI and SO to
the board's own bus, the left port or the right port. The lender keeps its
flash and UART and keeps running: its sync and video timing go on.

**Grant:** lend to a side when that side's REQ is in, my SRAM is free and I
am not requesting myself (so two boards asking each other at once both
wait, and back off by a rule such as "left yields"). If both sides ask,
left first. The grant latches until that side's REQ drops, so the lender
can't take the SRAM back in the middle of a transfer. GRANT goes out on the
port (to the requester's UART GPIO, so it sees the grant by reading a
GPIO) and to the lender's own GPIO (so its ROM checks before using its
SRAM again). About four small logic chips (single and dual gates, a dual
flip-flop): to design and simulate.

**Rate:** the terminal's ROM streams the picture from the SRAM for the whole
visible frame, so a board running video lends in its blanking: about 60
windows a second, each a burst. A headless board can lend almost always.

**Timing:** A's SCK reaches B's SRAM through a buffer, the ribbon and the
switch, and B's data comes back the same way: a few ns of buffer and switch
and 1-2 ns of cable each way, inside the 23LC1024's 110 ns margin (section
4's timing table). To check against the cable length once it's chosen.

### A quad UART: the MAX14830

| channel | link |
|---|---|
| 0 | host: USB or DE-9, by the slide switch (item 5) |
| 1 | keyboard (CH9350L, item 4) |
| 2 | left port |
| 3 | right port |

The MAX14830 (atto's UART) replaces the SC16IS762 (U13) on the same chip
select. From its datasheet (micro-inputs/parts/ics/max14830.pdf):

- **Clock:** XIN takes an external clock of 0.5 to 35 MHz, so wee2's
  14.318 MHz oscillator drives it; no second crystal. Rates: 38,400 baud at
  -0.04 %, 115,200 to 460,800 at +0.23 %, at most 894,886 baud (16×
  sampling; 4× mode to 3.58 Mbaud).
- **SPI:** mode 0, as the SC16IS762. tDO 20 ns, tCSS 0 ns (item 14 goes),
  tCSH 30 ns, SCLK to 26 MHz: within what wee2 gives today.
- **FIFOs** of 128 words (the SC16IS762's are 64): the serial video card's
  limit (section 8) doubles to 7,680 B/s.
- **16 GPIOs** (20 mA): the host-link switch's position, both GRANT inputs,
  the board's own lend status, and spares.
- **Package:** TQFN-48 (7 mm, exposed pad): assembly at JLC; hard to rework
  by hand. Stock: the reel part MAX14830ETM+T (C2653202) 1,554, $13.19
  each ($10.63 at 100); the tube part (C1519122) none.
- **Software:** a different command byte ([W/R][U1 U0][A4..A0]) and register
  map, so the UART parts of the ROMs change (the VT program, the echo test,
  the terminal). atto's model (`rtl/spi_uart_max14830.sv`) is a start for
  wee2sim's.

### Clock and reset

- **CLK out** is the board's oscillator, buffered. **CLK in** is a third
  input to the clock-source choice (item 8's optional mux: oscillator,
  FT2232H TCK, peer), by jumper. The MAX14830 stays on the board's own
  oscillator, so baud rates don't depend on the chain. Each hop adds a few
  ns of skew: harmless for SRAM lending (the requester's SCK clocks the
  lent SRAM directly) and for lockstep at 7.16 MHz over many boards.
- **RST out** is the board's `reset_n`; **RST in** pulls the APX811's MR
  through an open-drain buffer, so one board can restart its neighbour (to
  load it, or after a fault). A board starts a whole chain.

### Cost

Per board: the MAX14830 in place of the SC16IS762 (about $11 more), two
SN74CB3Q3257, two 74LVC125, about four small logic chips, two 2×12 shrouded
headers, about 22 resistors, a clock jumper. About fifteen parts more on a
68 × 67 mm board atopile's router already couldn't finish: the board may
grow (JLC's price is the same up to 100 × 100 mm).

### Not carried

- **Programming the neighbour's NORs:** that needs about 15 control lines
  (the FT2232H's channel B), and the machine has no bits to spare. The PC
  programs each board over USB; RST lets a neighbour restart one after.
- **Power:** each board keeps its own USB supply. Sharing 5 V would need a
  diode or jumper against two supplies feeding each other.
- **Face-to-face stacking:** a pair could stack, but the edge connectors
  (DE-9, RCA, USB-C) stand about 13 mm tall, and a chain can't stack face to
  face anyway. Ribbons suit a line or a ring.

### Before deciding

- Simulate two boards in wee2sim, wired port to port (two instances, the
  grant logic as Verilog), with a mailbox exchange running.
- Check the MAX14830 at JLC's assembly (an extended part, available).
- Check the ribbon's length against the SRAM timing, and the clock skew
  over the longest chain wanted.
