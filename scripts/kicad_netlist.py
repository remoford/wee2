"""The board's source (sim/verilog/wee2_top.sv) as a KiCad netlist, for KiCad's
PCB editor (File > Import > Netlist, or Tools > Update PCB from netlist).

    python3 scripts/kicad_netlist.py [out.net]     default build/kicad/wee2.net

Each part's footprint: its footprint="lib:name" attribute if it has one; a
passive's, from its package (KiCad's own libraries); otherwise wee2:<module>,
from the project's library kicad/wee2.pretty (make footprints). Its fields:
MPN, Manufacturer, LCSC, Address. Each part keeps one timestamp (a UUID from
its designator), so importing again updates the same footprints.
"""
import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svboard  # noqa: E402

ROOT = svboard.ROOT
OUT = ROOT / "build" / "kicad" / "wee2.net"
METRIC = {"0402": "1005", "0603": "1608", "0805": "2012", "1206": "3216", "1812": "4532"}
PASSIVE_LIB = {"R": ("Resistor_SMD", "R"), "C": ("Capacitor_SMD", "C"), "L": ("Inductor_SMD", "L"),
               "D": ("LED_SMD", "LED"), "F": ("Fuse", "Fuse")}
HOLE = "wee2:HOLE"            # rev A's: 3.2 mm drill, 4.2 mm pad
NS = uuid.UUID("6f2a3c1e-7e57-4b0a-9e2e-000000000002")  # wee2's namespace for part UUIDs


def footprint(p: svboard.Part) -> str:
    if "footprint" in p.attrs:
        return p.attrs["footprint"]
    if p.module == "HOLE":
        return HOLE
    if p.module in PASSIVE_LIB:
        pkg = p.attrs.get("package", "")
        if pkg not in METRIC:
            sys.exit(f"{p.ref}: package {pkg!r}: give it a footprint=\"lib:name\" attribute")
        lib, pre = PASSIVE_LIB[p.module]
        return f"{lib}:{pre}_{pkg}_{METRIC[pkg]}Metric"
    return f"wee2:{p.module}"


def value(p: svboard.Part) -> str:
    v = p.attrs.get("value", "")
    if p.module in PASSIVE_LIB and v:
        return v.split()[0]            # "100nF ±10% 10V X7R" -> "100nF"
    return p.attrs.get("mpn", p.module)


def q(s) -> str:
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def netlist(b: svboard.Board) -> str:
    refs = sorted(b.parts, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0)))
    L = ["(export (version \"E\")",
         f"  (design (source {q('sim/verilog/wee2_top.sv')}) (tool \"wee2 scripts/kicad_netlist.py\"))",
         "  (components"]
    for r in refs:
        p = b.parts[r]
        stamp = uuid.uuid5(NS, r)
        fields = [(k, p.attrs[a]) for k, a in (("MPN", "mpn"), ("Manufacturer", "manufacturer"),
                                               ("LCSC", "lcsc"), ("Address", "address"),
                                               ("Description", "value")) if p.attrs.get(a)]
        L.append(f"    (comp (ref {q(r)})")
        L.append(f"      (value {q(value(p))})")
        L.append(f"      (footprint {q(footprint(p))})")
        if fields:
            L.append("      (fields " + " ".join(f"(field (name {q(k)}) {q(v)})" for k, v in fields) + ")")
        L.append(f"      (libsource (lib \"wee2\") (part {q(p.module)}) (description \"\"))")
        L.append("      (sheetpath (names \"/\") (tstamps \"/\"))")
        L.append(f"      (tstamps {q(stamp)}))")
    L.append("  )")
    nodes = {}
    for r in refs:
        for pin, pad, net in b.parts[r].pins:
            if net:
                nodes.setdefault(net, []).append((r, pad, pin))
    L.append("  (nets")
    for code, net in enumerate(sorted(nodes), 1):
        L.append(f"    (net (code {q(code)}) (name {q(net)})")
        for r, pad, pin in nodes[net]:
            L.append(f"      (node (ref {q(r)}) (pin {q(pad)}) (pinfunction {q(pin)}))")
        L.append("    )")
    L.append("  )")
    L.append(")")
    return "\n".join(L) + "\n"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    b = svboard.read()
    errs = svboard.check(b)
    if errs:
        sys.exit("wee2_top.sv: " + "; ".join(errs[:5]))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(netlist(b))
    libs = sorted({footprint(p).split(":")[0] for p in b.parts.values()})
    print(f"{len(b.parts)} parts -> {out} (footprint libraries: {', '.join(libs)})")


if __name__ == "__main__":
    main()
