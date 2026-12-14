"""Generate a structural SystemVerilog netlist of the board for Verilator.

Reads the live layout (designator, source address, pad -> net) and each part's
.ato (pad -> pin name), and writes:

  sim/verilog/wee2_top.sv        one wire per net, one instance per chip
  sim/verilog/parts/<MPN>.sv     a port-only stub per part type, written only
                                 if it does not exist yet (fill in behaviour)

Passives are not instantiated. The rails are driven (gnd = 0, vcc = 1), and
a net pulled to a rail through a resistor gets a weak driver to that rail, so
undriven nets settle as they do on the board. Every port is `inout wire`: set real
directions when you write each model.

Run from the project root after a build:
    "$(ato --python-path)" scripts/gen_verilog.py
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

from fileformats.bindings.python import PCBBossClient

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sim" / "verilog"
BOM = ROOT / "manufacturing" / "default" / "default.jlcpcb" / "default.bom.csv"
# Parts that become modules (everything else is a passive or mechanical).
ACTIVE = re.compile(r"^(U|OSC|SW|J|CN|USBC|AV|X)\d+$")
RAILS = {"gnd", "vcc"}


def ident(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_]", "_", name)
    return ("n_" + s) if s[0].isdigit() else s


def bom_mpns() -> dict[str, str]:
    mpn = {}
    with BOM.open() as f:
        for row in csv.reader(f):
            if len(row) < 5 or row[0] == "Designator":
                continue
            for d in row[0].split(","):
                mpn[d.strip()] = row[4]
    return mpn


def find_part_ato(mpn: str) -> Path | None:
    for base in (ROOT / "parts", ROOT / ".ato"):
        for p in base.rglob("*.ato"):
            try:
                text = p.read_text(errors="ignore")
            except OSError:
                continue
            if f'.partnumber   &= "{mpn}"' in text or f'.partnumber &= "{mpn}"' in text:
                return p
    return None


LEAD = re.compile(
    r"\.'?([A-Za-z0-9_]+)'?:\s*ELEC::Interfaces::Electrical\s*\{.*?"
    r'regex\s*&=\s*"\\A\(\?:([^)]*)\)\\Z".*?\.\s*~\s*([A-Za-z0-9_]+)\s*\}',
    re.S,
)


def pad_names(ato: Path) -> dict[str, str]:
    """pad number -> pin name, from the part's is_lead declarations."""
    out = {}
    for _lead, pads, pin in LEAD.findall(ato.read_text()):
        for pad in pads.split("|"):
            out[pad] = pin
    return out


def read_board() -> list[dict]:
    with PCBBossClient.from_workspace(project=str(ROOT), target="default") as c:
        rows, offset = [], 0
        while True:
            r = c.inspect("query", include=["pads"], offset=offset, limit=40)
            comp = r["result"]["value"]["components"]
            for it in comp["items"]:
                rows.append({
                    "ref": it.get("designator"),
                    "addr": it.get("component"),
                    "pads": {p["name"]: (p["nets"] or [None])[0] for p in it["pads"]},
                })
            if not comp.get("has_more"):
                return rows
            offset = comp["next_offset"]


def main() -> None:
    mpns = bom_mpns()
    board = [r for r in read_board() if r["ref"]]
    OUT.joinpath("parts").mkdir(parents=True, exist_ok=True)

    # Pull-ups / pull-downs: two-pad resistors with one pad on a rail.
    pulls = defaultdict(list)
    for r in board:
        if r["ref"].startswith("R") and len(r["pads"]) == 2:
            a, b = r["pads"].values()
            for x, y in ((a, b), (b, a)):
                if y in RAILS and x and x not in RAILS:
                    pulls[x].append(f"{'up' if y == 'vcc' else 'down'} {r['ref']}")

    nets: set[str] = set()
    instances, stubs = [], {}
    for r in sorted(board, key=lambda r: (re.sub(r"\d", "", r["ref"]), int(re.sub(r"\D", "", r["ref"]) or 0))):
        if not ACTIVE.match(r["ref"]):
            continue
        mpn = mpns.get(r["ref"], r["ref"])
        ato = find_part_ato(mpn)
        names = pad_names(ato) if ato else {}
        mod = ident(mpn)
        conns = []
        for pad, net in sorted(r["pads"].items(), key=lambda kv: (len(kv[0]), kv[0])):
            if not pad:  # unnamed mechanical pad (shield tab)
                continue
            pin = ident(names.get(pad, f"pad_{pad}"))
            if net:
                nets.add(net)
            conns.append((pin, pad, net))
        stubs.setdefault(mod, (mpn, ato, sorted({c[0] for c in conns})))
        instances.append((r, mod, conns))

    # Nets: group name[i] into vectors.
    vec = defaultdict(set)
    scalar = []
    for n in sorted(nets):
        m = re.fullmatch(r"(.+)\[(\d+)\]", n)
        if m:
            vec[ident(m[1])].add(int(m[2]))
        else:
            scalar.append(n)

    def ref(net):
        if net is None:
            return ""
        m = re.fullmatch(r"(.+)\[(\d+)\]", net)
        return f"{ident(m[1])}[{m[2]}]" if m else ident(net)

    L = ["// Generated by scripts/gen_verilog.py from the board layout. Do not edit.", "`timescale 1ns/1ps",
         "`default_nettype none", "", "module wee2_top;"]
    for v, idx in sorted(vec.items()):
        L.append(f"  wire [{max(idx)}:{min(idx)}] {v};")
    for n in scalar:
        note = f"  // pull-{', pull-'.join(pulls[n])}" if n in pulls else ""
        L.append(f"  wire {ident(n)};{note}")
    L.append("")
    L.append("  // Rails and pull resistors.")
    if "gnd" in nets:
        L.append("  assign gnd = 1'b0;")
    if "vcc" in nets:
        L.append("  assign vcc = 1'b1;")
    for n in sorted(pulls, key=lambda n: (re.sub(r"\[\d+\]", "", n), int((re.findall(r"\d+", n) or [0])[-1]) if "[" in n else 0)):
        if n not in nets:
            continue
        val = "1'b1" if pulls[n][0].startswith("up") else "1'b0"
        L.append(f"  assign (weak0, weak1) {ref(n)} = {val};  // pull-{', pull-'.join(pulls[n])}")
    L.append("")
    for r, mod, conns in instances:
        L.append(f"  // {r['ref']}: {r['addr']}")
        L.append(f"  {mod} {ident(r['ref'])} (")
        last = len(conns) - 1
        for i, (pin, pad, net) in enumerate(conns):
            sep = "" if i == last else ","
            L.append(f"    .{pin:<10}({ref(net)}){sep}  // pad {pad}")
        L.append("  );")
    L.append("endmodule")
    OUT.joinpath("wee2_top.sv").write_text("\n".join(L) + "\n")

    written = []
    for mod, (mpn, ato, pins) in stubs.items():
        p = OUT / "parts" / f"{mod}.sv"
        if p.exists():
            continue
        src = ato.relative_to(ROOT) if ato else "pin names not found: pads used"
        body = ["`timescale 1ns/1ps", f"// {mpn} ({src})", "// TODO: set port directions and add behaviour.",
                f"module {mod} ("]
        body.append(",\n".join(f"  inout wire {pin}" for pin in pins))
        body += [");", "endmodule"]
        p.write_text("\n".join(body) + "\n")
        written.append(p.name)

    print(f"{len(instances)} instances, {len(nets)} nets -> {OUT/'wee2_top.sv'}")
    print(f"new stubs: {', '.join(written) or 'none'}")
    missing = [m for m, (_, a, _) in stubs.items() if a is None]
    if missing:
        print(f"no pin names for: {', '.join(missing)}")


if __name__ == "__main__":
    main()
