`timescale 1ns/1ps
// MAX3232CSE+T (.ato/cache/bf6c40ee-0a1d-488d-a703-11f203602dde@6a7a1507718f9fec73252dbd8324fce287fe69bb/Analog_Devices_Inc_Maxim_Integrated_MAX3232CSE_T.ato)
// Logic model. RS-232 pins carry the line's logic sense, not its voltage:
// 1 = space (positive), 0 = mark (negative). Each driver inverts its TTL input,
// each receiver inverts its line; an open receiver input reads mark (the
// part's 5 kOhm pull-down), so its output idles high. No charge pump model.
module MAX3232CSE_T (
  inout wire C1neg,
  inout wire C1pos,
  inout wire C2neg,
  inout wire C2pos,
  inout wire GND,
  inout wire R1IN,
  inout wire R1OUT,
  inout wire R2IN,
  inout wire R2OUT,
  inout wire T1IN,
  inout wire T1OUT,
  inout wire T2IN,
  inout wire T2OUT,
  inout wire VCC,
  inout wire Vneg,
  inout wire Vpos
);
  assign T1OUT = ~T1IN;
  assign T2OUT = ~T2IN;
  assign R1OUT = (R1IN === 1'b1) ? 1'b0 : 1'b1;
  assign R2OUT = (R2IN === 1'b1) ? 1'b0 : 1'b1;
endmodule
