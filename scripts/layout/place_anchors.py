"""Floorplan anchors for the default board (100 x 100 mm, Y up, rear connectors on +y)."""
from fileformats.bindings.python import PCBBossClient

P = [
    # rear-edge connectors, mating faces toward +y (edge at y = +50)
    ("usb_power.usb_c", -36, 44.9, 180),
    ("peripherals.serial_port", -10, 34.5, 180),
    ("ps2_video.ps2_jack", 15, 42.2, 180),
    ("ps2_video.video_jack", 31, 34.3, 180),
    ("mounting_hole[0]", -45, 45, 0), ("mounting_hole[1]", 45, 45, 0),
    ("mounting_hole[2]", -45, -45, 0), ("mounting_hole[3]", 45, -45, 0),
    # core: NORs (address up, data down) over the registers (D up, Q down).
    # 38 mm between NOR and register centres leaves a wide strip for the
    # data bus, the address feedback and the NOR control nets.
    ("core.nor[0]", -9, 6, 180), ("core.nor[1]", 15, 6, 180),
    ("core.reg[0]", -9, -31, 0), ("core.reg[1]", 15, -31, 0),
    # clock / control column along the right edge
    ("core.osc", 44, 18, 0), ("core.clk_divider", 44, 11, 0), ("core.clk_mux", 44, 4, 0),
    ("core.clk_switch", 44, -3, 0), ("core.supervisor", 44, -10, 0),
    ("core.reg_enable", 44, -17, 0), ("core.sck_driver", 44, -23, 0),
    ("core.spare_header", 41, -33, 0),
    # programmer shift registers: data[0..15] left of U3/U5, data[16..31] right of U4/U6,
    # outputs facing the data strip
    ("programmer.sr_write[0]", -27, -3, 270), ("programmer.sr_write[1]", -27, -19, 270),
    ("programmer.sr_write[2]", 33, -3, 90), ("programmer.sr_write[3]", 33, -19, 90),
    # rs232 under the DE-9; SPI peripherals in the lower-left
    ("peripherals.rs232", -24, 26.5, 0), ("peripherals.uart", -41, -14, 0),
    ("peripherals.flash", -43, -31, 0), ("peripherals.sram", -36, -31, 0),
    ("ps2_video.video_buffer", 44, 25, 0),
    # USB / power
    ("usb_power.ft", -40.5, 11, 90), ("usb_power.usb_esd", -36, 38, 0),
    ("usb_power.vbus_fuse", -44, 37, 90), ("usb_power.ldo", -44, 29, 0),
    ("usb_power.crystal", -36.5, 23.5, 0),
]
with PCBBossClient.from_workspace(project=".", target="default") as c:
    r = c.place("poses", poses=[{"component": a, "x_mm": x, "y_mm": y, "rotation_deg": rot, "side": "top"} for a, x, y, rot in P])
    res = r["result"]
    print(res.get("status"), res.get("needs_repair"))
    for i in (res.get("issues") or [])[:10]:
        print(" ", i.get("code"), str(i.get("message"))[:200])
