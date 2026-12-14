# wee2 hardware review before ordering (2026-12-14)

The board as generated on the atopile-board branch (manufacturing outputs of
12-14 06:47, `manufacturing/default/default.jlcpcb/`) was taken through a
JLCPCB quote, and its parts were checked against their datasheets.

**Verdict: do not order this revision.** The FT2232H's default pin states
fight the machine's own signals (section 1). The rest is fixable at order
time, but section 1 needs a layout change.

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
| 59 BCBUS7 | PWRSAV#, input | `n_59` (unconnected) | check: the datasheet doesn't mark this pin ** (pulled up); if it floats low the chip is held in suspend |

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

Optional: **SW1 do-not-place** (saves $11.88). It only selects the out-of-spec
14.318 MHz mode, and its pull-down (R24) keeps the machine at 7.16 MHz with it
absent.

At JLC, short parts are bought in Parts Manager → Order Parts (Global Sourcing
or pre-order) and used once they arrive. JLC's terms on mixing pre-ordered and
global-sourced parts in one order conflict; check before buying.

## 4. Pinout audit so far

| part | result |
|---|---|
| U3, U4 SST39VF6401B (TSOP-48) | all 48 pins match Microchip's Figure 1 |
| U5, U6 SN74LVC16374A (TSSOP-48) | all 48 pins match TI's DGG pinout |
| U19 FT2232HL (LQFP-64) | pin names and power match FT_000061: VREGIN 3.3 V, VREGOUT to VCORE ×3, VCCIO 3.3 V, TEST to GND, REF 12 kΩ. VPHY and VPLL go to their own nets (ferrites L1/L2, assumed), not checked: passives aren't in the netlist. The pin functions are the problem in section 1 |
| U2 replacement, OSC1 replacement | checked (section 3) |
| U13 SC16IS762, U11 MAX3232, U12 23LC1024, U10 W25Q128, U14-17 74HC595, U1, U7, U8, U18, U9, U20, D11, X1 | **not yet audited** |

## 5. Other findings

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
- **Design-rule check:** 1 unresolved (4 body overhangs of 1.3-10.8 mm,
  presumably the connectors; one IPC clearance note); 120 silkscreen flags.
- **Outputs vs design:** the outputs are from 06:47; the 07:11 change adds
  only SPICE models and a power-up simulation. The outputs cite an atopile
  workspace commit (59ecdff) that isn't in this repository.
- **USB D+/D- impedance:** no target recorded (High Speed wants about 90 Ω
  differential).
- **No programming tool exists yet:** the boards arrive with blank NORs and a
  blank SPI flash.

## 6. JLCPCB order settings (as worked through)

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
- Assembly remark: connectors overhang the edge on purpose; check pin 1 of U3/U4, U5/U6 and U19
