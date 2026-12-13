import json
from fileformats.bindings.python import PCBBossClient
out = {}
with PCBBossClient.from_workspace(project=".", target="default") as c:
    off = 0
    while True:
        r = c.inspect("query", include=["pads"], limit=40, offset=off)
        comps = r["result"]["value"]["components"]
        for it in comps["items"]:
            p = it["placement"]
            pads = []
            for pd in it["pads"]:
                g = pd["geometry"][0]["center_mm"] if pd.get("geometry") else None
                pads.append({"name": pd["name"], "nets": pd.get("nets", []), "x": g and g["x"], "y": g and g["y"]})
            out[it["component"]] = {"des": it["designator"], "placement": p, "bounds": it["bounds_mm"], "pads": pads}
        if not comps.get("has_more"): break
        off = comps["next_offset"]
json.dump(out, open("/tmp/board_dump.json", "w"), indent=1)
print(len(out)); print(json.dumps(next(iter(out.values()))["placement"]))
