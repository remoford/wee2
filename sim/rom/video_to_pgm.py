"""Turn a tb_video dump into a PGM: find vsync, lay out 455-clock lines."""
import sys
LINE, LINES = 455, 262
s = [l.strip() for l in open(sys.argv[1]) if l.strip()]
sync = [c[0] == "1" for c in s]
luma = [c[1] == "1" for c in s]
# vsync = a sync-low run longer than half a line; frame starts where it begins
i, start = 0, None
while i < len(s):
    if not sync[i]:
        j = i
        while j < len(s) and not sync[j]: j += 1
        if j - i > LINE // 2 and i > 0 and sync[i - 1]:
            start = i; break
        i = j
    else: i += 1
assert start is not None and start + LINE * LINES <= len(s), "no full frame"
# timing check: every line's hsync falls at x=0
bad = [l for l in range(3, LINES) if sync[start + l * LINE] or not sync[start + l * LINE - 1]]
print("frame at clock", start, "bad hsync lines:", bad[:10] or "none")
with open(sys.argv[2], "wb") as f:
    f.write(b"P5 %d %d 255\n" % (LINE, LINES))
    for k in range(LINE * LINES):
        x = start + k
        f.write(bytes([0 if not sync[x] else (255 if luma[x] else 80)]))
