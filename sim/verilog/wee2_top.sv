// wee2's board: what is on it and how it connects. This file is the source of
// truth: edit it. Each part is an instance with its ordering data as
// attributes (mpn, manufacturer, lcsc, package, value; address: where it sat
// in rev A's .ato), and each of its pads a port connection marked with
// (* pad="N" *). The chips' behaviour is in parts/; R, C, L, F and D are
// passive, and HOLE a mounting hole (parts/passives.sv); they do nothing in the simulation, so each pull
// resistor also has a weak assign below, its comment naming the resistor
// (scripts/svboard.py checks the pairs). Brought in from atopile's layout of
// rev A by scripts/gen_verilog.py --import.
`timescale 1ns/1ps
`default_nettype none
module wee2_top;
  wire [21:0] addr;
  wire [31:0] data;
  wire [1:0] led;
  wire [2:0] spare;
  wire n_1;
  wire n_18;
  wire n_19;
  wire n_2;
  wire n_21;
  wire n_22;
  wire n_23;
  wire n_24;
  wire n_26;
  wire n_27;
  wire n_28;
  wire n_29;
  wire n_3;
  wire n_30;
  wire n_32;
  wire n_33;
  wire n_34;
  wire n_4;
  wire n_58;
  wire n_59;
  wire n_6;
  wire n_7;
  wire n_8;
  wire n_9;
  wire A5;
  wire A8;
  wire B5;
  wire B8;
  wire DS;
  wire EECLK;
  wire EECS;
  wire EEDATA;
  wire NC;
  wire P2CLK;
  wire Q7S;
  wire R1IN;
  wire R1OUT;
  wire R2OUT;
  wire REF;
  wire STCP;
  wire T1IN;
  wire T1OUT;
  wire T2IN;
  wire a21_set;
  wire addr_oe_n;
  wire anode;
  wire cap_power_power;
  wire cap_power_power_1;
  wire cap_power_power_2;
  wire clk_2x;
  wire clk_div;
  wire clk_fast_sel;
  wire clk_step;
  wire console_rx;
  wire console_tx;
  wire core_anode;
  wire core_anode_1;
  wire core_anode_2;
  wire core_anode_3;
  wire cs_flash_n;
  wire cs_sram_n;
  wire cs_uart_n;
  wire ctl_oe_n;
  wire decoupling_1__power_vcc;
  wire gnd;
  wire luma_buf;
  wire lv;
  wire miso;
  wire mosi;
  wire mr_n;
  wire nGPIO2_CDB;
  wire nGPIO3_RIB;
  wire nGPIO4_DSRA;
  wire nGPIO5_DTRA;
  wire nGPIO6_CDA;
  wire nGPIO7_RIA;
  wire nIRQ;
  wire nOE;
  wire nPWREN;
  wire nRESET;
  wire nRTSA;
  wire nSUSPEND;
  wire nWP;
  wire nor_oe_n;
  wire nor_ry_by_n;
  wire nor_we_n;
  wire peripherals_3;
  wire peripherals_7;
  wire peripherals_7_1;
  wire peripherals_uart_7;
  wire power;
  wire prog_n;
  wire programmer_DS;
  wire programmer_DS_1;
  wire ps2_clk;
  wire ps2_data;
  wire ps2_video_ps2_jack_6;
  wire pump_caps_1__power_lv;
  wire pump_caps_1__power_power;
  wire pump_caps_2__power_power;
  wire pump_caps_3__power_lv;
  wire reset_n;
  wire sck;
  wire sync;
  wire sync_buf;
  wire usb_dm;
  wire usb_dp;
  wire vbus_raw;
  wire vcc;
  wire video_out;
  wire xtal_load_i_power_power;
  wire xtal_load_o_power_power;

  // The rails, and the pull resistors' effect.
  assign gnd = 1'b0;
  assign vcc = 1'b1;
  assign (weak0, weak1) n_19 = 1'b0;  // pull-down R62
  assign (weak0, weak1) n_3 = 1'b1;  // pull-up R44
  assign (weak0, weak1) n_7 = 1'b1;  // pull-up R43
  assign (weak0, weak1) A5 = 1'b0;  // pull-down R60
  assign (weak0, weak1) B5 = 1'b0;  // pull-down R61
  assign (weak0, weak1) REF = 1'b0;  // pull-down R63
  assign (weak0, weak1) STCP = 1'b0;  // pull-down R57
  assign (weak0, weak1) addr[0] = 1'b0;  // pull-down R2
  assign (weak0, weak1) addr[1] = 1'b0;  // pull-down R3
  assign (weak0, weak1) addr[2] = 1'b0;  // pull-down R4
  assign (weak0, weak1) addr[3] = 1'b0;  // pull-down R5
  assign (weak0, weak1) addr[4] = 1'b0;  // pull-down R6
  assign (weak0, weak1) addr[5] = 1'b0;  // pull-down R7
  assign (weak0, weak1) addr[6] = 1'b0;  // pull-down R8
  assign (weak0, weak1) addr[7] = 1'b0;  // pull-down R9
  assign (weak0, weak1) addr[8] = 1'b0;  // pull-down R10
  assign (weak0, weak1) addr[9] = 1'b0;  // pull-down R11
  assign (weak0, weak1) addr[10] = 1'b0;  // pull-down R12
  assign (weak0, weak1) addr[11] = 1'b0;  // pull-down R13
  assign (weak0, weak1) addr[12] = 1'b0;  // pull-down R14
  assign (weak0, weak1) addr[13] = 1'b0;  // pull-down R15
  assign (weak0, weak1) addr[14] = 1'b0;  // pull-down R16
  assign (weak0, weak1) addr[15] = 1'b0;  // pull-down R17
  assign (weak0, weak1) addr[16] = 1'b0;  // pull-down R18
  assign (weak0, weak1) addr[17] = 1'b0;  // pull-down R19
  assign (weak0, weak1) addr[18] = 1'b0;  // pull-down R20
  assign (weak0, weak1) addr[19] = 1'b0;  // pull-down R21
  assign (weak0, weak1) addr[20] = 1'b0;  // pull-down R22
  assign (weak0, weak1) addr[21] = 1'b0;  // pull-down R23
  assign (weak0, weak1) clk_fast_sel = 1'b0;  // pull-down R24
  assign (weak0, weak1) cs_flash_n = 1'b1;  // pull-up R26
  assign (weak0, weak1) cs_sram_n = 1'b1;  // pull-up R27
  assign (weak0, weak1) cs_uart_n = 1'b1;  // pull-up R28
  assign (weak0, weak1) miso = 1'b0;  // pull-down R29
  assign (weak0, weak1) mr_n = 1'b1;  // pull-up R30
  assign (weak0, weak1) nGPIO2_CDB = 1'b1;  // pull-up R47
  assign (weak0, weak1) nGPIO3_RIB = 1'b1;  // pull-up R48
  assign (weak0, weak1) nGPIO4_DSRA = 1'b1;  // pull-up R49
  assign (weak0, weak1) nGPIO5_DTRA = 1'b1;  // pull-up R50
  assign (weak0, weak1) nGPIO6_CDA = 1'b1;  // pull-up R51
  assign (weak0, weak1) nGPIO7_RIA = 1'b1;  // pull-up R52
  assign (weak0, weak1) nIRQ = 1'b1;  // pull-up R55
  assign (weak0, weak1) nOE = 1'b1;  // pull-up R56
  assign (weak0, weak1) nRESET = 1'b1;  // pull-up R64
  assign (weak0, weak1) nWP = 1'b1;  // pull-up R42
  assign (weak0, weak1) nor_oe_n = 1'b0;  // pull-down R31
  assign (weak0, weak1) nor_ry_by_n = 1'b1;  // pull-up R32
  assign (weak0, weak1) nor_we_n = 1'b1;  // pull-up R33
  assign (weak0, weak1) peripherals_3 = 1'b1;  // pull-up R54
  assign (weak0, weak1) peripherals_7_1 = 1'b1;  // pull-up R53
  assign (weak0, weak1) prog_n = 1'b1;  // pull-up R34
  assign (weak0, weak1) ps2_clk = 1'b1;  // pull-up R45
  assign (weak0, weak1) ps2_data = 1'b1;  // pull-up R46
  assign (weak0, weak1) sck = 1'b0;  // pull-down R35
  assign (weak0, weak1) sync = 1'b1;  // pull-up R41

  (* address="ps2_video.video_jack", mpn="AV-5", manufacturer="BOOMELE", lcsc="C18080", package="Plugin" *)
  AV_5 AV1 (
    (* pad="1" *) .pad_1     (gnd),
    (* pad="2" *) .pad_2     (video_out)
  );

  (* address="core.bulk", mpn="GRM21BR61H106KE43L", manufacturer="Murata Electronics", lcsc="C440198", package="0805", value="10µF ±10% 50V X5R" *)
  C C1 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[0]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C2 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[1]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C3 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[2]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C4 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[3]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C5 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[4]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C6 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[5]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C7 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[6]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C8 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[7]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C9 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[8]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C10 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="core.decoupling[9]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C11 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="clock.decoupling[0]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C12 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="clock.decoupling[1]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C13 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="clock.decoupling[2]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C14 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="clock.decoupling[3]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C15 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="clock.decoupling[4]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C16 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="clock.decoupling[5]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C17 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="peripherals.bulk", mpn="GRM21BR61H106KE43L", manufacturer="Murata Electronics", lcsc="C440198", package="0805", value="10µF ±10% 50V X5R" *)
  C C18 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="peripherals.flash_decouple.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C19 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="peripherals.pump_caps[0]", mpn="CL05B104KB5NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C960916", package="0402", value="100nF ±10% 50V X7R" *)
  C C20 ((* pad="1" *) .p1(power), (* pad="2" *) .p2(lv));

  (* address="peripherals.pump_caps[1]", mpn="CL05B104KB5NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C960916", package="0402", value="100nF ±10% 50V X7R" *)
  C C21 ((* pad="1" *) .p1(pump_caps_1__power_power), (* pad="2" *) .p2(pump_caps_1__power_lv));

  (* address="peripherals.pump_caps[2]", mpn="CL05B104KB5NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C960916", package="0402", value="100nF ±10% 50V X7R" *)
  C C22 ((* pad="1" *) .p1(pump_caps_2__power_power), (* pad="2" *) .p2(gnd));

  (* address="peripherals.pump_caps[3]", mpn="CL05B104KB5NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C960916", package="0402", value="100nF ±10% 50V X7R" *)
  C C23 ((* pad="1" *) .p1(gnd), (* pad="2" *) .p2(pump_caps_3__power_lv));

  (* address="peripherals.rs232_decouple.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C24 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="peripherals.sram_decouple.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C25 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="peripherals.uart_decouple.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C26 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="programmer.decoupling_write[0]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C27 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="programmer.decoupling_write[1]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C28 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="programmer.decoupling_write[2]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C29 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="programmer.decoupling_write[3]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C30 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="ps2_video.decoupling[0]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C31 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="ps2_video.decoupling[1]", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C32 ((* pad="1" *) .p1(decoupling_1__power_vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_3v3.cap", mpn="GRM21BR61H106KE43L", manufacturer="Murata Electronics", lcsc="C440198", package="0805", value="10µF ±10% 50V X5R" *)
  C C33 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_5v.cap", mpn="GRM21BR61H106KE43L", manufacturer="Murata Electronics", lcsc="C440198", package="0805", value="10µF ±10% 50V X5R" *)
  C C34 ((* pad="1" *) .p1(decoupling_1__power_vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_vccio.cap", mpn="CL10A475KP8NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C1705", package="0603", value="4.7µF ±10% 10V X5R" *)
  C C35 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_vcore.cap", mpn="CL10A475KP8NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C1705", package="0603", value="4.7µF ±10% 10V X5R" *)
  C C36 ((* pad="1" *) .p1(cap_power_power), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_vphy.cap", mpn="CL10A475KP8NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C1705", package="0603", value="4.7µF ±10% 10V X5R" *)
  C C37 ((* pad="1" *) .p1(cap_power_power_1), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_vpll.cap", mpn="CL10A475KP8NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C1705", package="0603", value="4.7µF ±10% 10V X5R" *)
  C C38 ((* pad="1" *) .p1(cap_power_power_2), (* pad="2" *) .p2(gnd));

  (* address="usb_power.bulk_vregin.cap", mpn="CL10A475KP8NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C1705", package="0603", value="4.7µF ±10% 10V X5R" *)
  C C39 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_5v.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C40 ((* pad="1" *) .p1(decoupling_1__power_vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_ldo_out.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C41 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vccio_20.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C42 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vccio_31.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C43 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vccio_42.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C44 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vccio_56.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C45 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vcore_12.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C46 ((* pad="1" *) .p1(cap_power_power), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vcore_37.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C47 ((* pad="1" *) .p1(cap_power_power), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vcore_64.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C48 ((* pad="1" *) .p1(cap_power_power), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vphy.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C49 ((* pad="1" *) .p1(cap_power_power_1), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vpll.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C50 ((* pad="1" *) .p1(cap_power_power_2), (* pad="2" *) .p2(gnd));

  (* address="usb_power.decap_vregin.cap", mpn="GRM155R71A104KA01D", manufacturer="Murata Electronics", lcsc="C71687", package="0402", value="100nF ±10% 10V X7R" *)
  C C51 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.ldo_in.cap", mpn="CL10A475KP8NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C1705", package="0603", value="4.7µF ±10% 10V X5R" *)
  C C52 ((* pad="1" *) .p1(decoupling_1__power_vcc), (* pad="2" *) .p2(gnd));

  (* address="usb_power.xtal_load_i", mpn="CL05C300JB5NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C159804", package="0402", value="30pF ±5% 50V C0G" *)
  C C53 ((* pad="1" *) .p1(xtal_load_i_power_power), (* pad="2" *) .p2(gnd));

  (* address="usb_power.xtal_load_o", mpn="CL05C300JB5NNNC", manufacturer="Samsung Electro-Mechanics", lcsc="C159804", package="0402", value="30pF ±5% 50V C0G" *)
  C C54 ((* pad="1" *) .p1(xtal_load_o_power_power), (* pad="2" *) .p2(gnd));

  (* address="ps2_video.ps2_jack", mpn="MD-60SM", manufacturer="CUI", lcsc="C22359735", package="Plugin,13x14mm" *)
  MD_60SM CN1 (
    (* pad="1" *) .pad_1     (ps2_data),
    (* pad="2" *) .pad_2     (n_2),
    (* pad="3" *) .pad_3     (gnd),
    (* pad="4" *) .pad_4     (decoupling_1__power_vcc),
    (* pad="5" *) .pad_5     (ps2_clk),
    (* pad="6" *) .pad_6     (ps2_video_ps2_jack_6),
    (* pad="7" *) .pad_7     (gnd),
    (* pad="8" *) .pad_8     (gnd),
    (* pad="9" *) .pad_9     (gnd)
  );

  (* address="core.status_led[0]", mpn="APT1608SURCK", manufacturer="Kingbright", lcsc="C5875723", package="0603", value="230mcd RED Vf 2.1V" *)
  D D1 ((* pad="1" *) .p1(gnd), (* pad="2" *) .p2(anode));

  (* address="core.status_led[1]", mpn="APT1608SURCK", manufacturer="Kingbright", lcsc="C5875723", package="0603", value="230mcd RED Vf 2.1V" *)
  D D3 ((* pad="1" *) .p1(gnd), (* pad="2" *) .p2(core_anode));

  (* address="core.status_led[2]", mpn="APT1608SURCK", manufacturer="Kingbright", lcsc="C5875723", package="0603", value="230mcd RED Vf 2.1V" *)
  D D5 ((* pad="1" *) .p1(gnd), (* pad="2" *) .p2(core_anode_1));

  (* address="core.status_led[3]", mpn="APT1608SURCK", manufacturer="Kingbright", lcsc="C5875723", package="0603", value="230mcd RED Vf 2.1V" *)
  D D7 ((* pad="1" *) .p1(gnd), (* pad="2" *) .p2(core_anode_2));

  (* address="core.status_led[4]", mpn="APT1608SURCK", manufacturer="Kingbright", lcsc="C5875723", package="0603", value="230mcd RED Vf 2.1V" *)
  D D9 ((* pad="1" *) .p1(gnd), (* pad="2" *) .p2(core_anode_3));

  (* address="usb_power.usb_esd", mpn="USBLC6-2SC6", manufacturer="STMicroelectronics", lcsc="C7519", package="SOT-23-6L" *)
  USBLC6_2SC6 D11 (
    (* pad="1" *) .pad_1     (usb_dp),
    (* pad="2" *) .pad_2     (gnd),
    (* pad="3" *) .pad_3     (usb_dm),
    (* pad="4" *) .pad_4     (usb_dm),
    (* pad="5" *) .pad_5     (decoupling_1__power_vcc),
    (* pad="6" *) .pad_6     (usb_dp)
  );

  (* address="usb_power.vbus_fuse", mpn="JK-MSMD050", manufacturer="Jinrui Electronic Materials Co.", lcsc="C369167", package="1812" *)
  F F1 ((* pad="1" *) .p1(vbus_raw), (* pad="2" *) .p2(decoupling_1__power_vcc));

  (* address="core.spare_header", mpn="PZ254V-11-04P", manufacturer="XFCN", lcsc="C492403", package="Plugin,P=2.54mm" *)
  PZ254V_11_04P H1 (
    (* pad="1" *) .pad_1     (spare[0]),
    (* pad="2" *) .pad_2     (spare[1]),
    (* pad="3" *) .pad_3     (spare[2]),
    (* pad="4" *) .pad_4     (gnd)
  );

  (* address="mounting_hole[0]" *)
  HOLE H2 ((* pad="1" *) .p1(gnd));

  (* address="mounting_hole[1]" *)
  HOLE H3 ((* pad="1" *) .p1(gnd));

  (* address="mounting_hole[2]" *)
  HOLE H4 ((* pad="1" *) .p1(gnd));

  (* address="mounting_hole[3]" *)
  HOLE H5 ((* pad="1" *) .p1(gnd));

  (* address="peripherals.serial_port", mpn="DS1037-09MNAKT74-0CC", manufacturer="CONNFLY Elec", lcsc="C75750", package="Push-Pull" *)
  DS1037_09MNAKT74_0CC J1 (
    (* pad="1" *) .MH1       (n_1),
    (* pad="2" *) .pad_2     (R1IN),
    (* pad="3" *) .pad_3     (T1OUT),
    (* pad="4" *) .pad_4     (n_4),
    (* pad="5" *) .pad_5     (gnd),
    (* pad="6" *) .pad_6     (n_6),
    (* pad="7" *) .pad_7     (peripherals_7),
    (* pad="8" *) .pad_8     (n_8),
    (* pad="9" *) .pad_9     (n_9),
    (* pad="10" *) .pad_10    (gnd),
    (* pad="11" *) .MH2       (gnd)
  );

  (* address="usb_power.fb_vphy", mpn="BLM18PG221SN1D", manufacturer="Murata Electronics", lcsc="C80165", package="0603" *)
  L L1 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(cap_power_power_1));

  (* address="usb_power.fb_vpll", mpn="BLM18PG221SN1D", manufacturer="Murata Electronics", lcsc="C80165", package="0603" *)
  L L2 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(cap_power_power_2));

  (* address="clock.osc", mpn="ASE-14.31818MHZ-LR-T", manufacturer="Abracon LLC", lcsc="C1995362", package="SMD3225-4P" *)
  ASE_14_31818MHZ_LR_T OSC1 (
    (* pad="1" *) .Tri_State (prog_n),
    (* pad="2" *) .GND_Case  (gnd),
    (* pad="3" *) .Output    (clk_2x),
    (* pad="4" *) .VDD       (vcc)
  );

  (* address="core.a21_set_resistor", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R1 ((* pad="1" *) .p1(a21_set), (* pad="2" *) .p2(miso));

  (* address="core.addr_pulldown[0]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R2 ((* pad="1" *) .p1(addr[0]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[1]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R3 ((* pad="1" *) .p1(addr[1]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[2]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R4 ((* pad="1" *) .p1(addr[2]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[3]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R5 ((* pad="1" *) .p1(addr[3]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[4]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R6 ((* pad="1" *) .p1(addr[4]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[5]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R7 ((* pad="1" *) .p1(addr[5]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[6]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R8 ((* pad="1" *) .p1(addr[6]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[7]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R9 ((* pad="1" *) .p1(addr[7]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[8]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R10 ((* pad="1" *) .p1(addr[8]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[9]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R11 ((* pad="1" *) .p1(addr[9]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[10]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R12 ((* pad="1" *) .p1(addr[10]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[11]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R13 ((* pad="1" *) .p1(addr[11]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[12]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R14 ((* pad="1" *) .p1(addr[12]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[13]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R15 ((* pad="1" *) .p1(addr[13]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[14]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R16 ((* pad="1" *) .p1(addr[14]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[15]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R17 ((* pad="1" *) .p1(addr[15]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[16]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R18 ((* pad="1" *) .p1(addr[16]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[17]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R19 ((* pad="1" *) .p1(addr[17]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[18]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R20 ((* pad="1" *) .p1(addr[18]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[19]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R21 ((* pad="1" *) .p1(addr[19]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[20]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R22 ((* pad="1" *) .p1(addr[20]), (* pad="2" *) .p2(gnd));

  (* address="core.addr_pulldown[21]", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R23 ((* pad="1" *) .p1(addr[21]), (* pad="2" *) .p2(gnd));

  (* address="clock.clk_fast_sel_pulldown", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R24 ((* pad="1" *) .p1(clk_fast_sel), (* pad="2" *) .p2(gnd));

  (* address="clock.clk_step_resistor", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R25 ((* pad="1" *) .p1(clk_step), (* pad="2" *) .p2(clk_2x));

  (* address="core.cs_flash_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R26 ((* pad="1" *) .p1(cs_flash_n), (* pad="2" *) .p2(vcc));

  (* address="core.cs_sram_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R27 ((* pad="1" *) .p1(cs_sram_n), (* pad="2" *) .p2(vcc));

  (* address="core.cs_uart_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R28 ((* pad="1" *) .p1(cs_uart_n), (* pad="2" *) .p2(vcc));

  (* address="core.miso_pulldown", mpn="RC0402FR-0747KL", manufacturer="YAGEO", lcsc="C93943", package="0402", value="47kΩ ±1% 62.5mW 50V" *)
  R R29 ((* pad="1" *) .p1(miso), (* pad="2" *) .p2(gnd));

  (* address="clock.mr_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R30 ((* pad="1" *) .p1(mr_n), (* pad="2" *) .p2(vcc));

  (* address="core.nor_oe_pulldown", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R31 ((* pad="1" *) .p1(nor_oe_n), (* pad="2" *) .p2(gnd));

  (* address="core.nor_ry_by_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R32 ((* pad="1" *) .p1(nor_ry_by_n), (* pad="2" *) .p2(vcc));

  (* address="core.nor_we_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R33 ((* pad="1" *) .p1(nor_we_n), (* pad="2" *) .p2(vcc));

  (* address="clock.prog_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R34 ((* pad="1" *) .p1(prog_n), (* pad="2" *) .p2(vcc));

  (* address="clock.sck_pulldown", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R35 ((* pad="1" *) .p1(sck), (* pad="2" *) .p2(gnd));

  (* address="core.status_led_resistor[0]", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R36 ((* pad="1" *) .p1(led[0]), (* pad="2" *) .p2(anode));

  (* address="core.status_led_resistor[1]", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R37 ((* pad="1" *) .p1(led[1]), (* pad="2" *) .p2(core_anode));

  (* address="core.status_led_resistor[2]", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R38 ((* pad="1" *) .p1(spare[0]), (* pad="2" *) .p2(core_anode_1));

  (* address="core.status_led_resistor[3]", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R39 ((* pad="1" *) .p1(spare[1]), (* pad="2" *) .p2(core_anode_2));

  (* address="core.status_led_resistor[4]", mpn="RC-02K102JT", manufacturer="FH", lcsc="C140196", package="0402", value="1kΩ ±5% 62.5mW 50V" *)
  R R40 ((* pad="1" *) .p1(spare[2]), (* pad="2" *) .p2(core_anode_3));

  (* address="core.sync_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R41 ((* pad="1" *) .p1(sync), (* pad="2" *) .p2(vcc));

  (* address="core.wp_acc_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R42 ((* pad="1" *) .p1(nWP), (* pad="2" *) .p2(vcc));

  (* address="peripherals.flash_hold_pullup.res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R43 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(n_7));

  (* address="peripherals.flash_wp_pullup.res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R44 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(n_3));

  (* address="peripherals.gpio_pullups[0].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R45 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(ps2_clk));

  (* address="peripherals.gpio_pullups[1].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R46 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(ps2_data));

  (* address="peripherals.gpio_pullups[2].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R47 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nGPIO2_CDB));

  (* address="peripherals.gpio_pullups[3].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R48 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nGPIO3_RIB));

  (* address="peripherals.gpio_pullups[4].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R49 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nGPIO4_DSRA));

  (* address="peripherals.gpio_pullups[5].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R50 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nGPIO5_DTRA));

  (* address="peripherals.gpio_pullups[6].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R51 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nGPIO6_CDA));

  (* address="peripherals.gpio_pullups[7].res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R52 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nGPIO7_RIA));

  (* address="peripherals.sram_hold_pullup.res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R53 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(peripherals_7_1));

  (* address="peripherals.sram_sio2_pullup.res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R54 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(peripherals_3));

  (* address="peripherals.uart_irq_pullup", mpn="RC0402FR-071KL", manufacturer="YAGEO", lcsc="C106235", package="0402", value="1kΩ ±1% 62.5mW 50V" *)
  R R55 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nIRQ));

  (* address="programmer.data_oe_pullup", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R56 ((* pad="1" *) .p1(vcc), (* pad="2" *) .p2(nOE));

  (* address="programmer.latch_pulldown", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R57 ((* pad="1" *) .p1(STCP), (* pad="2" *) .p2(gnd));

  (* address="ps2_video.luma_resistor", mpn="CR0402FF2400G", manufacturer="LIZ Elec", lcsc="C100326", package="0402", value="240Ω ±1% 62.5mW 50V" *)
  R R58 ((* pad="1" *) .p1(luma_buf), (* pad="2" *) .p2(video_out));

  (* address="ps2_video.sync_resistor", mpn="CR0402FF5600G", manufacturer="LIZ Elec", lcsc="C100477", package="0402", value="560Ω ±1% 62.5mW 50V" *)
  R R59 ((* pad="1" *) .p1(sync_buf), (* pad="2" *) .p2(video_out));

  (* address="usb_power.cc1_rd.res", mpn="0402WGF5101TCE", manufacturer="UNI-ROYAL", lcsc="C25905", package="0402", value="5.1kΩ ±1% 62.5mW 50V" *)
  R R60 ((* pad="1" *) .p1(A5), (* pad="2" *) .p2(gnd));

  (* address="usb_power.cc2_rd.res", mpn="0402WGF5101TCE", manufacturer="UNI-ROYAL", lcsc="C25905", package="0402", value="5.1kΩ ±1% 62.5mW 50V" *)
  R R61 ((* pad="1" *) .p1(B5), (* pad="2" *) .p2(gnd));

  (* address="usb_power.cts_pulldown.res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R62 ((* pad="1" *) .p1(n_19), (* pad="2" *) .p2(gnd));

  (* address="usb_power.ref_res.res", mpn="AC0402FR-0712KL", manufacturer="YAGEO", lcsc="C144798", package="0402", value="12kΩ ±1% 62.5mW 50V" *)
  R R63 ((* pad="1" *) .p1(REF), (* pad="2" *) .p2(gnd));

  (* address="usb_power.reset_pullup.res", mpn="RT0402DRE0710KL", manufacturer="YAGEO", lcsc="C326912", package="0402", value="10kΩ ±0.5% 62.5mW 50V" *)
  R R64 ((* pad="1" *) .p1(nRESET), (* pad="2" *) .p2(vcc));

  (* address="clock.clk_switch", mpn="SDA01H0SBR", manufacturer="C&K", lcsc="C221943", package="SMD" *)
  SDA01H0SBR SW1 (
    (* pad="1" *) .A1        (vcc),
    (* pad="2" *) .A2        (clk_fast_sel)
  );

  (* address="clock.clk_divider", mpn="SN74LVC2G80DCTR", manufacturer="Texas Instruments", lcsc="C2677743", package="SSOP-8" *)
  SN74LVC2G80DCTR U1 (
    (* pad="1" *) .P1CLK     (clk_2x),
    (* pad="2" *) .P1D       (clk_div),
    (* pad="3" *) .n2Q       (addr_oe_n),
    (* pad="4" *) .GND       (gnd),
    (* pad="5" *) .P2CLK     (P2CLK),
    (* pad="6" *) .P2D       (reset_n),
    (* pad="7" *) .n1Q       (clk_div),
    (* pad="8" *) .VCC       (vcc)
  );

  (* address="clock.clk_mux", mpn="74LVC1G157GV,125", manufacturer="Nexperia", lcsc="C503437", package="TSOP-6-1.5mm" *)
  n_74LVC1G157GV_125 U2 (
    (* pad="1" *) .I1        (clk_2x),
    (* pad="2" *) .GND       (gnd),
    (* pad="3" *) .I0        (clk_div),
    (* pad="4" *) .Y         (P2CLK),
    (* pad="5" *) .VCC       (vcc),
    (* pad="6" *) .S         (clk_fast_sel)
  );

  (* address="core.nor[0]", mpn="SST39VF6401B-70-4I-EKE", manufacturer="Microchip Tech", lcsc="C36836", package="TSOP-48-18.4mm" *)
  SST39VF6401B_70_4I_EKE U3 (
    (* pad="1" *) .A15       (addr[12]),
    (* pad="2" *) .A14       (addr[5]),
    (* pad="3" *) .A13       (addr[8]),
    (* pad="4" *) .A12       (addr[1]),
    (* pad="5" *) .A11       (addr[18]),
    (* pad="6" *) .A10       (addr[16]),
    (* pad="7" *) .A9        (addr[0]),
    (* pad="8" *) .A8        (addr[20]),
    (* pad="9" *) .A19       (addr[15]),
    (* pad="10" *) .A20       (addr[7]),
    (* pad="11" *) .nWE       (nor_we_n),
    (* pad="12" *) .nRST      (vcc),
    (* pad="13" *) .A21       (addr[11]),
    (* pad="14" *) .nWP       (nWP),
    (* pad="15" *) .NC_15     (nor_ry_by_n),
    (* pad="16" *) .A18       (addr[3]),
    (* pad="17" *) .A17       (addr[19]),
    (* pad="18" *) .A7        (addr[13]),
    (* pad="19" *) .A6        (addr[17]),
    (* pad="20" *) .A5        (addr[9]),
    (* pad="21" *) .A4        (addr[4]),
    (* pad="22" *) .A3        (addr[21]),
    (* pad="23" *) .A2        (addr[14]),
    (* pad="24" *) .A1        (addr[6]),
    (* pad="25" *) .A0        (addr[10]),
    (* pad="26" *) .nCE       (gnd),
    (* pad="27" *) .VSS_27    (gnd),
    (* pad="28" *) .nOE       (nor_oe_n),
    (* pad="29" *) .DQ0       (data[0]),
    (* pad="30" *) .DQ8       (data[8]),
    (* pad="31" *) .DQ1       (data[1]),
    (* pad="32" *) .DQ9       (data[9]),
    (* pad="33" *) .DQ2       (data[2]),
    (* pad="34" *) .DQ10      (data[10]),
    (* pad="35" *) .DQ3       (data[3]),
    (* pad="36" *) .DQ11      (data[11]),
    (* pad="37" *) .VDD       (vcc),
    (* pad="38" *) .DQ4       (data[4]),
    (* pad="39" *) .DQ12      (data[12]),
    (* pad="40" *) .DQ5       (data[5]),
    (* pad="41" *) .DQ13      (data[13]),
    (* pad="42" *) .DQ6       (data[6]),
    (* pad="43" *) .DQ14      (data[14]),
    (* pad="44" *) .DQ7       (data[7]),
    (* pad="45" *) .DQ15      (data[15]),
    (* pad="46" *) .VSS_46    (gnd),
    (* pad="47" *) .NC_47     (vcc),
    (* pad="48" *) .A16       (addr[2])
  );

  (* address="core.nor[1]", mpn="SST39VF6401B-70-4I-EKE", manufacturer="Microchip Tech", lcsc="C36836", package="TSOP-48-18.4mm" *)
  SST39VF6401B_70_4I_EKE U4 (
    (* pad="1" *) .A15       (addr[1]),
    (* pad="2" *) .A14       (addr[8]),
    (* pad="3" *) .A13       (addr[5]),
    (* pad="4" *) .A12       (addr[12]),
    (* pad="5" *) .A11       (addr[2]),
    (* pad="6" *) .A10       (addr[10]),
    (* pad="7" *) .A9        (addr[6]),
    (* pad="8" *) .A8        (addr[14]),
    (* pad="9" *) .A19       (addr[21]),
    (* pad="10" *) .A20       (addr[4]),
    (* pad="11" *) .nWE       (nor_we_n),
    (* pad="12" *) .nRST      (vcc),
    (* pad="13" *) .A21       (addr[9]),
    (* pad="14" *) .nWP       (nWP),
    (* pad="15" *) .NC_15     (nor_ry_by_n),
    (* pad="16" *) .A18       (addr[17]),
    (* pad="17" *) .A17       (addr[13]),
    (* pad="18" *) .A7        (addr[19]),
    (* pad="19" *) .A6        (addr[3]),
    (* pad="20" *) .A5        (addr[11]),
    (* pad="21" *) .A4        (addr[7]),
    (* pad="22" *) .A3        (addr[15]),
    (* pad="23" *) .A2        (addr[20]),
    (* pad="24" *) .A1        (addr[0]),
    (* pad="25" *) .A0        (addr[16]),
    (* pad="26" *) .nCE       (gnd),
    (* pad="27" *) .VSS_27    (gnd),
    (* pad="28" *) .nOE       (nor_oe_n),
    (* pad="29" *) .DQ0       (data[16]),
    (* pad="30" *) .DQ8       (data[24]),
    (* pad="31" *) .DQ1       (data[17]),
    (* pad="32" *) .DQ9       (data[25]),
    (* pad="33" *) .DQ2       (data[18]),
    (* pad="34" *) .DQ10      (data[26]),
    (* pad="35" *) .DQ3       (data[19]),
    (* pad="36" *) .DQ11      (data[27]),
    (* pad="37" *) .VDD       (vcc),
    (* pad="38" *) .DQ4       (data[20]),
    (* pad="39" *) .DQ12      (data[28]),
    (* pad="40" *) .DQ5       (data[21]),
    (* pad="41" *) .DQ13      (data[29]),
    (* pad="42" *) .DQ6       (data[22]),
    (* pad="43" *) .DQ14      (data[30]),
    (* pad="44" *) .DQ7       (data[23]),
    (* pad="45" *) .DQ15      (data[31]),
    (* pad="46" *) .VSS_46    (gnd),
    (* pad="47" *) .NC_47     (vcc),
    (* pad="48" *) .A16       (addr[18])
  );

  (* address="core.reg[0]", mpn="SN74LVC16374ADGGR", manufacturer="Texas Instruments", lcsc="C7665", package="TSSOP-48-6.1mm" *)
  SN74LVC16374ADGGR U5 (
    (* pad="1" *) .n1OE      (addr_oe_n),
    (* pad="2" *) .P1Q1      (addr[0]),
    (* pad="3" *) .P1Q2      (addr[20]),
    (* pad="4" *) .GND_4     (gnd),
    (* pad="5" *) .P1Q3      (addr[15]),
    (* pad="6" *) .P1Q4      (addr[7]),
    (* pad="7" *) .VCC_7     (vcc),
    (* pad="8" *) .P1Q5      (addr[11]),
    (* pad="9" *) .P1Q6      (addr[3]),
    (* pad="10" *) .GND_10    (gnd),
    (* pad="11" *) .P1Q7      (addr[19]),
    (* pad="12" *) .P1Q8      (addr[13]),
    (* pad="13" *) .P2Q1      (addr[17]),
    (* pad="14" *) .P2Q2      (addr[9]),
    (* pad="15" *) .GND_15    (gnd),
    (* pad="16" *) .P2Q3      (addr[4]),
    (* pad="17" *) .P2Q4      (addr[21]),
    (* pad="18" *) .VCC_18    (vcc),
    (* pad="19" *) .P2Q5      (addr[14]),
    (* pad="20" *) .P2Q6      (addr[6]),
    (* pad="21" *) .GND_21    (gnd),
    (* pad="22" *) .P2Q7      (addr[10]),
    (* pad="23" *) .P2Q8      (addr[2]),
    (* pad="24" *) .n2OE      (addr_oe_n),
    (* pad="25" *) .P2CLK     (P2CLK),
    (* pad="26" *) .P2D8      (data[15]),
    (* pad="27" *) .P2D7      (data[7]),
    (* pad="28" *) .GND_28    (gnd),
    (* pad="29" *) .P2D6      (data[14]),
    (* pad="30" *) .P2D5      (data[6]),
    (* pad="31" *) .VCC_31    (vcc),
    (* pad="32" *) .P2D4      (data[13]),
    (* pad="33" *) .P2D3      (data[5]),
    (* pad="34" *) .GND_34    (gnd),
    (* pad="35" *) .P2D2      (data[12]),
    (* pad="36" *) .P2D1      (data[4]),
    (* pad="37" *) .P1D8      (data[11]),
    (* pad="38" *) .P1D7      (data[3]),
    (* pad="39" *) .GND_39    (gnd),
    (* pad="40" *) .P1D6      (data[10]),
    (* pad="41" *) .P1D5      (data[2]),
    (* pad="42" *) .VCC_42    (vcc),
    (* pad="43" *) .P1D4      (data[9]),
    (* pad="44" *) .P1D3      (data[1]),
    (* pad="45" *) .GND_45    (gnd),
    (* pad="46" *) .P1D2      (data[8]),
    (* pad="47" *) .P1D1      (data[0]),
    (* pad="48" *) .P1CLK     (P2CLK)
  );

  (* address="core.reg[1]", mpn="SN74LVC16374ADGGR", manufacturer="Texas Instruments", lcsc="C7665", package="TSSOP-48-6.1mm" *)
  SN74LVC16374ADGGR U6 (
    (* pad="1" *) .n1OE      (addr_oe_n),
    (* pad="2" *) .P1Q1      (addr[16]),
    (* pad="3" *) .P1Q2      (addr[18]),
    (* pad="4" *) .GND_4     (gnd),
    (* pad="5" *) .P1Q3      (addr[1]),
    (* pad="6" *) .P1Q4      (addr[8]),
    (* pad="7" *) .VCC_7     (vcc),
    (* pad="8" *) .P1Q5      (addr[5]),
    (* pad="9" *) .P1Q6      (addr[12]),
    (* pad="10" *) .GND_10    (gnd),
    (* pad="11" *) .P1Q7      (led[0]),
    (* pad="12" *) .P1Q8      (led[1]),
    (* pad="13" *) .P2Q1      (mosi),
    (* pad="14" *) .P2Q2      (cs_flash_n),
    (* pad="15" *) .GND_15    (gnd),
    (* pad="16" *) .P2Q3      (cs_sram_n),
    (* pad="17" *) .P2Q4      (cs_uart_n),
    (* pad="18" *) .VCC_18    (vcc),
    (* pad="19" *) .P2Q5      (sync),
    (* pad="20" *) .P2Q6      (spare[0]),
    (* pad="21" *) .GND_21    (gnd),
    (* pad="22" *) .P2Q7      (spare[1]),
    (* pad="23" *) .P2Q8      (spare[2]),
    (* pad="24" *) .n2OE      (ctl_oe_n),
    (* pad="25" *) .P2CLK     (P2CLK),
    (* pad="26" *) .P2D8      (data[31]),
    (* pad="27" *) .P2D7      (data[23]),
    (* pad="28" *) .GND_28    (gnd),
    (* pad="29" *) .P2D6      (data[30]),
    (* pad="30" *) .P2D5      (data[22]),
    (* pad="31" *) .VCC_31    (vcc),
    (* pad="32" *) .P2D4      (data[29]),
    (* pad="33" *) .P2D3      (data[21]),
    (* pad="34" *) .GND_34    (gnd),
    (* pad="35" *) .P2D2      (data[28]),
    (* pad="36" *) .P2D1      (data[20]),
    (* pad="37" *) .P1D8      (data[27]),
    (* pad="38" *) .P1D7      (data[19]),
    (* pad="39" *) .GND_39    (gnd),
    (* pad="40" *) .P1D6      (data[26]),
    (* pad="41" *) .P1D5      (data[18]),
    (* pad="42" *) .VCC_42    (vcc),
    (* pad="43" *) .P1D4      (data[25]),
    (* pad="44" *) .P1D3      (data[17]),
    (* pad="45" *) .GND_45    (gnd),
    (* pad="46" *) .P1D2      (data[24]),
    (* pad="47" *) .P1D1      (miso),
    (* pad="48" *) .P1CLK     (P2CLK)
  );

  (* address="clock.reg_enable", mpn="SN74LVC1G00DBVR", manufacturer="Texas Instruments", lcsc="C7826", package="SOT-23-5" *)
  SN74LVC1G00DBVR U7 (
    (* pad="1" *) .A         (prog_n),
    (* pad="2" *) .B         (reset_n),
    (* pad="3" *) .GND       (gnd),
    (* pad="4" *) .Y         (ctl_oe_n),
    (* pad="5" *) .VCC       (vcc)
  );

  (* address="clock.sck_driver", mpn="SN74LVC1G240DBVR", manufacturer="Texas Instruments", lcsc="C7837", package="SOT-23-5" *)
  SN74LVC1G240DBVR U8 (
    (* pad="1" *) .nOE       (ctl_oe_n),
    (* pad="2" *) .A         (P2CLK),
    (* pad="3" *) .GND       (gnd),
    (* pad="4" *) .Y         (sck),
    (* pad="5" *) .VCC       (vcc)
  );

  (* address="clock.supervisor", mpn="APX811-29UG-7", manufacturer="Diodes Incorporated", lcsc="C110471", package="SOT-143" *)
  APX811_29UG_7 U9 (
    (* pad="1" *) .GND       (gnd),
    (* pad="2" *) .nRESET    (reset_n),
    (* pad="3" *) .nMR       (mr_n),
    (* pad="4" *) .VCC       (vcc)
  );

  (* address="peripherals.flash", mpn="W25Q128JVSIQ", manufacturer="Winbond Elec", lcsc="C97521", package="SOIC-8-208mil" *)
  W25Q128JVSIQ U10 (
    (* pad="1" *) .nCS       (cs_flash_n),
    (* pad="2" *) .DO        (miso),
    (* pad="3" *) .IO2       (n_3),
    (* pad="4" *) .GND       (gnd),
    (* pad="5" *) .DI        (mosi),
    (* pad="6" *) .CLK       (sck),
    (* pad="7" *) .IO3       (n_7),
    (* pad="8" *) .VCC       (vcc)
  );

  (* address="peripherals.rs232", mpn="MAX3232CSE+T", manufacturer="Analog Devices Inc./Maxim Integrated", lcsc="C7258", package="SOIC-16" *)
  MAX3232CSE_T U11 (
    (* pad="1" *) .C1pos     (power),
    (* pad="2" *) .Vpos      (pump_caps_2__power_power),
    (* pad="3" *) .C1neg     (lv),
    (* pad="4" *) .C2pos     (pump_caps_1__power_power),
    (* pad="5" *) .C2neg     (pump_caps_1__power_lv),
    (* pad="6" *) .Vneg      (pump_caps_3__power_lv),
    (* pad="7" *) .T2OUT     (peripherals_7),
    (* pad="8" *) .R2IN      (n_8),
    (* pad="9" *) .R2OUT     (R2OUT),
    (* pad="10" *) .T2IN      (T2IN),
    (* pad="11" *) .T1IN      (T1IN),
    (* pad="12" *) .R1OUT     (R1OUT),
    (* pad="13" *) .R1IN      (R1IN),
    (* pad="14" *) .T1OUT     (T1OUT),
    (* pad="15" *) .GND       (gnd),
    (* pad="16" *) .VCC       (vcc)
  );

  (* address="peripherals.sram", mpn="23LC1024-I/SN", manufacturer="Microchip Tech", lcsc="C48388", package="SOP-8" *)
  n_23LC1024_I_SN U12 (
    (* pad="1" *) .nCS       (cs_sram_n),
    (* pad="2" *) .SO_SIO1   (miso),
    (* pad="3" *) .SIO2      (peripherals_3),
    (* pad="4" *) .VSS       (gnd),
    (* pad="5" *) .SI_SIO0   (mosi),
    (* pad="6" *) .SCK       (sck),
    (* pad="7" *) .HOLDh_SIO3(peripherals_7_1),
    (* pad="8" *) .VCC       (vcc)
  );

  (* address="peripherals.uart", mpn="SC16IS762IPW,128", manufacturer="NXP Semicon", lcsc="C729142", package="TSSOP-28" *)
  SC16IS762IPW_128 U13 (
    (* pad="1" *) .nRTSA     (nRTSA),
    (* pad="2" *) .nCTSA     (gnd),
    (* pad="3" *) .TXA       (console_tx),
    (* pad="4" *) .RXA       (console_rx),
    (* pad="5" *) .nRESET    (reset_n),
    (* pad="6" *) .XTAL1     (clk_2x),
    (* pad="7" *) .XTAL2     (peripherals_uart_7),
    (* pad="8" *) .VDD       (vcc),
    (* pad="9" *) .nI2C_SPI  (gnd),
    (* pad="10" *) .nA0_CS    (cs_uart_n),
    (* pad="11" *) .A1_SI     (mosi),
    (* pad="12" *) .n_c_SO    (miso),
    (* pad="13" *) .SCL_SCLK  (sck),
    (* pad="14" *) .SDA_VSS   (gnd),
    (* pad="15" *) .nIRQ      (nIRQ),
    (* pad="16" *) .nCTSB     (R2OUT),
    (* pad="17" *) .nRTSB     (T2IN),
    (* pad="18" *) .nGPIO0_DSRB(ps2_clk),
    (* pad="19" *) .nGPIO1_DTRB(ps2_data),
    (* pad="20" *) .nGPIO2_CDB(nGPIO2_CDB),
    (* pad="21" *) .nGPIO3_RIB(nGPIO3_RIB),
    (* pad="22" *) .VSS       (gnd),
    (* pad="23" *) .TXB       (T1IN),
    (* pad="24" *) .RXB       (R1OUT),
    (* pad="25" *) .nGPIO4_DSRA(nGPIO4_DSRA),
    (* pad="26" *) .nGPIO5_DTRA(nGPIO5_DTRA),
    (* pad="27" *) .nGPIO6_CDA(nGPIO6_CDA),
    (* pad="28" *) .nGPIO7_RIA(nGPIO7_RIA)
  );

  (* address="programmer.sr_write[0]", mpn="74HC595D,118", manufacturer="Nexperia", lcsc="C5947", package="SOIC-16" *)
  n_74HC595D_118 U14 (
    (* pad="1" *) .Q1        (data[1]),
    (* pad="2" *) .Q2        (data[9]),
    (* pad="3" *) .Q3        (data[2]),
    (* pad="4" *) .Q4        (data[10]),
    (* pad="5" *) .Q5        (data[3]),
    (* pad="6" *) .Q6        (data[11]),
    (* pad="7" *) .Q7        (data[4]),
    (* pad="8" *) .GND       (gnd),
    (* pad="9" *) .Q7S       (DS),
    (* pad="10" *) .nMR       (vcc),
    (* pad="11" *) .SHCP      (sck),
    (* pad="12" *) .STCP      (STCP),
    (* pad="13" *) .nOE       (nOE),
    (* pad="14" *) .DS        (mosi),
    (* pad="15" *) .Q0        (data[0]),
    (* pad="16" *) .VCC       (vcc)
  );

  (* address="programmer.sr_write[1]", mpn="74HC595D,118", manufacturer="Nexperia", lcsc="C5947", package="SOIC-16" *)
  n_74HC595D_118 U15 (
    (* pad="1" *) .Q1        (data[12]),
    (* pad="2" *) .Q2        (data[5]),
    (* pad="3" *) .Q3        (data[13]),
    (* pad="4" *) .Q4        (data[6]),
    (* pad="5" *) .Q5        (data[14]),
    (* pad="6" *) .Q6        (data[7]),
    (* pad="7" *) .Q7        (data[15]),
    (* pad="8" *) .GND       (gnd),
    (* pad="9" *) .Q7S       (programmer_DS),
    (* pad="10" *) .nMR       (vcc),
    (* pad="11" *) .SHCP      (sck),
    (* pad="12" *) .STCP      (STCP),
    (* pad="13" *) .nOE       (nOE),
    (* pad="14" *) .DS        (DS),
    (* pad="15" *) .Q0        (data[8]),
    (* pad="16" *) .VCC       (vcc)
  );

  (* address="programmer.sr_write[2]", mpn="74HC595D,118", manufacturer="Nexperia", lcsc="C5947", package="SOIC-16" *)
  n_74HC595D_118 U16 (
    (* pad="1" *) .Q1        (data[30]),
    (* pad="2" *) .Q2        (data[22]),
    (* pad="3" *) .Q3        (data[29]),
    (* pad="4" *) .Q4        (data[21]),
    (* pad="5" *) .Q5        (data[28]),
    (* pad="6" *) .Q6        (data[20]),
    (* pad="7" *) .Q7        (data[27]),
    (* pad="8" *) .GND       (gnd),
    (* pad="9" *) .Q7S       (programmer_DS_1),
    (* pad="10" *) .nMR       (vcc),
    (* pad="11" *) .SHCP      (sck),
    (* pad="12" *) .STCP      (STCP),
    (* pad="13" *) .nOE       (nOE),
    (* pad="14" *) .DS        (programmer_DS),
    (* pad="15" *) .Q0        (data[31]),
    (* pad="16" *) .VCC       (vcc)
  );

  (* address="programmer.sr_write[3]", mpn="74HC595D,118", manufacturer="Nexperia", lcsc="C5947", package="SOIC-16" *)
  n_74HC595D_118 U17 (
    (* pad="1" *) .Q1        (data[19]),
    (* pad="2" *) .Q2        (data[26]),
    (* pad="3" *) .Q3        (data[18]),
    (* pad="4" *) .Q4        (data[25]),
    (* pad="5" *) .Q5        (data[17]),
    (* pad="6" *) .Q6        (data[24]),
    (* pad="7" *) .Q7        (data[16]),
    (* pad="8" *) .GND       (gnd),
    (* pad="9" *) .Q7S       (Q7S),
    (* pad="10" *) .nMR       (vcc),
    (* pad="11" *) .SHCP      (sck),
    (* pad="12" *) .STCP      (STCP),
    (* pad="13" *) .nOE       (nOE),
    (* pad="14" *) .DS        (programmer_DS_1),
    (* pad="15" *) .Q0        (data[23]),
    (* pad="16" *) .VCC       (vcc)
  );

  (* address="ps2_video.video_buffer", mpn="SN74LVC2G34DBVR", manufacturer="Texas Instruments", lcsc="C347589", package="SOT-23-6" *)
  SN74LVC2G34DBVR U18 (
    (* pad="1" *) .P1A       (miso),
    (* pad="2" *) .GND       (gnd),
    (* pad="3" *) .P2A       (sync),
    (* pad="4" *) .P2Y       (sync_buf),
    (* pad="5" *) .VCC       (vcc),
    (* pad="6" *) .P1Y       (luma_buf)
  );

  (* address="usb_power.ft", mpn="FT2232HL-REEL", manufacturer="FTDI", lcsc="C27882", package="LQFP-64(10x10)" *)
  FT2232HL_REEL U19 (
    (* pad="1" *) .GND_1     (gnd),
    (* pad="2" *) .OSCI      (xtal_load_i_power_power),
    (* pad="3" *) .OSCO      (xtal_load_o_power_power),
    (* pad="4" *) .VPHY      (cap_power_power_1),
    (* pad="5" *) .GND_5     (gnd),
    (* pad="6" *) .REF       (REF),
    (* pad="7" *) .DM        (usb_dm),
    (* pad="8" *) .DP        (usb_dp),
    (* pad="9" *) .VPLL      (cap_power_power_2),
    (* pad="10" *) .AGND      (gnd),
    (* pad="11" *) .GND_11    (gnd),
    (* pad="12" *) .VCORE_12  (cap_power_power),
    (* pad="13" *) .TEST      (gnd),
    (* pad="14" *) .nRESET    (nRESET),
    (* pad="15" *) .GND_15    (gnd),
    (* pad="16" *) .ADBUS0    (console_rx),
    (* pad="17" *) .ADBUS1    (console_tx),
    (* pad="18" *) .ADBUS2    (n_18),
    (* pad="19" *) .ADBUS3    (n_19),
    (* pad="20" *) .VCCIO_20  (vcc),
    (* pad="21" *) .ADBUS4    (n_21),
    (* pad="22" *) .ADBUS5    (n_22),
    (* pad="23" *) .ADBUS6    (n_23),
    (* pad="24" *) .ADBUS7    (n_24),
    (* pad="25" *) .GND_25    (gnd),
    (* pad="26" *) .ACBUS0    (n_26),
    (* pad="27" *) .ACBUS1    (n_27),
    (* pad="28" *) .ACBUS2    (n_28),
    (* pad="29" *) .ACBUS3    (n_29),
    (* pad="30" *) .ACBUS4    (n_30),
    (* pad="31" *) .VCCIO_31  (vcc),
    (* pad="32" *) .ACBUS5    (n_32),
    (* pad="33" *) .ACBUS6    (n_33),
    (* pad="34" *) .ACBUS7    (n_34),
    (* pad="35" *) .GND_35    (gnd),
    (* pad="36" *) .nSUSPEND  (nSUSPEND),
    (* pad="37" *) .VCORE_37  (cap_power_power),
    (* pad="38" *) .BDBUS0    (sck),
    (* pad="39" *) .BDBUS1    (mosi),
    (* pad="40" *) .BDBUS2    (miso),
    (* pad="41" *) .BDBUS3    (cs_flash_n),
    (* pad="42" *) .VCCIO_42  (vcc),
    (* pad="43" *) .BDBUS4    (prog_n),
    (* pad="44" *) .BDBUS5    (STCP),
    (* pad="45" *) .BDBUS6    (nOE),
    (* pad="46" *) .BDBUS7    (nor_we_n),
    (* pad="47" *) .GND_47    (gnd),
    (* pad="48" *) .BCBUS0    (nor_oe_n),
    (* pad="49" *) .VREGOUT   (cap_power_power),
    (* pad="50" *) .VREGIN    (vcc),
    (* pad="51" *) .GND_51    (gnd),
    (* pad="52" *) .BCBUS1    (clk_step),
    (* pad="53" *) .BCBUS2    (a21_set),
    (* pad="54" *) .BCBUS3    (nor_ry_by_n),
    (* pad="55" *) .BCBUS4    (mr_n),
    (* pad="56" *) .VCCIO_56  (vcc),
    (* pad="57" *) .BCBUS5    (cs_sram_n),
    (* pad="58" *) .BCBUS6    (n_58),
    (* pad="59" *) .BCBUS7    (n_59),
    (* pad="60" *) .nPWREN    (nPWREN),
    (* pad="61" *) .EEDATA    (EEDATA),
    (* pad="62" *) .EECLK     (EECLK),
    (* pad="63" *) .EECS      (EECS),
    (* pad="64" *) .VCORE_64  (cap_power_power)
  );

  (* address="usb_power.ldo", mpn="AP2112K-3.3TRG1", manufacturer="Diodes Incorporated", lcsc="C51118", package="SOT-25-5" *)
  AP2112K_3_3TRG1 U20 (
    (* pad="1" *) .VIN       (decoupling_1__power_vcc),
    (* pad="2" *) .GND       (gnd),
    (* pad="3" *) .EN        (decoupling_1__power_vcc),
    (* pad="4" *) .NC        (NC),
    (* pad="5" *) .VOUT      (vcc)
  );

  (* address="usb_power.usb_c", mpn="TYPE-C-31-M-12", manufacturer="Korean Hroparts Elec", lcsc="C165948", package="SMD" *)
  TYPE_C_31_M_12 USBC1 (
    (* pad="1" *) .EH_1      (gnd),
    (* pad="2" *) .EH_2      (gnd),
    (* pad="3" *) .EH_3      (gnd),
    (* pad="4" *) .EH_4      (gnd),
    (* pad="A5" *) .CC1       (A5),
    (* pad="A6" *) .DP1       (usb_dp),
    (* pad="A7" *) .DN1       (usb_dm),
    (* pad="A8" *) .SBU1      (A8),
    (* pad="B5" *) .CC2       (B5),
    (* pad="B6" *) .DP2       (usb_dp),
    (* pad="B7" *) .DN2       (usb_dm),
    (* pad="B8" *) .SBU2      (B8),
    (* pad="A4B9" *) .VBUS_A4B9 (vbus_raw),
    (* pad="B4A9" *) .VBUS_B4A9 (vbus_raw),
    (* pad="A1B12" *) .GND_A1B12 (gnd),
    (* pad="B1A12" *) .GND_B1A12 (gnd)
  );

  (* address="usb_power.crystal", mpn="X322512MSB4SI", manufacturer="YXC Crystal Oscillators", lcsc="C9002", package="SMD3225-4P" *)
  X322512MSB4SI X1 (
    (* pad="1" *) .pad_1     (xtal_load_i_power_power),
    (* pad="2" *) .pad_2     (gnd),
    (* pad="3" *) .pad_3     (xtal_load_o_power_power),
    (* pad="4" *) .pad_4     (gnd)
  );
endmodule
