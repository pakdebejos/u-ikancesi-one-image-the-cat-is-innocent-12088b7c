#!/usr/bin/env python3
"""One Image: The Cat Is Innocent - entry for make.fun.

Pure standard library (struct, zlib, os, math). Draws one 1024x1024
flat-colour picture of a cat sitting primly innocent beside the
evidence of its own harmless mischief, and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png in the grader).
Deterministic: same bytes on every run, no network, no clock, no
randomness. Shapes are drawn at 2x and box-downsampled for clean edges.
# The joke must read at thumbnail size, so the cat and the single
# incriminating clue are both big, bold and high-contrast.
# The cat's pose does the acting: paws together, chin up, eyes
# wide and looking away, a little too calm.
# One clue carries the whole gag; everything else stays quiet.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersample factor


class Canvas:
    def __init__(self, bg):
        self.w = self.h = W * SS
        self.px = bytearray(bg * (self.w * self.h))

    def _span(self, y, x0, x1, c):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        x, y, w, h = x * SS, y * SS, w * SS, h * SS
        for yy in range(y, y + h):
            self._span(yy, x, x + w - 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = int(rx * math.sqrt(1 - t * t))
            self._span(yy, cx - dx, cx + dx, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(int(x0 + (yy - y0) * (x1 - x0) / (y1 - y0)))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, nodes[i], nodes[i + 1], c)

    def line(self, x0, y0, x1, y1, wdt, c):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        r = max(1, wdt // 2)
        for i in range(steps + 1):
            t = i / steps
            self.circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, c)

    def curve(self, pts, wdt, c):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], wdt, c)

    def arc(self, cx, cy, rx, ry, a0, a1, wdt, c):
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], wdt, c)
            prev = p

    def png(self):
        # box-downsample SS x SS -> 1024x1024, then encode
        out = bytearray(W * H * 3)
        src = self.px
        sw = self.w
        for y in range(H):
            r0 = (2 * y) * sw * 3
            r1 = (2 * y + 1) * sw * 3
            o = y * W * 3
            for x in range(W):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
                out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
                out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
                o += 3
        raw = bytearray()
        stride = W * 3
        for y in range(H):
            raw.append(0)
            raw += out[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# --- palette ---------------------------------------------------------------
INK = (43, 36, 48)
ORANGE = (240, 145, 52)
ORANGE_D = (214, 110, 34)
CREAM = (255, 240, 214)
PINK = (244, 141, 160)
PINK_D = (224, 92, 122)
WHITE = (255, 252, 246)
GREY = (120, 116, 128)


def pawprint(c, cx, cy, s, ccol, flip=1):
    """One pawprint: big pad + four toes, s = pad radius."""
    c.ellipse(cx, cy, s, int(s * 0.82), ccol)
    for dx, dy, r in ((-1.15, -0.95, 0.42), (-0.42, -1.25, 0.46),
                      (0.38, -1.25, 0.46), (1.12, -0.92, 0.42)):
        c.circle(int(cx + flip * dx * s), int(cy + dy * s), max(2, int(r * s)), ccol)


def draw_cat(c, cx, ground, look=-1, paw_col=None, face_col=None, halo=True):
    """Sitting primly: paws together, chin up, eyes wide looking away.
    look=-1 looks left, +1 right. paw_col paints one front paw."""
    # tail curled around the side, tip in front
    tail = [(cx + 120, ground - 60), (cx + 205, ground - 38),
            (cx + 208, ground - 8), (cx + 190, ground + 12),
            (cx + 105, ground + 16)]
    c.curve(tail, 46, ORANGE)
    c.circle(cx + 108, ground + 15, 24, ORANGE_D)
    c.line(cx + 150, ground + 14, cx + 142, ground - 6, 12, ORANGE_D)
    # haunches + body
    c.ellipse(cx - 118, ground - 78, 86, 92, ORANGE)
    c.ellipse(cx + 118, ground - 78, 86, 92, ORANGE)
    c.ellipse(cx, ground - 185, 148, 195, ORANGE)
    c.ellipse(cx, ground - 150, 88, 150, CREAM)          # chest
    # body stripes
    for dy in (-300, -262, -224):
        c.line(cx - 138, ground + dy, cx - 104, ground + dy + 14, 13, ORANGE_D)
        c.line(cx + 138, ground + dy, cx + 104, ground + dy + 14, 13, ORANGE_D)
    # front legs together + paws
    for dx in (-46, 46):
        c.rect(cx + dx - 30, ground - 168, 60, 150, ORANGE)
        c.ellipse(cx + dx, ground - 12, 42, 26, CREAM)
        c.line(cx + dx - 13, ground - 30, cx + dx - 13, ground - 8, 5, GREY)
        c.line(cx + dx + 13, ground - 30, cx + dx + 13, ground - 8, 5, GREY)
    if paw_col:
        # the guilty paw: evidence colour all over one front paw
        px = cx - 46 if look < 0 else cx + 46
        c.ellipse(px, ground - 14, 43, 27, paw_col)
        c.circle(px - 26, ground - 34, 15, paw_col)
        c.circle(px + 4, ground - 42, 17, paw_col)
        c.circle(px + 30, ground - 32, 14, paw_col)
    # head
    hy = ground - 478
    # ears
    c.poly([(cx - 128, hy - 78), (cx - 148, hy - 212), (cx - 34, hy - 138)], ORANGE)
    c.poly([(cx + 128, hy - 78), (cx + 148, hy - 212), (cx + 34, hy - 138)], ORANGE)
    c.poly([(cx - 112, hy - 104), (cx - 124, hy - 184), (cx - 58, hy - 132)], PINK)
    c.poly([(cx + 112, hy - 104), (cx + 124, hy - 184), (cx + 58, hy - 132)], PINK)
    c.circle(cx, hy, 152, ORANGE)
    c.ellipse(cx - 118, hy + 62, 52, 66, ORANGE)         # cheek fluff
    c.ellipse(cx + 118, hy + 62, 52, 66, ORANGE)
    # forehead stripes
    for dx in (-52, 0, 52):
        c.line(cx + dx, hy - 146, cx + dx, hy - 104, 14, ORANGE_D)
    c.line(cx - 146, hy - 6, cx - 108, hy + 2, 11, ORANGE_D)
    c.line(cx + 146, hy - 6, cx + 108, hy + 2, 11, ORANGE_D)
    # muzzle
    c.ellipse(cx, hy + 78, 84, 58, CREAM)
    if face_col:
        # evidence dusted across the muzzle / nose bridge
        c.ellipse(cx + look * 18, hy + 44, 62, 40, face_col)
        c.circle(cx - 58, hy + 30, 20, face_col)
        c.circle(cx + 66, hy + 58, 17, face_col)
    # eyes: wide, pupils up and away from the evidence
    for dx in (-62, 62):
        c.ellipse(cx + dx, hy - 22, 34, 42, WHITE)
        c.circle(cx + dx - look * 13, hy - 42, 17, INK)
        c.circle(cx + dx - look * 18, hy - 50, 6, WHITE)
        # raised innocent brows
        c.arc(cx + dx, hy - 66, 38, 26, 200, 340, 9, ORANGE_D)
    # nose + tiny too-calm mouth
    c.poly([(cx - 17, hy + 52), (cx + 17, hy + 52), (cx, hy + 72)], PINK_D)
    c.arc(cx - 20, hy + 72, 20, 15, 15, 150, 7, INK)
    c.arc(cx + 20, hy + 72, 20, 15, 30, 165, 7, INK)
    # blush + whiskers
    c.ellipse(cx - 104, hy + 52, 26, 15, PINK)
    c.ellipse(cx + 104, hy + 52, 26, 15, PINK)
    for sgn in (-1, 1):
        for dy, tilt in ((34, -16), (56, 2), (78, 20)):
            c.line(cx + sgn * 62, hy + dy, cx + sgn * 196, hy + dy + tilt, 6, WHITE)
    if halo:
        c.arc(cx + 6, hy - 196, 86, 26, 0, 360, 15, (250, 205, 74))
    return hy


def draw_image():
    """Variant A: the birthday cake. A paw-shaped scoop is missing from
    the frosting, pink pawprints trail to the cat, whose nose and one
    paw are pink. The cat looks the other way, halo on straight."""
    c = Canvas((252, 238, 214))                       # warm wall
    c.rect(0, 742, 1024, 282, (64, 112, 116))         # teal floor
    c.rect(0, 742, 1024, 14, (48, 90, 94))
    for x in range(60, 1024, 170):                    # floor boards
        c.line(x, 770, x - 46, 1024, 6, (54, 98, 102))
    # bunting, quiet party hint
    cols = [(244, 141, 160), (250, 205, 74), (110, 190, 180), (244, 141, 160),
            (250, 205, 74), (110, 190, 180), (244, 141, 160)]
    c.arc(512, -330, 620, 430, 28, 152, 7, GREY)
    import math as _m
    for i, col in enumerate(cols):
        a = _m.radians(42 + i * 16)
        x = int(512 + 620 * _m.cos(a)); y = int(-330 + 430 * _m.sin(a))
        c.poly([(x - 34, y), (x + 34, y), (x, y + 62)], col)
    # cake stand + cake, left
    c.ellipse(272, 756, 218, 30, (210, 216, 222))
    c.rect(252, 756, 40, 74, (188, 196, 204))
    c.ellipse(272, 836, 104, 20, (188, 196, 204))
    c.rect(96, 560, 352, 188, (255, 248, 238))        # sponge layers
    c.rect(96, 640, 352, 26, PINK)
    c.rect(96, 560, 352, 44, PINK)                    # frosting top band
    for x in range(112, 448, 42):                     # frosting drips
        c.ellipse(x, 606, 20, 26, PINK)
    c.rect(132, 452, 280, 112, (255, 248, 238))
    c.rect(132, 452, 280, 40, PINK)
    for x in range(150, 412, 42):
        c.ellipse(x, 494, 19, 24, PINK)
    # cherries, one missing where the scoop is
    for x, y in ((176, 436), (244, 424), (312, 436)):
        c.circle(x, y, 21, (206, 44, 66))
        c.circle(x - 7, y - 7, 7, (255, 170, 180))
        c.line(x, y - 18, x + 12, y - 40, 6, (96, 140, 74))
    # THE SCOOP: a pawprint-shaped hole gouged in the top frosting,
    # sponge showing through, frosting smeared down the side
    pawprint(c, 378, 466, 40, (255, 248, 238))
    pawprint(c, 378, 466, 31, (238, 186, 128))
    c.ellipse(424, 540, 20, 58, PINK)
    c.circle(424, 602, 17, PINK)
    # pink pawprint trail: cake -> floor -> cat
    pawprint(c, 462, 806, 25, PINK_D, flip=1)
    pawprint(c, 536, 876, 27, PINK_D, flip=-1)
    pawprint(c, 604, 818, 25, PINK_D, flip=1)
    # the cat, prim and blameless, pink nose + pink paw
    draw_cat(c, 772, 884, look=-1, paw_col=PINK_D, face_col=None)
    c.ellipse(772 - 6, 884 - 478 + 40, 30, 20, PINK_D)   # frosting on nose
    c.circle(772 - 34, 884 - 478 + 58, 13, PINK_D)
    c.circle(772 + 8, 884 - 478 + 66, 10, PINK_D)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(draw_image().png())


if __name__ == "__main__":
    main()
