`timescale 1ns/1ps
// The board's passives: two pads, p1 (pad 1) and p2 (pad 2), and a mounting
// hole (p1). Their values and part numbers are attributes on each instance in
// wee2_top.sv. They do nothing in the simulation: Verilator passes no weak
// drive through a module port, so a pull resistor's effect is a weak assign
// in wee2_top.sv itself, next to the rails (scripts/svboard.py checks that
// each resistor to a rail has one).
/* verilator lint_off UNUSEDSIGNAL */
module R (inout wire p1, inout wire p2); endmodule  // resistor
module C (inout wire p1, inout wire p2); endmodule  // capacitor
module L (inout wire p1, inout wire p2); endmodule  // inductor, ferrite bead
module F (inout wire p1, inout wire p2); endmodule  // fuse
module D (inout wire p1, inout wire p2); endmodule  // diode, LED
module HOLE (inout wire p1); endmodule             // mounting hole
/* verilator lint_on UNUSEDSIGNAL */
