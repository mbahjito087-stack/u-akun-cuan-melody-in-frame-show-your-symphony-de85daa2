#!/usr/bin/env python3
"""Melody in Frame - SYMPHONY Prelude Notes card renderer.

Pure standard library. Renders a 1024x1024 PNG of the entrant's
"Your Melody" section: eight Prelude notes on a treble staff with the
Melody No, framed as a concert-program card. Deterministic: the same
bytes on every run, no time, no randomness, no file reads.

Melody (eight notes, two 4/4 bars, all quarters):
    G4  A4  C5  D5 | E5  D5  C5  A4        Melody No. 042
"""

import os
import struct
import sys
import zlib
from binascii import crc32

OUT = os.environ.get("OUTPUT_PATH", "/output/entry.png")
W, H = 1024, 1024
SS = 2                      # supersample factor; canvas is 2048x2048
CW, CH = W * SS, H * SS

# ---------------------------------------------------------------- palette
PAPER = (247, 241, 227)     # ivory concert-program paper
PAPER2 = (239, 232, 212)    # faintly deeper ivory panel
INK = (27, 42, 74)          # deep navy ink
INK_SOFT = (74, 84, 110)    # softer navy for small text
GOLD = (176, 141, 46)       # frame gold
GOLD_DK = (138, 108, 30)    # darker gold for small caps
GOLD_LT = (203, 164, 41)    # bright gold accent
BURG = (140, 47, 57)        # burgundy accent for the Melody No
KEY_GOLD = (233, 215, 151)  # highlighted piano key
KEY_GOLD_DK = (191, 159, 75)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells. '#' = ink, '.' = empty.
FONT = {
    'A': ("..#..", ".#.#.", "#...#", "#...#", "#####", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '\u00b7': (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
}
ADV = 6  # glyph advance in font units (5 + 1 spacing)


def text_width(text, scale, tracking=0):
    """Width in canvas pixels of text at the given scale."""
    n = len(text)
    if n == 0:
        return 0
    return n * ADV * scale + (n - 1) * tracking - scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        r, g, b = bg
        self.buf[0::3] = bytes([r]) * (w * h)
        self.buf[1::3] = bytes([g]) * (w * h)
        self.buf[2::3] = bytes([b]) * (w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            n = (x1 - x0) * 3
            self.buf[i:i + n] = bytes((r, g, b)) * (x1 - x0)

    def hline(self, x0, x1, y, w, color):
        self.rect(x0, y - w // 2, x1, y - w // 2 + w, color)

    def vline(self, x, y0, y1, w, color):
        self.rect(x - w // 2, y0, x - w // 2 + w, y1, color)

    def disc(self, cx, cy, r, color):
        """Filled circle."""
        r2 = r * r
        for dy in range(-r, r + 1):
            dx = int((r2 - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        """Filled axis-aligned ellipse."""
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            dx = int(rx * (t ** 0.5)) if t > 0 else 0
            self.rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, color)

    def ring(self, cx, cy, rx, ry, w, color):
        """Ellipse outline of thickness w, sampled densely."""
        self.arc(cx, cy, rx, ry, 0.0, 2 * math.pi, w, color)

    def arc(self, cx, cy, rx, ry, a0, a1, w, color):
        """Partial ellipse outline from angle a0 to a1 (radians)."""
        import math
        steps = max(24, int(abs(a1 - a0) * max(rx, ry)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.disc(x, y, max(1, w // 2), color)

    def line(self, x0, y0, x1, y1, w, color):
        """Thick line via discs along Bresenham steps."""
        dx = abs(x1 - x0); dy = abs(y1 - y0)
        steps = max(dx, dy, 1)
        r = max(1, w // 2)
        for i in range(steps + 1):
            t = i / steps
            x = int(round(x0 + (x1 - x0) * t))
            y = int(round(y0 + (y1 - y0) * t))
            self.disc(x, y, r, color)

    def polygon(self, pts, color):
        """Filled polygon, scanline fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = min(ys), max(ys)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, ya = pts[i]
                x1, yb = pts[(i + 1) % n]
                if ya == yb:
                    continue
                if (ya <= y < yb) or (yb <= y < ya):
                    t = (y - ya) / (yb - ya)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, int(xs[j + 1]) + 1, y + 1, color)

    def text(self, x, y, s, scale, color, align="left", tracking=0):
        """Draw text; (x, y) is the top-left for align=left, or the top
        centre for align=center. y is the top of the cap height."""
        s = s.upper()
        w = text_width(s, scale, tracking)
        if align == "center":
            x = x - w // 2
        elif align == "right":
            x = x - w
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[' '])
            for row in range(7):
                line = g[row]
                for col in range(5):
                    if line[col] == '#':
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + (col + 1) * scale, y + (row + 1) * scale,
                                  color)
            cx += ADV * scale + tracking
        return w

    def diamond(self, cx, cy, r, color):
        self.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], color)


def downsample(src, w, h):
    """Box-average 2x2 blocks of an SS=2 canvas to the final image."""
    out = bytearray(w * h * 3)
    sw = w * 2
    for y in range(h):
        for x in range(w):
            r = g = b = 0
            for dy in (0, 1):
                base = ((2 * y + dy) * sw + 2 * x) * 3
                for dx in (0, 1):
                    i = base + dx * 3
                    r += src[i]; g += src[i + 1]; b += src[i + 2]
            j = (y * w + x) * 3
            out[j] = (r + 2) // 4; out[j + 1] = (g + 2) // 4; out[j + 2] = (b + 2) // 4
    return bytes(out)


def write_png(path, rgb, w, h):
    """Minimal PNG writer: 8-bit RGB, filter 0, zlib level 9."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- drawing
import math

# Melody: (name, pitch step above E4) — treble staff, bottom line E4 = 0.
# One diatonic step = half the staff-line spacing.
MELODY = [
    ("G4", 2), ("A4", 3), ("C5", 5), ("D5", 6),
    ("E5", 7), ("D5", 6), ("C5", 5), ("A4", 3),
]
MELODY_NO = "042"


def frame(c):
    # Double gold frame with corner diamonds.
    c.rect(52, 52, CW - 52, 58, GOLD)
    c.rect(52, CH - 58, CW - 52, CH - 52, GOLD)
    c.rect(52, 52, 58, CH - 52, GOLD)
    c.rect(CW - 58, 52, CW - 52, CH - 52, GOLD)
    c.rect(80, 80, CW - 80, 83, GOLD)
    c.rect(80, CH - 83, CW - 80, CH - 80, GOLD)
    c.rect(80, 80, 83, CH - 80, GOLD)
    c.rect(CW - 83, 80, CW - 80, CH - 80, GOLD)
    for (x, y) in ((80, 80), (CW - 80, 80), (80, CH - 80), (CW - 80, CH - 80)):
        c.diamond(x, y, 12, GOLD)


def header(c):
    c.text(CW // 2, 150, "SYMPHONY", 9, GOLD_DK, align="center", tracking=12)
    c.hline(620, 1428, 252, 4, GOLD)
    c.diamond(CW // 2, 252, 11, GOLD)
    c.text(CW // 2, 300, "YOUR MELODY", 22, INK, align="center", tracking=8)
    c.hline(824, 1224, 490, 3, GOLD_LT)
    c.diamond(CW // 2, 490, 8, GOLD)


def melody_no_block(c):
    c.text(CW // 2, 530, "MELODY No.", 14, GOLD_DK, align="center", tracking=6)
    c.text(CW // 2, 660, MELODY_NO, 36, INK, align="center", tracking=4)
    c.hline(400, 660, 786, 4, GOLD)
    c.hline(1388, 1648, 786, 4, GOLD)
    c.diamond(672, 786, 9, GOLD)
    c.diamond(1376, 786, 9, GOLD)
    c.text(CW // 2, 955, "PRELUDE PASS \u00b7 EIGHT NOTES", 10, GOLD_DK,
           align="center", tracking=4)


def treble_clef(c, cx, top, bottom):
    """Stylised treble clef: a leaning spine, a top hook, a spiral
    wrapping the G line (second line from the bottom), and a tail
    sweeping below the staff."""
    g_line = bottom - 48  # second line from the bottom (G4)
    # Spine, leaning slightly right as it descends.
    c.line(cx - 4, top - 64, cx + 10, bottom + 130, 8, INK)
    # Top hook: an open curl above the staff.
    c.arc(cx - 2, top - 6, 26, 34, math.radians(100), math.radians(460), 8, INK)
    # Main spiral around the G line: outer sweep plus inner curl,
    # both left open where the stroke enters, like a real G clef.
    c.arc(cx + 6, g_line, 46, 54, math.radians(170), math.radians(485), 8, INK)
    c.arc(cx + 6, g_line, 24, 28, math.radians(140), math.radians(420), 7, INK)
    # Tail sweeping down-left below the staff.
    c.line(cx + 4, bottom + 24, cx - 14, bottom + 104, 8, INK)
    c.disc(cx - 16, bottom + 108, 9, INK)


def notehead(c, cx, cy):
    """Filled notehead, tilted -18 degrees."""
    rx, ry, rot = 30, 21, math.radians(-18)
    pts = []
    for i in range(20):
        a = 2 * math.pi * i / 20
        x = rx * math.cos(a)
        y = ry * math.sin(a)
        pts.append((int(cx + x * math.cos(rot) - y * math.sin(rot)),
                    int(cy + x * math.sin(rot) + y * math.cos(rot))))
    c.polygon(pts, INK)


def staff_and_notes(c):
    top, spacing = 1120, 48
    bottom = top + 4 * spacing
    x0, x1 = 220, 1828
    # Five staff lines.
    for i in range(5):
        c.hline(x0, x1, top + i * spacing, 4, INK)
    treble_clef(c, 330, top, bottom)
    # Time signature 4/4.
    c.text(470, top + 8, "4", 13, INK, align="center")
    c.text(470, top + 104, "4", 13, INK, align="center")
    # Notes.
    step = spacing // 2
    xs = [580 + i * 164 for i in range(8)]
    for (name, pstep), x in zip(MELODY, xs):
        cy = bottom - pstep * step
        notehead(c, x, cy)
        # Stem up from the notehead's right edge.
        c.vline(x + 26, cy - 168, cy - 4, 6, INK)
        # Note name beneath the staff.
        c.text(x, bottom + 68, name, 8, INK_SOFT, align="center", tracking=1)
    # Bar line after the fourth note, final double bar at the end.
    c.vline((xs[3] + xs[4]) // 2, top, bottom, 4, INK)
    c.vline(1800, top, bottom, 4, INK)
    c.rect(1812, top, 1828, bottom, INK)
    # Note sequence, one line.
    seq = "\u00b7".join(n for n, _ in MELODY)
    c.text(CW // 2, 1470, seq, 10, INK_SOFT, align="center", tracking=2)


def piano_strip(c):
    y0, y1 = 1580, 1760
    x0 = 200
    kw = 235
    # White keys C D E F G A B; highlight the keys the melody uses.
    used = {0, 1, 2, 4, 5}  # C D E G A
    for i in range(7):
        x = x0 + i * kw
        fill = KEY_GOLD if i in used else PAPER
        c.rect(x + 2, y0, x + kw - 2, y1, fill)
        c.rect(x, y0, x + 3, y1, INK)
        c.rect(x + kw - 3, y0, x + kw, y1, INK)
        c.text(x + kw // 2, y1 - 44, "CDEFGAB"[i], 7, INK_SOFT, align="center")
    c.rect(x0, y0, x0 + 3, y1, INK)
    c.rect(x0 + 7 * kw - 3, y0, x0 + 7 * kw, y1, INK)
    c.hline(x0, x0 + 7 * kw, y0, 4, INK)
    c.hline(x0, x0 + 7 * kw, y1, 4, INK)
    # Black keys after C, D, F, G, A.
    for i in (0, 1, 3, 4, 5):
        bx = x0 + (i + 1) * kw
        c.rect(bx - 70, y0, bx + 70, y0 + 105, INK)


def footer(c):
    c.text(CW // 2, 1860, "SYMPHONY PRELUDE \u00b7 MAKE.FUN", 10, GOLD_DK,
           align="center", tracking=5)


def render():
    c = Canvas(CW, CH, PAPER)
    frame(c)
    header(c)
    melody_no_block(c)
    staff_and_notes(c)
    piano_strip(c)
    footer(c)
    return downsample(c.buf, W, H)


def main():
    rgb = render()
    n = write_png(OUT, rgb, W, H)
    import hashlib
    sha = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (OUT, n, sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
