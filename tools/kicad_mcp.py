"""wee2's MCP server for KiCad's PCB editor: Claude drives the editor you are
watching, through KiCad's IPC API (kicad-python), plus the checks KiCad's API
doesn't do (kicad-cli's DRC, the board against the source wee2_top.sv).

Runs in the wee2-kicad container beside the editor (make kicad):

    claude mcp add kicad -- podman exec -i wee2-kicad-gui python3 /work/tools/kicad_mcp.py

Positions are millimetres in KiCad's frame (x right, y down; rev A's centre
is at 100, 100). Every change is one commit, named, so Ctrl+Z in the editor
undoes it. Nothing is saved until save() is called.
"""
import re
import subprocess
import sys
from pathlib import Path

import fastmcp
from kipy import KiCad
from kipy.board_types import Track, Via
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer
from kipy.util.units import from_mm, to_mm

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import svboard  # noqa: E402

mcp = fastmcp.FastMCP("wee2-kicad")
_kicad = None


def board():
    global _kicad
    if _kicad is None:
        _kicad = KiCad()
    try:
        return _kicad.get_board()
    except Exception:
        _kicad = KiCad()        # the editor was restarted
        return _kicad.get_board()


def mm(v) -> list[float]:
    return [round(to_mm(v.x), 4), round(to_mm(v.y), 4)]


def vec(x: float, y: float) -> Vector2:
    return Vector2.from_xy(from_mm(x), from_mm(y))


def ref(fp) -> str:
    return fp.reference_field.text.value


def footprints(b) -> dict:
    return {ref(fp): fp for fp in b.get_footprints()}


# KiCad 9.0.2 has no layer-name requests (kicad-python 0.9 asks for them):
# KiCad's names from the API's enum, BL_F_Cu <-> F.Cu.
def layer(_b, name: str):
    key = "BL_" + name.replace(".", "_")
    if key not in BoardLayer.keys():
        raise ValueError(f"no layer {name!r} (F.Cu, In1.Cu, In2.Cu, B.Cu, ...)")
    return BoardLayer.Value(key)


def layer_name(lid) -> str:
    return BoardLayer.Name(lid)[3:].replace("_", ".", 1)


def copper_layers() -> int:
    text = (ROOT / "kicad" / "wee2.kicad_pcb").read_text()
    head = text[:text.find("(setup")]
    return len(re.findall(r'\(\d+ "(?:F|B|In\d+)\.Cu"', head))


def action(name: str) -> str:
    status = str(_kicad.run_action(name)).strip()
    if "RAS_OK" not in status:
        raise ValueError(f"{name}: {status}")
    return status


def net_of(b, name: str):
    for n in b.get_nets():
        if n.name == name:
            return n
    raise ValueError(f"no net {name!r}")


def commit(b, message: str, change):
    c = b.begin_commit()
    try:
        out = change()
    except Exception:
        b.drop_commit(c)
        raise
    b.push_commit(c, message)
    return out


# --- reading ---

@mcp.tool()
def board_info() -> dict:
    """The open board: name, copper layers, counts, the outline's extent."""
    b = board()
    fps = b.get_footprints()
    xs = [to_mm(f.position.x) for f in fps]
    ys = [to_mm(f.position.y) for f in fps]
    return {"name": b.name, "copper_layers (saved file)": copper_layers(),
            "footprints": len(fps), "nets": len(b.get_nets()),
            "tracks": len(b.get_tracks()), "vias": len(b.get_vias()), "zones": len(b.get_zones()),
            "parts_span_mm": [min(xs), min(ys), max(xs), max(ys)] if fps else None}


@mcp.tool()
def list_footprints(match: str = "") -> list[dict]:
    """Footprints whose reference, value or footprint name contains `match`
    (case ignored): reference, value, footprint, x, y, rotation, layer."""
    b, m, out = board(), match.lower(), []
    for fp in b.get_footprints():
        r, v = ref(fp), fp.value_field.text.value
        name = str(fp.definition.id) if fp.definition else ""
        if m and m not in f"{r} {v} {name}".lower():
            continue
        out.append({"ref": r, "value": v, "footprint": name, "xy": mm(fp.position),
                    "rotation": round(fp.orientation.degrees, 2), "layer": layer_name(fp.layer)})
    return sorted(out, key=lambda d: (re.sub(r"\d", "", d["ref"]), int(re.sub(r"\D", "", d["ref"]) or 0)))


@mcp.tool()
def footprint(reference: str) -> dict:
    """One footprint and its pads: number, net, position."""
    b = board()
    fp = footprints(b).get(reference)
    if fp is None:
        raise ValueError(f"no footprint {reference}")
    pads = [{"pad": p.number, "net": p.net.name, "xy": mm(p.position)} for p in fp.definition.pads]
    return {"ref": reference, "value": fp.value_field.text.value, "footprint": str(fp.definition.id),
            "xy": mm(fp.position), "rotation": round(fp.orientation.degrees, 2),
            "id": str(fp.id.value), "pads": sorted(pads, key=lambda p: (len(p["pad"]), p["pad"]))}


@mcp.tool()
def net(name: str) -> dict:
    """A net: its pads (reference.pad) and its tracks and vias."""
    b = board()
    n = net_of(b, name)
    pads = []
    for fp in b.get_footprints():
        pads += [f"{ref(fp)}.{p.number}" for p in fp.definition.pads if p.net.name == name]
    tracks = [{"id": str(t.id.value), "start": mm(t.start), "end": mm(t.end), "width": round(to_mm(t.width), 4),
               "layer": layer_name(t.layer)} for t in b.get_tracks() if t.net.name == name]
    vias = [{"id": str(v.id.value), "xy": mm(v.position)} for v in b.get_vias() if v.net.name == name]
    return {"net": n.name, "pads": pads, "tracks": tracks, "vias": vias}


@mcp.tool()
def list_nets(match: str = "") -> list[dict]:
    """Nets whose name contains `match`, with how many pads each joins."""
    b, counts = board(), {}
    for fp in b.get_footprints():
        for p in fp.definition.pads:
            if p.net.name:
                counts[p.net.name] = counts.get(p.net.name, 0) + 1
    return [{"net": n, "pads": c} for n, c in sorted(counts.items()) if match.lower() in n.lower()]


# --- showing ---

@mcp.tool()
def select(references: list[str], zoom: bool = True) -> list[str]:
    """Select footprints by reference so they highlight in the editor, and
    (zoom) bring them into view. Returns the references selected."""
    b = board()
    fps = footprints(b)
    missing = [r for r in references if r not in fps]
    if missing:
        raise ValueError(f"no footprint {', '.join(missing)}")
    b.clear_selection()
    b.add_to_selection([fps[r] for r in references])
    if zoom:
        action("common.Control.zoomFitSelection")
    return [ref(f) for f in b.get_selection() if hasattr(f, "reference_field")]


@mcp.tool()
def clear_selection() -> str:
    """Deselect everything."""
    board().clear_selection()
    return "cleared"


@mcp.tool()
def run_action(action_name: str) -> str:
    """Run a KiCad action by name, as a menu or hotkey would, e.g.
    common.Control.zoomFitScreen, common.Control.zoomFitSelection,
    pcbnew.ZoneFiller.zoneFillAll. Fails on a name KiCad doesn't know."""
    board()
    return f"{action_name}: {action(action_name)}"


# --- changing (each a commit: Ctrl+Z undoes it) ---

@mcp.tool()
def move_footprint(reference: str, x: float, y: float, rotation: float | None = None) -> dict:
    """Move a footprint to (x, y) mm, and optionally set its rotation (degrees)."""
    b = board()
    fp = footprints(b).get(reference)
    if fp is None:
        raise ValueError(f"no footprint {reference}")

    def change():
        fp.position = vec(x, y)
        if rotation is not None:
            fp.orientation.degrees = rotation
        return b.update_items(fp)
    commit(b, f"move {reference}", change)
    return footprint(reference)


@mcp.tool()
def add_track(net_name: str, points: list[list[float]], width: float = 0.2, layer_name: str = "F.Cu") -> list[str]:
    """A track along points [[x, y], ...] (mm) on one copper layer, in net
    `net_name`. Returns the new segments' ids."""
    b = board()
    n, lid = net_of(b, net_name), layer(b, layer_name)
    if len(points) < 2:
        raise ValueError("a track needs two points or more")
    segs = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        t = Track()
        t.start, t.end = vec(x0, y0), vec(x1, y1)
        t.width = from_mm(width)
        t.layer = lid
        t.net = n
        segs.append(t)
    made = commit(b, f"track {net_name}", lambda: b.create_items(segs))
    return [str(t.id.value) for t in made]


@mcp.tool()
def add_via(net_name: str, x: float, y: float, diameter: float = 0.6, drill: float = 0.3) -> str:
    """A through via at (x, y) mm in net `net_name`. Returns its id."""
    b = board()
    v = Via()
    v.position = vec(x, y)
    v.diameter = from_mm(diameter)
    v.drill_diameter = from_mm(drill)
    v.net = net_of(b, net_name)
    made = commit(b, f"via {net_name}", lambda: b.create_items(v))
    return str(made[0].id.value)


@mcp.tool()
def delete(ids: list[str]) -> int:
    """Delete items (tracks, vias, ...) by id. Returns how many."""
    b = board()
    from kipy.proto.common.types import KIID
    kiids = []
    for i in ids:
        k = KIID()
        k.value = i
        kiids.append(k)
    commit(b, f"delete {len(ids)} items", lambda: b.remove_items_by_id(kiids))
    return len(ids)


@mcp.tool()
def refill_zones() -> str:
    """Refill every copper zone."""
    board().refill_zones()
    return "zones refilled"


@mcp.tool()
def save() -> str:
    """Save the board to its file (kicad/wee2.kicad_pcb)."""
    b = board()
    b.save()
    return f"saved {b.name}"


# --- checking ---

@mcp.tool()
def drc(limit: int = 20) -> dict:
    """KiCad's design rule check (kicad-cli) on the SAVED board: counts by
    kind, and the first `limit` errors that aren't unrouted connections."""
    out = ROOT / "build" / "kicad" / "drc.rpt"
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["kicad-cli", "pcb", "drc", "-o", str(out), str(ROOT / "kicad" / "wee2.kicad_pcb")],
                       capture_output=True, text=True)
    if r.returncode not in (0, 5):
        raise RuntimeError(r.stderr or r.stdout)
    text = out.read_text()
    kinds, items = {}, []
    blocks = re.split(r"\n(?=\[)", text)
    for blk in blocks:
        m = re.match(r"\[(\w+)\]: (.*)", blk)
        if not m:
            continue
        kinds[m[1]] = kinds.get(m[1], 0) + 1
        if m[1] != "unconnected_items" and len(items) < limit and "; error" in blk:
            items.append(" | ".join(l.strip() for l in blk.splitlines()[:4]))
    return {"by_kind": kinds, "errors": items}


@mcp.tool()
def check_against_source() -> dict:
    """The open board against the source, sim/verilog/wee2_top.sv: parts
    missing or extra, and pads whose net differs."""
    b = board()
    sv = svboard.read()
    fps = footprints(b)
    errs = []
    for r in sorted(set(sv.parts) - set(fps)):
        errs.append(f"{r}: in wee2_top.sv, not on the board")
    for r in sorted(set(fps) - set(sv.parts)):
        errs.append(f"{r}: on the board, not in wee2_top.sv")
    for r in sorted(set(fps) & set(sv.parts)):
        want = sv.parts[r].pads()
        got = {p.number: p.net.name or None for p in fps[r].definition.pads if p.number}
        for pad in sorted(set(want) | set(got), key=lambda x: (len(x), x)):
            if want.get(pad) != got.get(pad):
                errs.append(f"{r}.{pad}: source {want.get(pad, 'no pad')}, board {got.get(pad, 'no pad')}")
    return {"matches": not errs, "differences": errs[:50], "count": len(errs)}


if __name__ == "__main__":
    mcp.run()
