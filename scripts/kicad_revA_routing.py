"""Rev A's routing in KiCad, to look at: kicad/wee2_revA.kicad_pcb is the
placed board (kicad/wee2.kicad_pcb, from scripts/kicad_board.py) with
atopile's tracks, vias, copper polygons and planes (layouts/default) added
on their nets. The working board is not touched.

    make kicad-run CMD="/usr/bin/python3 scripts/kicad_revA_routing.py"   (KiCad's python)
    make kicad BOARD=kicad/wee2_revA.kicad_pcb

Prints how much was copied and checks that every track's net exists on the
board (the layout's net names, as the source writes them).
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools" / "review"))
import kicad_board  # noqa: E402  (at(): rev A's frame -> KiCad's)
from board import Board, _ref  # noqa: E402
from gen_verilog import bit  # noqa: E402  (a layout net name as the source writes it)

ROOT = HERE.parent
SRC = ROOT / "kicad" / "wee2.kicad_pcb"
OUT = ROOT / "kicad" / "wee2_revA.kicad_pcb"
LAYERS = {"front_conductor": pcbnew.F_Cu, "inner_1_conductor": pcbnew.In1_Cu,
          "inner_2_conductor": pcbnew.In2_Cu, "back_conductor": pcbnew.B_Cu}


def points(shape):
    t = json.dumps(shape)
    return [(int(x) / 1e9, int(y) / 1e9) for x, y in re.findall(r'"x_pm": (-?\d+), "y_pm": (-?\d+)', t)]


def nm(pm):
    return int(round(pm / 1000))


def main():
    revA = Board()
    layer_of = {v["id"]: v.get("name") for v in revA.man.values()
                if v.get("__type__", "").endswith("StackupLayer")}
    op_net = {}
    for n in revA.el.values():
        for m in n["members"]:
            op_net[_ref(m)] = bit(n["name"])

    b = pcbnew.LoadBoard(str(SRC))
    nets = {}
    missing = Counter()

    def net(name):
        if name not in nets:
            nets[name] = b.FindNet(name)
            if nets[name] is None:
                missing[name] += 1
        return nets[name]

    def layer(op):
        return LAYERS.get(layer_of.get(_ref(op.get("layer", "")), ""))

    count = Counter()
    # tracks and copper polygons
    for c in revA.proj.values():
        if not c.get("__type__", "").endswith("Routing.ConductiveGeometry"):
            continue
        op = revA.man[_ref(c["manufacturing_operation"])]
        sh = revA.shp[_ref(op["shape"])]
        lay, n = layer(op), net(op_net.get(op["id"], ""))
        if lay is None or n is None:
            continue
        if sh["__type__"].endswith("Line"):
            pts = points(sh)
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(kicad_board.at(x0, y0))
                t.SetEnd(kicad_board.at(x1, y1))
                t.SetWidth(nm(sh["stroke_width_pm"]))
                t.SetLayer(lay)
                t.SetNet(n)
                b.Add(t)
                count["track segments"] += 1
        elif sh["__type__"].endswith("Polygon"):
            if op_net.get(op["id"]) in ("gnd", "vcc"):
                continue                      # plane copper: the zones below refill it
            s = pcbnew.PCB_SHAPE(b)
            s.SetShape(pcbnew.SHAPE_T_POLY)
            s.SetPolyPoints([kicad_board.at(x, y) for x, y in points(sh)])
            s.SetFilled(True)
            s.SetWidth(0)
            s.SetLayer(lay)
            s.SetNet(n)
            b.Add(s)
            count["copper polygons"] += 1
    # vias
    for v in revA.proj.values():
        if not v.get("__type__", "").endswith("Routing.Via"):
            continue
        drill = pad = None
        name = None
        for o in v["manufacturing_operations"]:
            m = revA.man[_ref(o)]
            s = revA.shp.get(_ref(m.get("shape", "")))
            if not s or not s["__type__"].endswith("Circle"):
                continue
            if m["__type__"].endswith("DrillOperation"):
                drill, centre = s["radius_pm"], s["center"]
            else:
                pad = max(pad or 0, s["radius_pm"])
                name = name or op_net.get(m["id"])
        n = net(name or "")
        if drill is None or pad is None or n is None:
            continue
        via = pcbnew.PCB_VIA(b)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetPosition(kicad_board.at(centre["x_pm"] / 1e9, centre["y_pm"] / 1e9))
        via.SetDrill(nm(2 * drill))
        via.SetWidth(pcbnew.F_Cu, nm(2 * pad))   # KiCad 9: (layer, width); one size on every layer
        via.SetNet(n)
        b.Add(via)
        count["vias"] += 1
    # planes: rev A's fills as zones
    zones = []
    for f in revA.proj.values():
        if not f.get("__type__", "").endswith("ConductiveProceduralFill"):
            continue
        o = revA.man[_ref(f["outline"])]
        lay, n = layer(o), net(op_net.get(o["id"], ""))
        if lay is None or n is None:
            continue
        z = pcbnew.ZONE(b)
        z.SetLayer(lay)
        z.SetNet(n)
        z.SetLocalClearance(nm(f["pad_connect"]["clearance_pm"]))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in points(revA.shp[_ref(o["shape"])]):
            p = kicad_board.at(x, y)
            outline.Append(p.x, p.y)
        b.Add(z)
        zones.append(z)
        count["planes (zones)"] += 1
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(OUT), b)
    print(", ".join(f"{v} {k}" for k, v in count.items()), "->", OUT.relative_to(ROOT))
    if missing:
        print("nets not on the board:", ", ".join(sorted(missing)))


if __name__ == "__main__":
    main()
