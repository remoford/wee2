"""Read a board for review: atopile's layout (layouts/<build>/<build>.pcb.hl,
a stream of JSON objects), its JLC outputs (BOM, CPL, gerbers). Shared by the
checks in this directory (make review)."""
import csv, json, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
LAYOUT = ROOT / "layouts/default/default.pcb.hl"
FAB = ROOT / "manufacturing/default/default.jlcpcb"
OUT = ROOT / "build/review"


def _load(f):
    s = (LAYOUT / f).read_text(); dec = json.JSONDecoder(); i = 0; d = {}
    while i < len(s):
        while i < len(s) and s[i].isspace():
            i += 1
        if i >= len(s):
            break
        o, i = dec.raw_decode(s, i)
        ob = o.get("object")
        if isinstance(ob, dict):
            d[o.get("id") or ob.get("id")] = ob
    return d


def _ref(r):
    return r.split(":", 1)[1]


class Board:
    def __init__(self):
        self.proj, self.man = _load("project.ato.json"), _load("manufacturing.ato.json")
        self.shp, self.el = _load("shape.ato.json"), _load("electrical.ato.json")
        self.footprints = {o["designator"]: o for o in self.proj.values() if o.get("designator")}
        by_id = {o.get("id"): d for d, o in self.footprints.items()}
        self.address = {}  # designator -> the part's address in the .ato (core.nor[0])
        for o in _load("atopile_decorators.ato.json").values():
            if "atopile_address" in o and _ref(o.get("target", ":")) in by_id:
                self.address[by_id[_ref(o["target"])]] = o["atopile_address"]
        self.op_pad = {}
        for des, fp in self.footprints.items():
            for p in fp.get("pads", []):
                for op in p.get("manufacturing_operations", []):
                    self.op_pad[_ref(op)] = f"{des}.{p.get('pad_number', '?')}"
        self.nets = {}
        for n in self.el.values():
            self.nets[n["name"]] = sorted({self.op_pad[_ref(m)] for m in n["members"] if _ref(m) in self.op_pad},
                                          key=pad_key)
        self.pad_net = {p: n for n, ps in self.nets.items() for p in ps}
        self.bom = {}
        for r in csv.DictReader(open(FAB / "default.bom.csv", encoding="utf-8-sig")):
            for d in r["Designator"].split(", "):
                self.bom[d] = r
        self.cpl = {r["Designator"]: r for r in csv.DictReader(open(FAB / "default.cpl.csv"))}

    def placement(self, des):
        """(x, y, rotation) from the layout's own pick-and-place record."""
        pnp = self.man[_ref(self.footprints[des]["pick_and_place"])]
        return pnp["x_pm"] / 1e9, pnp["y_pm"] / 1e9, pnp["rotation_deg"]

    def pad_pos(self, pad):
        des, num = pad.split(".", 1)
        for p in self.footprints[des].get("pads", []):
            if str(p.get("pad_number")) == num:
                for op in p.get("manufacturing_operations", []):
                    m = self.man.get(_ref(op))
                    if m and "shape" in m:
                        t = json.dumps(self.shp.get(_ref(m["shape"])))
                        xs = [int(v) for v in re.findall(r'"x_pm": (-?\d+)', t)]
                        ys = [int(v) for v in re.findall(r'"y_pm": (-?\d+)', t)]
                        if xs:
                            return sum(xs) / len(xs) / 1e9, sum(ys) / len(ys) / 1e9
        return None


def pad_key(s):
    m = re.match(r"([A-Za-z]+)(\d+)\.(\w+)", s)
    return (m.group(1), int(m.group(2)), int(m.group(3)) if m.group(3).isdigit() else 999, m.group(3)) if m else (s, 0, 0, "")


def ref_key(s):
    m = re.match(r"([A-Za-z]+)(\d+)", s)
    return (m.group(1), int(m.group(2))) if m else (s, 0)


def report(name, lines):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(lines) + "\n")
    return OUT / name
