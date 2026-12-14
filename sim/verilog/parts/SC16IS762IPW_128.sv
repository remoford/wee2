`timescale 1ns/1ps
// SC16IS762: dual UART with SPI interface and 8 GPIOs. Behavioural model.
// Written from memory of the NXP SC16IS752/762 datasheet (no PDF in the
// library): verify register details before relying on them.
//
// SPI (mode 0): first byte  = R/nW(7) | A[3:0](6:3) | CH[1:0](2:1) | x(0);
//   R/nW = 1 reads. Following bytes are data; SO changes on SCLK falling
//   (~15 ns, like the 23LC1024). Further bytes keep accessing the same
//   register, so RHR/THR burst through the FIFOs.
// Registers (LCR[7]=0): 0 RHR/THR  1 IER  2 IIR/FCR  3 LCR  4 MCR  5 LSR
//   6 MSR  7 SPR  8 TXLVL  9 RXLVL  A IODir  B IOState  C IOIntEna  E IOControl
//   F EFCR. LCR[7]=1: 0 DLL, 1 DLH.
// UART: baud = XTAL1 / (16 * divisor) (MCR[7] prescale /4 modelled), 5..8
//   data bits from LCR[1:0], no parity, 1 stop bit. 64-byte FIFOs. LSR bits:
//   0 data ready, 5 THR empty, 6 transmitter empty. TXLVL = free TX spaces.
// GPIO: IODir bit = 1 drives IOState bit; 0 leaves the pin high-Z (inputs read
//   the pin). Modem-pin functions (IOControl) are not modelled.
// Flow control: LCR=BFh exposes EFR at 2 (bit 4 enhanced, 6 auto-RTS,
//   7 auto-CTS). With EFR[4] and MCR[2], 6 is TCR (halt [3:0], resume [7:4],
//   in units of 4 characters) and 7 is TLR (stored only). Auto-RTS raises nRTS
//   when the RX FIFO reaches the halt level and lowers it at or below resume;
//   auto-CTS starts no new character while nCTS is high.
// Not modelled: interrupts (nIRQ stays high-Z), parity, Xon/Xoff, I2C mode.
/* verilator lint_off UNUSEDSIGNAL */
/* verilator lint_off MULTIDRIVEN */
module SC16IS762IPW_128 (
  inout wire A1_SI, RXA, RXB, SCL_SCLK, SDA_VSS, TXA, TXB, VDD, VSS,
  inout wire XTAL1, XTAL2, nA0_CS, nCTSA, nCTSB,
  inout wire nGPIO0_DSRB, nGPIO1_DTRB, nGPIO2_CDB, nGPIO3_RIB,
  inout wire nGPIO4_DSRA, nGPIO5_DTRA, nGPIO6_CDA, nGPIO7_RIA,
  inout wire nI2C_SPI, nIRQ, nRESET, nRTSA, nRTSB, n_c_SO
);
  // ------------------------------------------------------------- registers
  logic [7:0] lcr[2], mcr[2], ier[2], spr[2], dll[2], dlh[2], efr[2], tcr[2], tlr[2];
  logic [7:0] iodir, iostate_out, ioctl;
  // 64-byte FIFOs as ring buffers (Icarus has no arrays of queues).
  logic [7:0] rxm[2][64], txm[2][64];
  int rxh[2], rxn[2], txh[2], txn[2];
  function automatic void push(bit tx, int ch, logic [7:0] d);
    if (tx) begin if (txn[ch] < 64) begin txm[ch][(txh[ch] + txn[ch]) % 64] = d; txn[ch]++; end end
    else    begin if (rxn[ch] < 64) begin rxm[ch][(rxh[ch] + rxn[ch]) % 64] = d; rxn[ch]++; end end
  endfunction
  function automatic logic [7:0] pop(bit tx, int ch);
    logic [7:0] d;
    if (tx) begin d = txm[ch][txh[ch]]; txh[ch] = (txh[ch] + 1) % 64; txn[ch]--; end
    else    begin d = rxm[ch][rxh[ch]]; rxh[ch] = (rxh[ch] + 1) % 64; rxn[ch]--; end
    return d;
  endfunction

  wire [7:0] gpio_in = {nGPIO7_RIA, nGPIO6_CDA, nGPIO5_DTRA, nGPIO4_DSRA,
                        nGPIO3_RIB, nGPIO2_CDB, nGPIO1_DTRB, nGPIO0_DSRB};
  assign nGPIO0_DSRB = iodir[0] ? iostate_out[0] : 1'bz;
  assign nGPIO1_DTRB = iodir[1] ? iostate_out[1] : 1'bz;
  assign nGPIO2_CDB  = iodir[2] ? iostate_out[2] : 1'bz;
  assign nGPIO3_RIB  = iodir[3] ? iostate_out[3] : 1'bz;
  assign nGPIO4_DSRA = iodir[4] ? iostate_out[4] : 1'bz;
  assign nGPIO5_DTRA = iodir[5] ? iostate_out[5] : 1'bz;
  assign nGPIO6_CDA  = iodir[6] ? iostate_out[6] : 1'bz;
  assign nGPIO7_RIA  = iodir[7] ? iostate_out[7] : 1'bz;

  logic tx_busy[2];
  logic rts_q[2];                    // nRTS level (0 = ready to receive)
  assign nRTSA = rts_q[0];
  assign nRTSB = rts_q[1];
  function automatic bit tcr_on(int ch); return efr[ch][4] && mcr[ch][2]; endfunction
  function automatic void flow(int ch);
    if (!efr[ch][6]) rts_q[ch] = 0;
    else if (rxn[ch] >= 4 * tcr[ch][3:0]) rts_q[ch] = 1;
    else if (rxn[ch] <= 4 * tcr[ch][7:4]) rts_q[ch] = 0;
  endfunction
  logic [7:0] lsr0, lsr1;

  function automatic logic [7:0] lsr(int ch);
    return {1'b0, (txn[ch] == 0 && !tx_busy[ch]), (txn[ch] == 0),
            4'b0, (rxn[ch] != 0)};
  endfunction

  task automatic do_reset();
    for (int c = 0; c < 2; c++) begin
      lcr[c] = 8'h1D; efr[c] = 0; tcr[c] = 0; tlr[c] = 0; rts_q[c] = 0; mcr[c] = 0; ier[c] = 0; spr[c] = 0; dll[c] = 0; dlh[c] = 0;
      rxh[c] = 0; rxn[c] = 0; txh[c] = 0; txn[c] = 0;
    end
    iodir = 0; iostate_out = 0; ioctl = 0;
  endtask
  initial do_reset();
  always @(negedge nRESET) do_reset();

  function automatic logic [7:0] rd(int ch, int a);
    if (lcr[ch][7] && a == 0) return dll[ch];
    if (lcr[ch][7] && a == 1) return dlh[ch];
    if (lcr[ch] == 8'hBF && a == 2) return efr[ch];
    if (tcr_on(ch) && a == 6) return tcr[ch];
    if (tcr_on(ch) && a == 7) return tlr[ch];
    case (a)
      0: return rxn[ch] ? rxm[ch][rxh[ch]] : 8'h00;   // peek; popped once sent
      1: return ier[ch];
      2: return 8'hC1;                       // FIFOs on, no interrupt pending
      3: return lcr[ch];
      4: return mcr[ch];
      5: return lsr(ch);
      6: return 8'h00;
      7: return spr[ch];
      8: return 8'(64 - txn[ch]);
      9: return 8'(rxn[ch]);
      10: return iodir;
      11: return gpio_in;
      14: return ioctl;
      default: return 8'h00;
    endcase
  endfunction

  task automatic wr(int ch, int a, logic [7:0] d);
    if ($test$plusargs("UARTDBG")) $display("%t uart wr ch%0d a%0d %h lcr=%h efr=%h mcr=%h", $realtime, ch, a, d, lcr[ch], efr[ch], mcr[ch]);
    if (lcr[ch][7] && a == 0) dll[ch] = d;
    else if (lcr[ch][7] && a == 1) dlh[ch] = d;
    else if (lcr[ch] == 8'hBF && a == 2) begin efr[ch] = d; void'(flow(ch)); end
    else if (lcr[ch] == 8'hBF && a != 3) ;   // LCR stays accessible in every register set
    else if (efr[ch][4] && mcr[ch][2] && a == 6) begin tcr[ch] = d; void'(flow(ch)); end
    else if ((efr[ch][4] && mcr[ch][2]) && a == 7) tlr[ch] = d;
    else case (a)
      0: push(1, ch, d);
      1: ier[ch] = d;
      2: begin if (d[1]) rxn[ch] = 0; if (d[2]) txn[ch] = 0; void'(flow(ch)); end
      3: lcr[ch] = d;
      4: mcr[ch] = d;
      7: spr[ch] = d;
      10: iodir = d;
      11: iostate_out = d;
      14: begin ioctl = d; if (d[3]) do_reset(); end
      default: ;
    endcase
  endtask

  // ------------------------------------------------------------------ SPI
  logic [7:0] sh, cmd, dout;
  int nbit;
  logic so_bit, so_en;
  wire so_on, so_d;
  assign #15 so_on = so_en && !nA0_CS;
  assign #15 so_d = so_bit;
  assign n_c_SO = so_on ? so_d : 1'bz;

  always @(negedge nA0_CS) begin nbit = 0; so_en <= 0; end
  always @(posedge nA0_CS) so_en <= 0;

  always @(posedge SCL_SCLK) if (!nA0_CS) begin
    sh = {sh[6:0], A1_SI};
    nbit++;
    if (nbit % 8 == 0) begin
      if (nbit == 8) begin
        cmd = sh;
        if (cmd[7]) begin dout = rd(cmd[2:1], cmd[6:3]); so_en <= 1; if ($test$plusargs("UARTDBG") && cmd[6:3] != 9) $display("%t uart rd a%0d -> %h", $realtime, cmd[6:3], dout); end
      end else if (cmd[7]) begin
        // a whole byte went out: consume it if it came from the RX FIFO
        if (cmd[6:3] == 0 && !lcr[cmd[2:1]][7] && rxn[cmd[2:1]] != 0)
          begin void'(pop(0, cmd[2:1])); void'(flow(cmd[2:1])); end
        dout = rd(cmd[2:1], cmd[6:3]);
      end else begin
        wr(cmd[2:1], cmd[6:3], sh);
      end
    end
  end
  // Shift the read byte out MSB first, one bit per falling edge after the
  // command byte (bit 7 appears on the falling edge ending the command).
  always @(negedge SCL_SCLK) if (!nA0_CS && so_en) begin
    so_bit <= dout[7 - (nbit % 8)];
  end

  // ----------------------------------------------------------------- UART
  // One bit time = 16 * divisor * prescale XTAL1 cycles.
  function automatic int bit_clocks(int ch);
    int div = {dlh[ch], dll[ch]};
    return 16 * div * (mcr[ch][7] ? 4 : 1);
  endfunction
  function automatic int nbits(int ch); return 5 + lcr[ch][1:0]; endfunction

  logic txa_q = 1, txb_q = 1;
  assign TXA = txa_q;
  assign TXB = txb_q;

  // The serial side is clocked logic: one step per XTAL1 cycle, or in cycle
  // mode (WEE2_CYCLE) one tick per machine clock counting two XTAL1 cycles,
  // which is exactly what the board's 14.318 MHz oscillator gives it (the
  // machine clock is that oscillator halved). Bit times are in XTAL1 cycles.
`ifdef WEE2_CYCLE
  wire utick = $root.wee2_sim.mclk;
  localparam int USTEP = 2;
`else
  wire utick = XTAL1;
  localparam int USTEP = 1;
`endif
  int tx_t[2], tx_i[2], rx_t[2], rx_i[2];   // tx_i/rx_i: -2 idle, -1 start bit, 0.. data, nbits stop
  logic [7:0] tx_b[2], rx_b[2];
  logic rx_prev[2];
  initial for (int c = 0; c < 2; c++) begin tx_i[c] = -2; rx_i[c] = -2; tx_busy[c] = 0; rx_prev[c] = 1; end

  function automatic void set_tx(int ch, logic v);
    if (ch == 0) txa_q = v; else txb_q = v;
  endfunction

  always @(posedge utick) begin
    for (int ch = 0; ch < 2; ch++) begin
      logic cts_hi = (ch == 0 ? nCTSA : nCTSB) === 1'b1;
      logic rx_in = ch == 0 ? RXA : RXB;
      // transmitter: start, data LSB first, stop
      if (tx_i[ch] == -2) begin
        if (txn[ch] != 0 && bit_clocks(ch) != 0 && !(efr[ch][7] && cts_hi)) begin
          tx_busy[ch] = 1;
          tx_b[ch] = pop(1, ch);
          tx_i[ch] = -1;
          tx_t[ch] = 0;
          set_tx(ch, 0);
        end
      end else begin
        tx_t[ch] += USTEP;
        if (tx_t[ch] >= bit_clocks(ch)) begin
          tx_t[ch] -= bit_clocks(ch);
          tx_i[ch]++;
          if (tx_i[ch] < nbits(ch)) set_tx(ch, tx_b[ch][tx_i[ch]]);
          else if (tx_i[ch] == nbits(ch)) set_tx(ch, 1);
          else begin tx_i[ch] = -2; tx_busy[ch] = 0; end
        end
      end
      // receiver: a falling edge, then the middle of each bit
      if (rx_i[ch] == -2) begin
        if (rx_prev[ch] && !rx_in && bit_clocks(ch) != 0) begin
          rx_i[ch] = -1;
          rx_t[ch] = 0;
          rx_b[ch] = 0;
          if ($test$plusargs("UARTDBG")) $display("%t uart start ch%0d bc=%0d", $realtime, ch, bit_clocks(ch));
        end
      end else begin
        rx_t[ch] += USTEP;
        if (rx_t[ch] >= (rx_i[ch] == -1 ? bit_clocks(ch) / 2 : bit_clocks(ch))) begin
          rx_t[ch] -= rx_i[ch] == -1 ? bit_clocks(ch) / 2 : bit_clocks(ch);
          if (rx_i[ch] >= 0 && rx_i[ch] < nbits(ch)) rx_b[ch][rx_i[ch]] = rx_in;
          if (rx_i[ch] == nbits(ch)) begin               // the stop bit's middle
            push(0, ch, rx_b[ch]);
            void'(flow(ch));
            if ($test$plusargs("UARTDBG")) $display("%t uart rx ch%0d %h", $realtime, ch, rx_b[ch]);
            rx_i[ch] = -2;
          end else rx_i[ch]++;
        end
      end
      rx_prev[ch] = rx_in;
    end
  end
endmodule
