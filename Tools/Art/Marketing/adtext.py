# Ad text + HUD overlay for the v3 ad creatives.
# usage: python adtext.py in.png out.png --text "LOCK ON. FIRE." [--sub "..."] [--pos 0.04,0.80] [--size 0.06]
#                         [--lock lock.json] [--lockpad 0.02]
# --lock draws the in-game style green lock brackets + "LOCKED" tag around the box in the json ({"lock": [x0,y0,x1,y1]}).
import argparse, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--text", default=""); ap.add_argument("--sub", default="")
ap.add_argument("--pos", default="0.04,0.80"); ap.add_argument("--size", type=float, default=0.065)
ap.add_argument("--color", default="#ffffff"); ap.add_argument("--accent", default="#ffc21a")
ap.add_argument("--lock"); ap.add_argument("--lockpad", type=float, default=0.018)
a = ap.parse_args()

im = Image.open(a.src).convert("RGBA")
W, H = im.size
HEAVY = r"C:\Windows\Fonts\ariblk.ttf"
BOLD = r"C:\Windows\Fonts\arialbd.ttf"


def hx(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shadowed_text(base, xy, txt, font, fill, stroke=6, shadow=10):
    # soft drop shadow, dark outline, then the fill: readable over sky, cloud or deck
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + shadow * 0.4, xy[1] + shadow * 0.6), txt, font=font, fill=(0, 0, 0, 170),
                            stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    base.alpha_composite(sh)
    d = ImageDraw.Draw(base)
    d.text(xy, txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=(12, 16, 24, 255))


if a.text:
    px, py = (float(v) for v in a.pos.split(","))
    fs = int(H * a.size)
    font = ImageFont.truetype(HEAVY, fs)
    shadowed_text(im, (int(W * px), int(H * py)), a.text, font, hx(a.color) + (255,), stroke=max(4, fs // 14))
    # accent bar under the headline
    l, t, r, b = font.getbbox(a.text)
    d = ImageDraw.Draw(im)
    bx, by = int(W * px), int(H * py) + b + int(fs * 0.18)
    d.rectangle([bx, by, bx + int((r - l) * 0.32), by + max(6, fs // 9)], fill=hx(a.accent) + (255,))
    if a.sub:
        sf = ImageFont.truetype(BOLD, int(fs * 0.42))
        shadowed_text(im, (bx, by + int(fs * 0.32)), a.sub, sf, (240, 244, 250, 255), stroke=3, shadow=6)

if a.lock:
    x0, y0, x1, y1 = json.load(open(a.lock))["lock"]
    p = a.lockpad
    x0, y0, x1, y1 = (x0 - p) * W, (y0 - p * W / H) * H, (x1 + p) * W, (y1 + p * W / H) * H
    # square it up like the in-game box
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2
    x0, y0, x1, y1 = cx - s, cy - s, cx + s, cy + s
    green = (93, 255, 138, 255)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    L, w = s * 0.42, max(4, int(H * 0.0045))
    for (ax, ay, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        g.line([(ax, ay), (ax + dx * L, ay)], fill=green, width=w)
        g.line([(ax, ay), (ax, ay + dy * L)], fill=green, width=w)
    # centre diamond
    r = s * 0.09
    g.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], outline=green, width=max(2, w - 1))
    tagf = ImageFont.truetype(HEAVY, int(H * 0.03))
    g.text((x0, y0 - H * 0.045), "LOCKED", font=tagf, fill=green)
    dist = ImageFont.truetype(BOLD, int(H * 0.024))
    g.text((x0, y1 + H * 0.01), "BANDIT  1.2 KM", font=dist, fill=green)
    blur = glow.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(blur); im.alpha_composite(glow)

im.convert("RGB").save(a.dst, quality=95)
print("saved", a.dst, im.size)
