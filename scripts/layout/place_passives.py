"""Place 2/3-terminal passives next to the IC pin they serve, avoiding overlaps."""
import json, math, re
from fileformats.bindings.python import PCBBossClient

POWER = {"gnd"}
def is_power(n):
    return n in POWER or n == "vcc" or "power" in n

d = json.load(open("/tmp/board_dump.json"))
with PCBBossClient.from_workspace(project=".", target="default") as c:
    # courtyards
    cy = {}
    off = 0
    while True:
        r = c.inspect("query", include=["geometry"], selection={"layers": ["front_courtyard"]},
                      fields=["component", "min_x", "min_y", "max_x", "max_y"], format="table", limit=500, offset=off)
        g = r["result"]["value"]["geometry"]
        for comp, a, b, cc, dd in g["rows"]:
            if comp is None: continue
            o = cy.setdefault(comp, [a, b, cc, dd])
            o[:] = [min(o[0], a), min(o[1], b), max(o[2], cc), max(o[3], dd)]
        if not g.get("has_more"): break
        off = g["next_offset"]

    def box(comp):
        b = d[comp]["bounds"]; r = [b["min_x"], b["min_y"], b["max_x"], b["max_y"]]
        if comp in cy:
            k = cy[comp]; r = [min(r[0], k[0]), min(r[1], k[1]), max(r[2], k[2]), max(r[3], k[3])]
        return r

    big = {k for k, v in d.items() if len(v["pads"]) > 3 or k.startswith(("mounting", "ps2_video.video_jack"))}
    manual = {"usb_power.crystal", "usb_power.usb_esd", "usb_power.vbus_fuse", "usb_power.ldo", "core.clk_switch",
              "core.osc", "core.spare_header"}
    leds = [f"core.status_led[{i}]" for i in range(5)] + [f"core.status_led_resistor[{i}]" for i in range(5)]
    led_poses = []
    for i in range(5):
        led_poses.append({"component": f"core.status_led[{i}]", "x_mm": 26 + 3 * i, "y_mm": -47.2, "rotation_deg": 90, "side": "top"})
        led_poses.append({"component": f"core.status_led_resistor[{i}]", "x_mm": 26 + 3 * i, "y_mm": -44.6, "rotation_deg": 90, "side": "top"})
    c.place("poses", poses=led_poses)
    for lp in led_poses:
        k = lp["component"]; b = d[k]["bounds"]; pl = d[k]["placement"]
        w = b["max_x"] - b["min_x"]; h = b["max_y"] - b["min_y"]
        if (pl["rotation_deg"] in (90, 270)) != True: w, h = h, w
        manual_box = [lp["x_mm"] - w/2 - 0.3, lp["y_mm"] - h/2 - 0.3, lp["x_mm"] + w/2 + 0.3, lp["y_mm"] + h/2 + 0.3]
        cy[k] = manual_box; d[k]["bounds"] = dict(zip(["min_x","min_y","max_x","max_y"], manual_box))
    manual |= set(leds)
    fixed = big | manual
    occ = [box(k) for k in fixed]
    # Keep the core chips' pin rows clear for escape stubs and vias: no passive
    # within PIN_BAND of a pin row (top/bottom edges), SIDE_BAND of the pinless sides.
    CORE = ("core.nor[0]", "core.nor[1]", "core.reg[0]", "core.reg[1]")
    PIN_BAND, SIDE_BAND = 3.0, 1.0
    for k in CORE:
        b = box(k)
        occ.append([b[0] - SIDE_BAND, b[1] - PIN_BAND, b[2] + SIDE_BAND, b[3] + PIN_BAND])
    passives = [k for k in d if k not in fixed]

    def pads_on(net, prefix):
        out = []
        for k in big | manual:
            if k.startswith("mounting"): continue
            for p in d[k]["pads"]:
                if net in (p["nets"] or []) and p["x"] is not None:
                    out.append((0 if k.split(".")[0] == prefix else 1, k, p))
        return sorted(out, key=lambda t: t[0])

    used_pads = set()
    plan = []
    W = 1.0  # 0402 courtyard half-length approx incl margin
    # explicit anchors: (component pin)
    explicit = {}
    for k in passives:
        m = re.match(r"usb_power\.decap_(\w+?)_(\d+)\.cap", k)
        if m: explicit[k] = ("usb_power.ft", m.group(2))
    explicit.update({
        "usb_power.decap_vphy.cap": ("usb_power.ft", "4"), "usb_power.decap_vpll.cap": ("usb_power.ft", "9"),
        "usb_power.decap_ldo_out.cap": ("usb_power.ldo", "5"), "usb_power.decap_vregin.cap": ("usb_power.ft", "50"),
        "usb_power.ldo_in.cap": ("usb_power.ldo", "1"), "usb_power.decap_5v.cap": ("usb_power.ldo", "1"),
        "usb_power.bulk_5v.cap": ("usb_power.vbus_fuse", "2"), "usb_power.bulk_3v3.cap": ("usb_power.ldo", "5"),
        "usb_power.fb_vphy": ("usb_power.ft", "4"), "usb_power.fb_vpll": ("usb_power.ft", "9"),
        "usb_power.bulk_vphy.cap": ("usb_power.ft", "4"), "usb_power.bulk_vpll.cap": ("usb_power.ft", "9"),
        "usb_power.bulk_vcore.cap": ("usb_power.ft", "12"), "usb_power.bulk_vccio.cap": ("usb_power.ft", "31"),
        "usb_power.bulk_vregin.cap": ("usb_power.ft", "49"),
        "usb_power.xtal_load_i": ("usb_power.crystal", "1"), "usb_power.xtal_load_o": ("usb_power.crystal", "3"),
        "usb_power.cc1_rd.res": ("usb_power.usb_c", None), "usb_power.cc2_rd.res": ("usb_power.usb_c", None),
        "core.bulk": ("core.reg[0]", "31"), "peripherals.bulk": ("peripherals.uart", None),
        "ps2_video.decoupling[1]": ("ps2_video.ps2_jack", "4"),
        "core.status_led[0]": None,
        "peripherals.rs232_decouple.cap": ("peripherals.rs232", "vcc"), "peripherals.sram_decouple.cap": ("peripherals.sram", "vcc"),
        "peripherals.uart_decouple.cap": ("peripherals.uart", "vcc"), "peripherals.flash_decouple.cap": ("peripherals.flash", "vcc"),
        "ps2_video.decoupling[0]": ("ps2_video.video_buffer", "vcc"),
    })
    explicit.pop("core.status_led[0]")
    # decoupling pools: vcc pads of ICs per hierarchy
    pools = {}
    for k in sorted(big):
        if k.startswith(("mounting", "usb_power")): continue
        pre = k.split(".")[0]
        for p in d[k]["pads"]:
            if "vcc" in (p["nets"] or []) and p["x"] is not None:
                pools.setdefault(pre, []).append((k, p))
    # prefer regs/nors first in core
    def anchor(k):
        v = d[k]
        if k in explicit:
            comp, pin = explicit[k]
            ps = [p for p in d[comp]["pads"] if p["x"] is not None and (pin is None or p["name"] == pin or (pin == "vcc" and "vcc" in (p["nets"] or [])))]
            if pin == "vcc": pin = "x"
            if pin is None:
                nets = {n for p in v["pads"] for n in (p["nets"] or []) if not is_power(n)}
                ps = [p for p in ps if set(p["nets"] or []) & nets] or ps
            return comp, ps[0]
        nets = [n for p in v["pads"] for n in (p["nets"] or []) if not is_power(n)]
        pre = k.split(".")[0]
        for n in nets:
            cand = [t for t in pads_on(n, pre) if not t[1].startswith("core.status")]
            if k.startswith("core.addr_pulldown"):
                cand = [t for t in cand if t[1].startswith("core.reg")]
            if cand:
                free = [t for t in cand if (t[1], t[2]["name"]) not in used_pads] or cand
                return free[0][1], free[0][2]
        # decoupling: take next unused vcc pad in this hierarchy
        for comp, p in pools.get(pre, []):
            if (comp, p["name"]) not in used_pads:
                return comp, p
        return None

    # LEDs: chain after their resistors, handled by ordering (resistors first)
    order = sorted(passives, key=lambda k: (k.startswith("core.status_led["), k))
    def overlaps(r):
        return any(not (r[2] <= o[0] or r[0] >= o[2] or r[3] <= o[1] or r[1] >= o[3]) for o in occ)
    poses = []
    placed = {}
    for k in order:
        a = anchor(k)
        if a is None:
            print("no anchor", k); continue
        comp, p = a
        used_pads.add((comp, p["name"]))
        cx = d[comp]["placement"]["x_mm"]; cyy = d[comp]["placement"]["y_mm"]
        px, py = p["x"], p["y"]
        if comp.startswith("core.status_led_resistor"): pass
        dx, dy = px - cx, py - cyy
        if abs(dx) >= abs(dy): ux, uy = (1 if dx > 0 else -1), 0
        else: ux, uy = 0, (1 if dy > 0 else -1)
        if comp in CORE and k.startswith(("core.decoupling", "core.bulk")):
            # decoupling goes on the chip's pinless side nearest its vcc pin
            cb = box(comp)
            ux, uy = (1 if px > cx else -1), 0
            px = cb[2] if ux > 0 else cb[0]
            py = min(max(py, cb[1] + 1.0), cb[3] - 1.0)
        b = d[k]["bounds"]; pl = d[k]["placement"]
        GAP = 0.5  # half the passive-to-passive spacing
        hw = (b["max_x"] - b["min_x"]) / 2 + GAP; hh = (b["max_y"] - b["min_y"]) / 2 + GAP
        if pl["rotation_deg"] in (90, 270): hw, hh = hh, hw
        # long axis along outward direction
        rot = 90 if uy else 0
        if rot == 90: hw, hh = hh, hw
        best = None
        dirs = [(ux, uy)] + [dd for dd in ((1, 0), (-1, 0), (0, 1), (0, -1)) if dd != (ux, uy)]
        b0w, b0h = hw, hh
        for ux, uy in dirs:
          rot = 90 if uy else 0
          hw, hh = (b0w, b0h) if rot == (90 if dirs[0][1] else 0) else (b0h, b0w)
          for ring in range(0, 60):
            dist = 1.0 + max(hw, hh) + ring * 0.5
            for lat in [0] + [s * j * 0.5 for j in range(1, 2 + ring) for s in (1, -1)]:
                x = px + ux * dist + (uy and lat); y = py + uy * dist + (ux and lat)
                if ux == 0: x = px + lat
                else: y = py + lat
                r = [x - hw, y - hh, x + hw, y + hh]
                if r[0] < -49.4 or r[2] > 49.4 or r[1] < -49.4 or r[3] > 49.4: continue
                if not overlaps(r):
                    best = (x, y, r); break
            if best: break
          if best: break
        if not best:
            print("no spot", k); continue
        x, y, r = best
        occ.append(r)
        poses.append({"component": k, "x_mm": round(x, 2), "y_mm": round(y, 2), "rotation_deg": rot, "side": "top"})
        placed[k] = (x, y)
    res = c.place("poses", poses=poses)["result"]
    print(len(poses), "placed; needs_repair:", res.get("needs_repair"))
