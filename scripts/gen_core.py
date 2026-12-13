"""Generate src/modules/core.ato (wiring is regular; keep it out of hand-typed text)."""
L = []
w = L.append

def reg_pin(bit, kind):
    """bit 0..31 -> (register index, pin name) for the two SN74LVC16374s."""
    r = bit // 16
    half = (bit % 16) // 8 + 1
    idx = bit % 8 + 1
    return r, f"P{half}{kind}{idx}"

w('''.ELEC: @STD::Import {
    .org     &= "atopile"
    .project &= "electronics"
}

.PARTS := .ELEC::PARTS

.NOR: @STD::Import {
    .org     &= "jlc"
    .project &= "C36836"
    .version &= "0.1.0"
}
.REG: @STD::Import {
    .org     &= "jlc"
    .project &= "C7665"
    .version &= "0.1.0"
}
.OSC: @STD::Import {
    .org     &= "jlc"
    .project &= "C1995362"
    .version &= "0.1.0"
}
.DFF: @STD::Import {
    .org     &= "jlc"
    .project &= "C2677743"
    .version &= "0.1.0"
}
.SUP: @STD::Import {
    .org     &= "jlc"
    .project &= "C110471"
    .version &= "0.1.0"
}
.NAND: @STD::Import {
    .org     &= "jlc"
    .project &= "C7826"
    .version &= "0.1.0"
}
.INV: @STD::Import {
    .org     &= "jlc"
    .project &= "C7837"
    .version &= "0.1.0"
}
.MUX: @STD::Import {
    .org     &= "jlc"
    .project &= "C503437"
    .version &= "0.1.0"
}
.SW: @STD::Import {
    .org     &= "jlc"
    .project &= "C221943"
    .version &= "0.1.0"
}
.HDR: @STD::Import {
    .org     &= "jlc"
    .project &= "C492403"
    .version &= "0.1.0"
}

# Core of the NOR state-machine computer.
#
# Two SST39VF6401B NOR flashes (4M x16, 70 ns) share a 22-bit address. The
# footprint also takes the MX29LV640E: SST NC pins 15 and 47 are wired to the
# MX RY/BY# net and BYTE# (high). Their 32 data outputs are clocked into two
# SN74LVC16374 registers on every rising edge of clk (14.31818 MHz oscillator
# halved by one flip-flop of a 74LVC2G80, or 14.31818 MHz direct via DIP
# switch clk_switch). Register bit map (bit = NOR data bit):
#   0..20  -> addr[0..20] (state)
#   21     -> addr[21]; its D input is miso, NOT data[21] (MISO sample bit)
#   22..23 -> led[0..1] (LED only)
#   24..28 -> mosi, cs_flash_n, cs_sram_n, cs_uart_n, sync
#   29..31 -> spare[0..2], to the 1x4 header, each also lights an LED
# LEDs are active high (bit = 1 lights it): output -> 1k -> red LED -> GND,
# about 1.3 mA. Bits 22..23 sit in an address byte, so they also flicker
# during PROG address loads; 29..31 are dark in PROG and reset.
# Output enables: bits 0..23 (address bytes) use addr_oe_n = NOT reset_n,
# synchronised to rising clk by the second 2G80 flip-flop, so a run starts a
# full clock period before the next edge. Bits 24..31 and the SCK driver use
# ctl_oe_n = NAND(prog_n, reset_n): off in reset and while programming.
# During reset the address pulls select address 0 and the register holds
# ROM[0]; ROM[0]'s control bits should be idle.
# SCK is the inverted clock: outputs change on rising clk (falling SCK) and
# miso is sampled one clock later (SPI mode 0).
#
# Programming (prog_n low): the oscillator stops (its tri-state pin is
# prog_n) and the FT2232H steps clk_2x through clk_step (1k). The address word
# is put on the data bus by the programmer's 595s with NOR OE# high, A21 is
# set on miso through a21_set (1k), and two clk_step rising edges latch it
# into the address bytes (one edge in fast mode; a repeat latch is harmless).
# Then the 595s present the data word and the FT2232H pulses nor_we_n.
.Core: @type {
    .power_3v3:   ELEC::V2::ElectricPowerInterface
    .addr:        [22]ELEC::Electrical
    .data:        [32]ELEC::Electrical
    .clk:         ELEC::Electrical
    .sck:         ELEC::Electrical
    .mosi:        ELEC::Electrical
    .miso:        ELEC::Electrical
    .cs_flash_n:  ELEC::Electrical
    .cs_sram_n:   ELEC::Electrical
    .cs_uart_n:   ELEC::Electrical
    .sync:        ELEC::Electrical
    .reset_n:     ELEC::Electrical
    .mr_n:        ELEC::Electrical
    .prog_n:      ELEC::Electrical
    .nor_oe_n:    ELEC::Electrical
    .nor_we_n:    ELEC::Electrical
    .nor_ry_by_n: ELEC::Electrical
    .clk_2x:      ELEC::Electrical
    .clk_step:    ELEC::Electrical
    .a21_set:     ELEC::Electrical
    .addr_oe_n:   ELEC::Electrical
    .ctl_oe_n:    ELEC::Electrical
    .spare:       [3]ELEC::Electrical
    .led:         [2]ELEC::Electrical

    .vcc := .power_3v3.vcc
    .gnd := .power_3v3.gnd
''')

# NOR flashes
w('    # ---- NOR flashes: nor[0] = data[0..15], nor[1] = data[16..31] ----')
w('    .nor: [2]NOR::Microchip_Tech_SST39VF6401B_70_4I_EKE')
for n in range(2):
    p = f'.nor[{n}]'
    for a in range(22):
        w(f'    {p}.A{a} ~ .addr[{a}]')
    for q in range(16):
        pin = f'DQ{q}'
        w(f'    {p}.{pin} ~ .data[{16*n+q}]')
    w(f'''    {p}.VDD ~ .vcc
    {p}.VSS_27 ~ .gnd
    {p}.VSS_46 ~ .gnd
    {p}.NC_47 ~ .vcc
    {p}.nCE ~ .gnd
    {p}.nOE ~ .nor_oe_n
    {p}.nWE ~ .nor_we_n
    {p}.NC_15 ~ .nor_ry_by_n
    {p}.nRST ~ .vcc
    {p}.nWP ~ .wp_acc''')
w('    .wp_acc: ELEC::Electrical')
w('')

# registers
w('    # ---- State register ----')
w('    .reg: [2]REG::Texas_Instruments_SN74LVC16374ADGGR')
for r in range(2):
    p = f'.reg[{r}]'
    w(f'    {p}.P1CLK ~ .clk')
    w(f'    {p}.P2CLK ~ .clk')
    w(f'    {p}.n1OE ~ .addr_oe_n')
    w(f"    {p}.n2OE ~ {'.addr_oe_n' if r == 0 else '.ctl_oe_n'}")
    for v in (7, 18, 31, 42):
        w(f'    {p}.VCC_{v} ~ .vcc')
    for g in (4, 10, 15, 21, 28, 34, 39, 45):
        w(f'    {p}.GND_{g} ~ .gnd')
qmap = {i: f'.addr[{i}]' for i in range(21)}
qmap.update({21: '.addr[21]', 22: '.led[0]', 23: '.led[1]',
             24: '.mosi', 25: '.cs_flash_n', 26: '.cs_sram_n', 27: '.cs_uart_n',
             28: '.sync', 29: '.spare[0]', 30: '.spare[1]', 31: '.spare[2]'})
for bit in range(32):
    r, dp = reg_pin(bit, 'D')
    _, qp = reg_pin(bit, 'Q')
    d = '.miso' if bit == 21 else f'.data[{bit}]'
    w(f'    .reg[{r}].{dp} ~ {d}')
    if qmap[bit]:
        w(f'    .reg[{r}].{qp} ~ {qmap[bit]}')
w('')

w('''    # ---- Clock, SCK driver, register enable, reset ----
    # 14.31818 MHz (4x NTSC colour carrier) oscillator, halved by a toggle
    # flip-flop (nQ fed back to D) into a 50% duty 7.15909 MHz clk.
    .osc: OSC::Abracon_LLC_ASE_14_31818MHZ_LR_T
    .osc.VDD ~ .vcc
    .osc.GND_Case ~ .gnd
    .osc.Output ~ .clk_2x
    .osc.Tri_State ~ .prog_n

    # 74LVC2G80: flip-flop 1 halves clk_2x (nQ fed back to D); flip-flop 2
    # synchronises the end of reset to rising clk (addr_oe_n = NOT reset_n).
    .clk_divider: DFF::Texas_Instruments_SN74LVC2G80DCTR
    .clk_divider.VCC ~ .vcc
    .clk_divider.GND ~ .gnd
    .clk_divider.P1CLK ~ .clk_2x
    .clk_divider.n1Q ~ .clk_div
    .clk_divider.P1D ~ .clk_div
    .clk_divider.P2CLK ~ .clk
    .clk_divider.P2D ~ .reset_n
    .clk_divider.n2Q ~ .addr_oe_n
    .clk_div: ELEC::Electrical

    # Programming access: the FT2232H steps clk_2x (oscillator off) and sets
    # the A21 sample bit via miso. 1k keeps them weak; both FT2232H pins are
    # inputs (high-Z) while the computer runs.
    .clk_step_resistor: ELEC::Resistor
    .clk_step_resistor.resistance &= 1kohm +/- 5%
    .clk_step ~> .clk_step_resistor ~> .clk_2x
    @trait(_, .clk_step_resistor): PARTS::has_package_requirements { .size &= PARTS::has_package_requirements::Size.I0402 }
    .a21_set_resistor: ELEC::Resistor
    .a21_set_resistor.resistance &= 1kohm +/- 5%
    .a21_set ~> .a21_set_resistor ~> .miso
    @trait(_, .a21_set_resistor): PARTS::has_package_requirements { .size &= PARTS::has_package_requirements::Size.I0402 }

    # Clock-select DIP switch into a 2:1 mux (switch carries only DC).
    # OFF (default, select pulled low): clk = 14.31818 MHz / 2, in spec for
    # 70 ns NOR. ON: clk = 14.31818 MHz direct; needs NOR access well under
    # 70 ns (out of spec; try per board, needs a 14.3 MHz ROM image).
    .clk_mux: MUX::Nexperia_74LVC1G157GV_125
    .clk_mux.VCC ~ .vcc
    .clk_mux.GND ~ .gnd
    .clk_mux.I0 ~ .clk_div
    .clk_mux.I1 ~ .clk_2x
    .clk_mux.S ~ .clk_fast_sel
    .clk_mux.Y ~ .clk
    .clk_fast_sel: ELEC::Electrical
    .clk_switch: SW::C_K_SDA01H0SBR
    .clk_switch.A1 ~ .vcc
    .clk_switch.A2 ~ .clk_fast_sel

    # SCK = inverted clk, high-Z while the control byte is disabled.
    .sck_driver: INV::Texas_Instruments_SN74LVC1G240DBVR
    .sck_driver.VCC ~ .vcc
    .sck_driver.GND ~ .gnd
    .sck_driver.A ~ .clk
    .sck_driver.Y ~ .sck
    .sck_driver.nOE ~ .ctl_oe_n

    # ctl_oe_n = NAND(prog_n, reset_n)
    .reg_enable: NAND::Texas_Instruments_SN74LVC1G00DBVR
    .reg_enable.VCC ~ .vcc
    .reg_enable.GND ~ .gnd
    .reg_enable.A ~ .prog_n
    .reg_enable.B ~ .reset_n
    .reg_enable.Y ~ .ctl_oe_n

    # 2.93 V supervisor, push-pull active-low reset, manual reset from the FT2232H.
    .supervisor: SUP::Diodes_Incorporated_APX811_29UG_7
    .supervisor.VCC ~ .vcc
    .supervisor.GND ~ .gnd
    .supervisor.nRESET ~ .reset_n
    .supervisor.nMR ~ .mr_n

    # Spare register outputs (bits 29..31) plus ground on a 1x4 header.
    .spare_header: HDR::XFCN_PZ254V_11_04P
    .spare_header.'1' ~ .spare[0]
    .spare_header.'2' ~ .spare[1]
    .spare_header.'3' ~ .spare[2]
    .spare_header.'4' ~ .gnd

    # Blinkenlights: one red LED per spare output (led[0..1], spare[0..2]).
    .status_led: [5]ELEC::LED
    .status_led_resistor: [5]ELEC::Resistor
    @for(.status_led, {
        .obj.color &= ELEC::LED::Color.RED
        .obj.diode.forward_voltage &= 1.8V..2.4V
        .obj.diode.max_current >= 10mA
        @trait(_, .obj): PARTS::has_package_requirements { .size &= PARTS::has_package_requirements::Size.I0603 }
    })
    @for(.status_led_resistor, {
        .obj.resistance &= 1kohm +/- 5%
        @trait(_, .obj): PARTS::has_package_requirements { .size &= PARTS::has_package_requirements::Size.I0402 }
    })
    .led[0]   ~> .status_led_resistor[0] ~> .status_led[0] ~> .gnd
    .led[1]   ~> .status_led_resistor[1] ~> .status_led[1] ~> .gnd
    .spare[0] ~> .status_led_resistor[2] ~> .status_led[2] ~> .gnd
    .spare[1] ~> .status_led_resistor[3] ~> .status_led[3] ~> .gnd
    .spare[2] ~> .status_led_resistor[4] ~> .status_led[4] ~> .gnd
''')

# pulls
w('    # ---- Pull resistors owned by core (docs/interfaces.md) ----')
pulls = []  # (name, net, rail, value)
for a in range(22):
    pulls.append((f'addr_pulldown[{a}]', f'.addr[{a}]', '.gnd', '10kohm'))
pulls += [
    ('sck_pulldown', '.sck', '.gnd', '10kohm'),
    ('miso_pulldown', '.miso', '.gnd', '47kohm'),
    ('cs_flash_pullup', '.cs_flash_n', '.vcc', '10kohm'),
    ('cs_sram_pullup', '.cs_sram_n', '.vcc', '10kohm'),
    ('cs_uart_pullup', '.cs_uart_n', '.vcc', '10kohm'),
    ('sync_pullup', '.sync', '.vcc', '10kohm'),
    ('mr_pullup', '.mr_n', '.vcc', '10kohm'),
    ('prog_pullup', '.prog_n', '.vcc', '10kohm'),
    ('nor_oe_pulldown', '.nor_oe_n', '.gnd', '10kohm'),
    ('nor_we_pullup', '.nor_we_n', '.vcc', '10kohm'),
    ('nor_ry_by_pullup', '.nor_ry_by_n', '.vcc', '10kohm'),
    ('wp_acc_pullup', '.wp_acc', '.vcc', '10kohm'),
    ('clk_fast_sel_pulldown', '.clk_fast_sel', '.gnd', '10kohm'),
]
w('    .addr_pulldown: [22]ELEC::Resistor')
for name, net, rail, val in pulls:
    if not name.startswith('addr_pulldown'):
        w(f'    .{name}: ELEC::Resistor')
for name, net, rail, val in pulls:
    w(f'    .{name}.resistance &= {val} +/- 5%')
    w(f'    {net} ~> .{name} ~> {rail}')
    w(f'    @trait(_, .{name}): PARTS::has_package_requirements {{ .size &= PARTS::has_package_requirements::Size.I0402 }}')
w('')

# decoupling
w('    # ---- Decoupling: 100 nF per supply pin, plus 10 uF bulk ----')
dec = []
for n in range(2):
    dec.append((f'.nor[{n}].VDD', f'.nor[{n}].VSS_27'))
for r in range(2):
    for v, g in ((7, 4), (18, 15), (31, 34), (42, 39)):
        dec.append((f'.reg[{r}].VCC_{v}', f'.reg[{r}].GND_{g}'))
for part in ('.sck_driver', '.reg_enable', '.clk_divider', '.clk_mux'):
    dec.append((f'{part}.VCC', f'{part}.GND'))
dec.append(('.osc.VDD', '.osc.GND_Case'))
dec.append(('.supervisor.VCC', '.supervisor.GND'))
w(f'    .decoupling: [{len(dec)}]ELEC::Capacitor')
w('''    @for(.decoupling, {
        .obj.capacitance &= 100nF +/- 10%
        .obj.max_voltage >= 6.3V
        @trait(_, .obj): PARTS::has_package_requirements {
            .size &= PARTS::has_package_requirements::Size.I0402
        }
    })''')
for i, (v, g) in enumerate(dec):
    w(f'    {v} ~> .decoupling[{i}] ~> {g}')
w('''    .bulk: ELEC::Capacitor {
        .capacitance &= 10uF +/- 20%
        .max_voltage >= 10V
        @trait(_): PARTS::has_package_requirements {
            .size &= PARTS::has_package_requirements::Size.I0805
        }
    }
    .vcc ~> .bulk ~> .gnd
}

.CoreTest: @type {
    .jlc_stackup: ELEC::JLC::PCB::JLC04161H_3313
    @trait(_): ELEC::PCB::is_pcb { .stackup :=: jlc_stackup.stackup }
    .rail: ELEC::V2::ElectricPowerBus { .voltage &= 3.3V +/- 5% }
    .core: Core
    .rail.interface ~ .core.power_3v3
}
''')
open('src/modules/core.ato', 'w').write('\n'.join(L))
