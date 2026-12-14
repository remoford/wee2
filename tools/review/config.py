"""What the review needs to know about wee2 that the files don't say."""

# Supply nets (decoupling is measured from their IC pins); quiet nets aren't aggressors.
SUPPLIES = ["vcc", "cap-power-power", "cap-power-power-1", "cap-power-power-2", "decoupling[1]-power-vcc"]
QUIET = set(SUPPLIES) | {"gnd"}

# Edge-sensitive nets: a crosstalk spike here is an extra clock, a reset, a write.
SENSITIVE = ["P2CLK", "clk_2x", "clk_div", "sck", "clk_step", "reset_n", "addr_oe_n", "ctl_oe_n",
             "prog_n", "mr_n", "nor_we_n", "STCP", "cs_sram_n", "cs_flash_n", "cs_uart_n", "miso",
             "clk_fast_sel"]

# What interface chips drive before any software configures them (from their
# datasheets). FT2232H with no EEPROM: "will default to dual serial ports"
# (FT_000061 v2.6); RS232 mode outputs, Table 3.5; ** pins are inputs with
# ~75 kOhm pull-ups.
POWER_UP_DRIVES = {
    "U19": {
        "16": "ADBUS0 TXD output (idle high)", "18": "ADBUS2 RTS# output", "21": "ADBUS4 DTR# output",
        "26": "ACBUS0 TXDEN output", "29": "ACBUS3 RXLED# output", "30": "ACBUS4 TXLED# output",
        "38": "BDBUS0 TXD output (idle high)", "40": "BDBUS2 RTS# output (high when idle)",
        "43": "BDBUS4 DTR# output", "48": "BCBUS0 TXDEN output", "54": "BCBUS3 RXLED# output",
        "55": "BCBUS4 TXLED# output",
        "52": "BCBUS1 input, ~75k pull-up", "53": "BCBUS2 input, ~75k pull-up",
        "57": "BCBUS5 input, ~75k pull-up", "58": "BCBUS6 input, ~75k pull-up",
        "59": "BCBUS7 PWRSAV# input (low = suspend), no pull-up stated",
    },
}

DECOUPLING_LIMIT_MM = 10.0     # a supply pin with no capacitor this close is flagged (pins merely tied to a rail show up too)
