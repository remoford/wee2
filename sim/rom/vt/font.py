"""8x8 font for the terminal, rendered from Pillow's built-in bitmap font
(placeholder: a proper 8x8 font can replace glyphs()). glyphs()[c] = 8 row bytes,
MSB = leftmost pixel."""
from PIL import Image, ImageDraw, ImageFont

def glyphs():
    f = ImageFont.load_default_imagefont()
    out = {}
    for c in range(32, 127):
        im = Image.new("1", (8, 16), 0)
        ImageDraw.Draw(im).text((1, -2), chr(c), font=f, fill=1)
        rows = []
        for y in range(8):
            b = 0
            for x in range(8):
                b = b << 1 | (1 if im.getpixel((x, y)) else 0)
            rows.append(b)
        out[c] = rows
    return out

if __name__ == "__main__":
    g = glyphs()
    for c in "Hello, W0rld!gjy@":
        print(c); [print("".join("#" if r >> (7 - i) & 1 else "." for i in range(8))) for r in g[ord(c)]]
