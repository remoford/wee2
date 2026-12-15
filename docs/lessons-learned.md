# Lessons learned: wee2's first board

wee2's board went from an English description of the machine to a routed,
four-layer, 155-part board with JLCPCB outputs in about a day. It was done by
atopile's agent, at a cost of $100 in atopile credits. It passed every check
it was given: atopile's design rules, the CAM sign-off (no shorts or opens),
JLC's process rules, and a Verilog model generated from the routed layout
that ran real programs.

The review before ordering (`hardware-review-2026-12-14.md`) found that it
would not have worked. The FT2232H drives the machine's SPI clock and MISO
from power-up. The review also found five ICs rotated 180° in the placement
file, a connector footprint that mixes two revisions of the part, eight
out-of-stock lines, missing decoupling at one register, and a simulation
model with the wrong flash commands.

These are the lessons, for wee2's next revision and for the boards of wee4,
wee8, wee16 and wee32.

## 1. A passing check proves only what it checks

Every check was true, and each covered a narrow slice. None of them compared:

- pinouts with datasheets;
- footprints with the part's current revision;
- the placement file with the layout;
- the BOM with stock;
- supply pins with anything.

A fast design still needs a full review. Here the review took about as long
as the design. `make review` (`tools/review`) now automates the parts that
can be automated, and lists the rest.

## 2. Every simulation stub is an unstated assumption

The Verilog model was good inside the board and blind at its edges, and the
fatal bug sat at an edge. The FT2232H model drives nothing, so the model
could not see that the real chip, with no EEPROM, starts as two serial ports
whose TXD and RTS# outputs land on SCK and MISO.

Two part models were written "from memory". The NOR's unlock addresses were
wrong: 5555H/2AAAH where the datasheet gives 555H/2AAH on A10-A0.

For every part at the board's edge, model what it does **before software
touches it** (power-up, reset, unconfigured, suspended), from its datasheet.
Keep a list of the stubs and what each one assumes.

## 3. Make a drive table for every shared net

For each net, in each mode (running, programming, in reset, with USB
connected but idle, with a part unpowered), write down who drives it and how
hard, internal pull-ups included.

That table catches contention the simulation can't. The simulation's
netlist has no resistors, and DC levels aren't logic. It would have flagged
the FT2232H's TXD against the SCK buffer at once. It would also have
flagged MISO resting at 1.26 V, where the FT2232H's internal 75 kΩ pull-up
meets the board's 47 kΩ pull-down through R1. `make review` lists the power-up
drivers it knows about (`tools/review/config.py`); the modes still need a
person.

## 4. Decide what each layer is for before routing

A four-layer board with signals on all four layers is electrically a
two-layer board with more room. The value of JLC04161H-3313's 0.1 mm prepreg
comes from a solid ground plane right under the top layer; with signals there
instead, the thin dielectric couples them.

wee2's crosstalk turned out small at its edge rates: coupled runs of 4-20 mm
against about 75 mm for a 1 ns edge. Its real exposure is ground bounce, from
broken return paths and 16-bit registers switching together, with one of them
far from any capacitor.

## 5. Tell the router which nets matter

The autorouter isn't the mistake; routing without priorities is. Classify the
nets first:

- clocks;
- resets;
- write strobes and latch strobes;
- chip selects;
- high-impedance nodes held only by a pull resistor.

Constrain or hand-route those first, then let the router finish.

On wee2 the register clock came out clean. But `clk_fast_sel`, held only by
10 kΩ, runs 10 mm over the 14.318 MHz oscillator line (spikes of about
0.25 V, a third of its threshold). And `reset_n` runs 18.5 mm beside it.
The router had no way to know.

## 6. Saving a chip moves the cost into software

wee2's luma is MISO itself, ungated: one chip saved. The cost is that every
read, anywhere outside the picture, must avoid the sync pulses and the
visible border lines. That leaves the software about 8,000 usable clocks a
frame where it would otherwise have about 46,000, and it is the main limit on
the terminal's speed. For a minimal demonstrator it's a fair trade, but it
should be made knowingly, with the software's cost written next to the
chip's.

## 7. A routing trick constrains every other mode

Permuting the address bus separately for each NOR made routing easy. It also
made programming depend on luck. Both NORs share WE#, a grounded CE# and
every address line, so each command cycle must give both chips the command
address at once. That happens to be possible for 555H and 2AAH, and isn't
for 554H.

When a bus is permuted, list every mode in which its lines mean something (a
flash's command addresses, a boot ROM's reset vector) and check each.
`sim/prog/gen_prog_test.py` does this for the NORs now.

## 8. Choose parts against stock and the current datasheet, while designing

Eight lines were short at order time, and swapping parts at the quote form
meant an evening of datasheet checks. The CUI MD-60SM changed its footprint
in 2022; the board's footprint mixes the two versions.

Pick from parts the fab stocks (JLC basic parts where possible), and record
each part's datasheet revision with its footprint.

## 9. Read the outputs the fab will actually use

The layout's own pick-and-place record and the CPL file sent to JLC disagree
by 180° on 40 parts, five of them polarised ICs. JLC's preview showed it. Its
"confirm placement" and "confirm production file" options are cheap
insurance.

`make review` now compares the CPL with the layout and says which corner pin
1 should be at.

## 11. The errors were in the ordinary parts

wee2 is unusual almost everywhere:

- a lookup table for a CPU;
- one SPI bit a clock, the SPI clock being the inverted system clock;
- MISO as a table address bit;
- reset by pull-downs on the address bus;
- luma taken straight from MISO;
- addresses for programming loaded through the machine's own state register;
- two NORs programmed in parallel through differently permuted buses;
- a PS/2 keyboard polled through a UART's GPIO pins.

Every one of those held up under review: timing with 63 ns to spare,
programs running on a model generated from the copper, the programming
path simulated.

The errors were in the conventional parts:

- an off-the-shelf USB chip's default pin states;
- a library footprint mixing two revisions of the part;
- the placement file's rotations;
- out-of-stock parts;
- decoupling.

The unusual parts got careful thought because they were unusual. The
familiar ones were assumed to just work.

Give the "boring" chips at a board's edges (USB bridges, regulators,
connectors, level shifters) the same scrutiny as the clever core: their
datasheets' power-up states, their footprints' revisions, their
availability. A standard part used in a non-standard way is where the
assumptions hide. Here, a USB serial chip's pins were wired as a programmer
directly onto the machine's buses.

## 12. The review is reusable

The checks written for this review became `tools/review`, a `make review`
target that writes its reports to `build/review/`:

- `nets.txt`, `pins.txt`: the full netlist with passives, rebuilt from the layout;
- `passives.txt`: every passive with its value and both nets;
- `rotations.txt`: the CPL against the layout, and where pin 1 is;
- `decoupling.txt`: each supply pin's nearest capacitor;
- `drives.txt`: what interface chips drive at power-up, and what else is on those nets;
- `coupling.txt`: how much each sensitive net runs beside or over others, from the gerbers;
- `unconnected.txt`: pins left open;
- `review.txt`: the items needing attention, and what the script cannot check.

Alongside it in `make test`:

- `tb_prog`: the programming path, simulated through the real netlist;
- the NOR unlock-address feasibility check.

What remains manual:

- datasheet pinouts;
- footprint revisions;
- stock;
- timing margins;
- modes beyond power-up in the drive table.

For each new board in the family, copy `tools/review`, fill in its
`config.py`, and run it before spending money.
