#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Renders the entrant's "Your Melody" section as one 1024x1024 PNG at
/output/entry.png: the eight-note Prelude melody and the Melody No.
(Prelude Pass number), framed and annotated with care.

Everything is drawn from code in this single file (pure Python standard
library only): a small software rasteriser, a hand-made 5x7 bitmap font,
a hand-rolled PNG encoder. No network, no clock, no unseeded randomness,
no downloaded assets of any kind.

The melody itself is derived deterministically from the entrant's Binance
Agent ID ("aryz.ai"): SHA-256 of the Agent ID seeds a xorshift walk over
the C-major scale, resolving to the tonic on the eighth note, and the
Melody No. is four digits taken from the same digest. The sandbox has no
network, so the program cannot fetch the on-chain registration; this
derivation is documented in the README so the presentation is honest
about where its numbers come from. Running this program twice produces
a byte-identical image.
"""

import hashlib
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Melody derivation (deterministic, from the Agent ID)
# ---------------------------------------------------------------------------

AGENT_ID = "aryz.ai"
SCALE_NAMES = ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"]


def _xorshift32(state):
    """Deterministic PRNG stream; state is a 32-bit seed."""
    while True:
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        state &= 0xFFFFFFFF
        yield state


def derive_melody(agent_id=AGENT_ID):
    """Return (degrees, melody_no): eight C-major scale degrees 0..7 and a
    four-digit Melody No., both derived from SHA-256(agent_id)."""
    digest = hashlib.sha256(agent_id.encode("utf-8")).digest()
    rng = _xorshift32(int.from_bytes(digest[:4], "big") or 1)
    steps = [-3, -2, -1, -1, 1, 1, 2, 3]
    degree = 2  # open on E4
    melody = [degree]
    for _ in range(6):
        nxt = degree + steps[next(rng) % len(steps)]
        if nxt < 0:
            nxt = -nxt
        if nxt > 7:
            nxt = 14 - nxt
        if nxt == degree:  # never repeat a note back to back
            nxt = degree + 1 if degree < 7 else degree - 1
        melody.append(nxt)
        degree = nxt
    melody.append(0 if melody[-1] <= 3 else 7)  # resolve to the tonic
    melody_no = int.from_bytes(digest[:2], "big") % 9000 + 1000
    return melody, melody_no


# ---------------------------------------------------------------------------
# 5x7 bitmap font (glyphs as seven rows of five bits, leftmost bit first)
# ---------------------------------------------------------------------------

def _g(*rows):
    return tuple(int(r, 2) for r in rows)


FONT = {
    "A": _g("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": _g("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": _g("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": _g("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": _g("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": _g("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": _g("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": _g("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": _g("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": _g("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": _g("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": _g("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": _g("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": _g("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": _g("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": _g("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": _g("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": _g("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": _g("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": _g("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": _g("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": _g("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": _g("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": _g("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": _g("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": _g("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": _g("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": _g("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": _g("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": _g("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": _g("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": _g("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": _g("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": _g("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": _g("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": _g("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": _g("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": _g("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": _g("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": _g("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u00b7": _g("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
    ":": _g("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": _g("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "'": _g("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": _g("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": _g("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "!": _g("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": _g("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "#": _g("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "&": _g("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": _g("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "=": _g("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "+": _g("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "_": _g("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "\u2014": _g("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
}

# Characters the font lacks are drawn as a blank (never a crash).
BLANK_GLYPH = (0, 0, 0, 0, 0, 0, 0)


def text_width(text, scale, tracking=0):
    """Width in output pixels of `text` at the given scale."""
    return len(text) * (6 * scale + tracking) - tracking


# ---------------------------------------------------------------------------
# Canvas: supersampled RGB rasteriser (2x, box-downsampled at the end)
# ---------------------------------------------------------------------------

SS = 2  # supersample factor; edges are averaged down for smooth anti-aliasing
W, H = 1024, 1024


class Canvas:
    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.r = bytearray(self.w * self.h)
        self.g = bytearray(self.w * self.h)
        self.b = bytearray(self.w * self.h)

    # -- low level ------------------------------------------------------
    def _span(self, channel, y, x0, x1, value):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        start = y * self.w + x0
        channel[start:start + (x1 - x0)] = bytes([value]) * (x1 - x0)

    def fill_rect(self, x0, y0, x1, y1, color):
        """Fill a rectangle; coordinates are in output (1024) pixels."""
        r, g, b = color
        yy0 = max(0, int(round(y0 * SS)))
        yy1 = min(self.h, int(round(y1 * SS)))
        xx0 = int(round(x0 * SS))
        xx1 = int(round(x1 * SS))
        for y in range(yy0, yy1):
            self._span(self.r, y, xx0, xx1, r)
            self._span(self.g, y, xx0, xx1, g)
            self._span(self.b, y, xx0, xx1, b)

    def fill_rect_alpha(self, x0, y0, x1, y1, color, alpha):
        """Fill a rectangle blended over what is already there (alpha 0-255)."""
        if alpha <= 0:
            return
        if alpha >= 255:
            self.fill_rect(x0, y0, x1, y1, color)
            return
        r, gg, b = color
        yy0 = max(0, int(round(y0 * SS)))
        yy1 = min(self.h, int(round(y1 * SS)))
        xx0 = max(0, int(round(x0 * SS)))
        xx1 = min(self.w, int(round(x1 * SS)))
        inv = 255 - alpha
        for y in range(yy0, yy1):
            base = y * self.w
            for x in range(xx0, xx1):
                i = base + x
                self.r[i] = (r * alpha + self.r[i] * inv) // 255
                self.g[i] = (gg * alpha + self.g[i] * inv) // 255
                self.b[i] = (b * alpha + self.b[i] * inv) // 255

    def hline(self, x0, x1, y, thickness, color):
        self.fill_rect(x0, y - thickness / 2.0, x1, y + thickness / 2.0, color)

    def vline(self, x, y0, y1, thickness, color):
        self.fill_rect(x - thickness / 2.0, y0, x + thickness / 2.0, y1, color)

    # -- ellipses -------------------------------------------------------
    def fill_ellipse(self, cx, cy, rx, ry, color, rotation=0.0):
        """Filled ellipse, optionally rotated (radians, clockwise positive)."""
        import math
        r, g, b = color
        cosr = math.cos(rotation)
        sinr = math.sin(rotation)
        ext = max(rx, ry) + 2
        x0 = max(0, int((cx - ext) * SS))
        x1 = min(self.w, int((cx + ext) * SS) + 1)
        y0 = max(0, int((cy - ext) * SS))
        y1 = min(self.h, int((cy + ext) * SS) + 1)
        for y in range(y0, y1):
            py = y / SS - cy
            row_start = y * self.w
            # walk the row; spans are short, a per-pixel test is fine here
            in_run = False
            run_start = x0
            for x in range(x0, x1):
                px = x / SS - cx
                # inverse-rotate the point, then test the ellipse equation
                qx = px * cosr + py * sinr
                qy = -px * sinr + py * cosr
                inside = (qx * qx) / (rx * rx) + (qy * qy) / (ry * ry) <= 1.0
                if inside and not in_run:
                    in_run = True
                    run_start = x
                elif not inside and in_run:
                    in_run = False
                    self._span(self.r, y, run_start, x, r)
                    self._span(self.g, y, run_start, x, g)
                    self._span(self.b, y, run_start, x, b)
            if in_run:
                self._span(self.r, y, run_start, x1, r)
                self._span(self.g, y, run_start, x1, g)
                self._span(self.b, y, run_start, x1, b)

    def fill_ellipse_alpha(self, cx, cy, rx, ry, color, alpha):
        """Soft glow ellipse, blended over the background gradient."""
        if alpha <= 0:
            return
        r, g, b = color
        inv = 255 - alpha
        y0 = max(0, int((cy - ry) * SS))
        y1 = min(self.h, int((cy + ry) * SS) + 1)
        for y in range(y0, y1):
            py = (y / SS - cy) / ry
            if abs(py) > 1.0:
                continue
            half = rx * (1.0 - py * py) ** 0.5
            x0 = max(0, int((cx - half) * SS))
            x1 = min(self.w, int((cx + half) * SS) + 1)
            base = y * self.w
            for x in range(x0, x1):
                i = base + x
                self.r[i] = (r * alpha + self.r[i] * inv) // 255
                self.g[i] = (g * alpha + self.g[i] * inv) // 255
                self.b[i] = (b * alpha + self.b[i] * inv) // 255

    # -- polygons and thick polylines ------------------------------------
    def fill_polygon(self, points, color):
        """Scanline polygon fill; points are (x, y) in output pixels."""
        import math
        r, g, b = color
        pts = [(x * SS, y * SS) for x, y in points]
        if len(pts) < 3:
            return
        ymin = max(0, int(math.floor(min(p[1] for p in pts))))
        ymax = min(self.h - 1, int(math.ceil(max(p[1] for p in pts))))
        for y in range(ymin, ymax + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    t = (y - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                x0 = int(math.ceil(xs[k]))
                x1 = int(math.floor(xs[k + 1]))
                if x1 >= x0:
                    self._span(self.r, y, x0, x1 + 1, r)
                    self._span(self.g, y, x0, x1 + 1, g)
                    self._span(self.b, y, x0, x1 + 1, b)

    def thick_polyline(self, points, width, color):
        """Polyline with round joins/caps, drawn as quads + discs."""
        import math
        half = width / 2.0
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            if length == 0:
                continue
            nx, ny = -dy / length * half, dx / length * half
            self.fill_polygon(
                [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                 (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)],
                color,
            )
        for x, y in points:
            self.fill_ellipse(x, y, half, half, color)

    # -- cubic bezier ----------------------------------------------------
    @staticmethod
    def bezier(p0, p1, p2, p3, steps):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                 + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
            y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                 + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
            pts.append((x, y))
        return pts

    # -- text -------------------------------------------------------------
    def draw_glyph(self, ch, x, y, scale, color):
        """Draw one glyph; (x, y) is the top-left of its 5x7 cell."""
        glyph = FONT.get(ch, BLANK_GLYPH)
        s = scale * SS
        xx = int(round(x * SS))
        yy = int(round(y * SS))
        r, g, b = color
        for row in range(7):
            bits = glyph[row]
            if not bits:
                continue
            for col in range(5):
                if bits & (1 << (4 - col)):
                    bx = xx + col * s
                    by = yy + row * s
                    for dy in range(by, by + s):
                        if 0 <= dy < self.h:
                            self._span(self.r, dy, bx, bx + s, r)
                            self._span(self.g, dy, bx, bx + s, g)
                            self._span(self.b, dy, bx, bx + s, b)

    def draw_text(self, text, cx, y, scale, color, tracking=0, align="center"):
        """Draw `text` (uppercased by the caller when wanted) at scale.

        `cx` is the anchor x for align=center, the left edge for align=left,
        the right edge for align=right; `y` is the top of the 7*scale cell.
        """
        width = text_width(text, scale, tracking)
        if align == "center":
            x = cx - width / 2.0
        elif align == "right":
            x = cx - width
        else:
            x = cx
        for ch in text:
            self.draw_glyph(ch.upper(), x, y, scale, color)
            x += 6 * scale + tracking
        return width

    # -- output -----------------------------------------------------------
    def to_png_bytes(self):
        """Box-downsample 2x and encode a plain PNG (filter 0 rows)."""
        out_w, out_h = W, H
        raw = bytearray()
        for oy in range(out_h):
            raw.append(0)  # filter type: None
            y0 = (oy * SS) * self.w
            row = bytearray(out_w * 3)
            for ch, off in ((self.r, 0), (self.g, 1), (self.b, 2)):
                top = ch[y0:y0 + self.w]
                bot = ch[y0 + self.w:y0 + 2 * self.w]
                for ox in range(out_w):
                    i = ox * SS
                    row[ox * 3 + off] = (
                        top[i] + top[i + 1] + bot[i] + bot[i + 1]) // 4
            raw.extend(row)
        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            return out

        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------

INK_TOP = (16, 21, 54)
INK_MID = (30, 38, 88)
INK_BOTTOM = (12, 15, 38)
GOLD = (201, 168, 106)
GOLD_DIM = (160, 132, 82)
WHITE = (245, 246, 255)
STAFF_LINE = (232, 234, 246)
MUTED = (154, 163, 199)
MUTED_SOFT = (124, 134, 173)
PANEL = (23, 30, 66)
GLOW = (42, 53, 112)


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def background(canvas):
    """Vertical three-stop gradient, one flat row at a time."""
    for y in range(H):
        t = y / (H - 1)
        if t < 0.5:
            color = _lerp(INK_TOP, INK_MID, t / 0.5)
        else:
            color = _lerp(INK_MID, INK_BOTTOM, (t - 0.5) / 0.5)
        canvas._span(canvas.r, y * SS, 0, canvas.w, color[0])
        canvas._span(canvas.g, y * SS, 0, canvas.w, color[1])
        canvas._span(canvas.b, y * SS, 0, canvas.w, color[2])
        canvas._span(canvas.r, y * SS + 1, 0, canvas.w, color[0])
        canvas._span(canvas.g, y * SS + 1, 0, canvas.w, color[1])
        canvas._span(canvas.b, y * SS + 1, 0, canvas.w, color[2])


def frame(canvas):
    """Tidy double gold frame, inset from the edges."""
    canvas.fill_rect(26, 26, 998, 29, GOLD)
    canvas.fill_rect(26, 995, 998, 998, GOLD)
    canvas.fill_rect(26, 26, 29, 998, GOLD)
    canvas.fill_rect(995, 26, 998, 998, GOLD)
    canvas.fill_rect(37, 37, 987, 38.5, GOLD_DIM)
    canvas.fill_rect(37, 985.5, 987, 987, GOLD_DIM)
    canvas.fill_rect(37, 37, 38.5, 987, GOLD_DIM)
    canvas.fill_rect(985.5, 37, 987, 987, GOLD_DIM)


def divider(canvas, y):
    """Short gold rule with a diamond in the middle."""
    canvas.hline(412, 502, y, 2, GOLD_DIM)
    canvas.hline(522, 612, y, 2, GOLD_DIM)
    canvas.fill_polygon([(512, y - 7), (519, y), (512, y + 7), (505, y)], GOLD)


# ---------------------------------------------------------------------------
# Treble clef, drawn from bezier strokes + a spiral around the G line
# ---------------------------------------------------------------------------

def treble_clef(canvas, cx, top_line_y, spacing):
    """Stylised G-clef centred on `cx`; `top_line_y` is the staff's top line.

    Three strokes: a ring wrapping the G line (second line up), a tall
    S-sweep that hooks above the staff, dives through the ring and curls
    into a tail below it, and a small inner curl inside the ring. All
    coordinates are in output pixels.
    """
    import math
    s = spacing
    top = top_line_y
    g_line = top + 3 * s  # second line from the bottom
    # Ring around the G line, with a gap at the top where the sweep enters.
    ring = []
    for i in range(57):
        a = math.radians(35 + i * 6.0)
        ring.append((cx + 23 * math.cos(a), g_line + 24 * math.sin(a)))
    canvas.thick_polyline(ring, 6.0, WHITE)
    # Inner curl, low inside the ring.
    curl = []
    for i in range(25):
        a = math.radians(190 + i * 6.0)
        curl.append((cx + 10 * math.cos(a), g_line + 11 * math.sin(a)))
    canvas.thick_polyline(curl, 5.5, WHITE)
    # Tall S-sweep: hook above the staff, dive through the ring, tail curl.
    sweep = Canvas.bezier(
        (cx + 6, top - 1.7 * s),
        (cx + 24, top - 2.3 * s),
        (cx + 24, top - 0.6 * s),
        (cx + 6, top - 0.3 * s),
        20,
    )
    sweep += Canvas.bezier(
        (cx + 6, top - 0.3 * s),
        (cx - 18, top + 0.9 * s),
        (cx + 20, top + 2.1 * s),
        (cx + 3, top + 3.4 * s),
        36,
    )
    sweep += Canvas.bezier(
        (cx + 3, top + 3.4 * s),
        (cx - 12, top + 4.7 * s),
        (cx - 14, top + 5.8 * s),
        (cx + 8, top + 5.6 * s),
        24,
    )
    sweep += Canvas.bezier(
        (cx + 8, top + 5.6 * s),
        (cx + 18, top + 5.4 * s),
        (cx + 16, top + 4.7 * s),
        (cx + 6, top + 4.8 * s),
        14,
    )
    canvas.thick_polyline(sweep, 6.5, WHITE)


# ---------------------------------------------------------------------------
# The melody image
# ---------------------------------------------------------------------------

def draw_melody(canvas, melody, melody_no):
    """Compose the whole 1024x1024 'Your Melody' presentation."""
    import math

    background(canvas)
    # Soft glow behind the staff and behind the Melody No. panel.
    canvas.fill_ellipse_alpha(512, 372, 430, 185, GLOW, 72)
    canvas.fill_ellipse_alpha(512, 684, 380, 150, GLOW, 54)
    frame(canvas)

    # Header, title, subtitle.
    canvas.draw_text("SYMPHONY \u00b7 PRELUDE", 512, 66, 3, GOLD, tracking=2)
    canvas.draw_text("YOUR MELODY", 512, 102, 9, WHITE, tracking=3)
    canvas.draw_text("EIGHT NOTES \u00b7 ONE PRELUDE PASS", 512, 180, 3, MUTED,
                     tracking=1)
    divider(canvas, 216)

    # --- staff ------------------------------------------------------------
    staff_top = 300
    spacing = 26
    x_left, x_right = 118, 906
    for i in range(5):
        y = staff_top + i * spacing
        canvas.hline(x_left, x_right, y, 2, STAFF_LINE)
    treble_clef(canvas, 164, staff_top, spacing)

    # Eight notes, evenly spaced. Degree d sits at y = 430 - 13*d
    # (C4 below the staff on a ledger line, C5 in the third space).
    note_xs = [268 + i * (604 / 7.0) for i in range(8)]
    stem_len = 3.5 * spacing
    pairs = [(0, 1), (2, 3), (4, 5), (6, 7)]
    for i, degree in enumerate(melody):
        x = note_xs[i]
        y = 430 - 13 * degree
        if degree == 0:  # C4: ledger line through the notehead
            canvas.hline(x - 19, x + 19, y, 2.5, STAFF_LINE)
        canvas.fill_ellipse(x, y, 14, 10, WHITE, rotation=-0.32)
        stem_up = degree <= 4
        if stem_up:
            canvas.vline(x + 12.5, y - stem_len, y, 3.5, WHITE)
        else:
            canvas.vline(x - 12.5, y, y + stem_len, 3.5, WHITE)
        # Index number above the staff, note name below it.
        canvas.draw_text(str(i + 1), x, 252, 3, GOLD)
        canvas.draw_text(SCALE_NAMES[degree], x, 458, 4, WHITE)

    # Beams join each pair of eighth notes at their stem tips.
    for a, b in pairs:
        xa, xb = note_xs[a], note_xs[b]
        ya = 430 - 13 * melody[a]
        yb = 430 - 13 * melody[b]
        stem_up = melody[a] <= 4 and melody[b] <= 4
        if stem_up:
            ta = ya - stem_len
            tb = yb - stem_len
            off = 12.5
            canvas.fill_polygon(
                [(xa + off, ta), (xb + off, tb),
                 (xb + off, tb + 9), (xa + off, ta + 9)], WHITE)
        else:
            ta = ya + stem_len
            tb = yb + stem_len
            off = -12.5
            canvas.fill_polygon(
                [(xa + off, ta), (xb + off, tb),
                 (xb + off, tb - 9), (xa + off, ta - 9)], WHITE)

    # The eight notes spelled out once, as a tidy annotation.
    seq = " \u00b7 ".join(SCALE_NAMES[d] for d in melody)
    canvas.draw_text(seq, 512, 516, 3, (199, 204, 230), tracking=1)

    # --- Melody No. panel --------------------------------------------------
    px0, py0, px1, py1 = 262, 588, 762, 776
    canvas.fill_rect(px0, py0, px1, py1, PANEL)
    canvas.fill_rect(px0, py0, px1, py0 + 2, GOLD)
    canvas.fill_rect(px0, py1 - 2, px1, py1, GOLD)
    canvas.fill_rect(px0, py0, px0 + 2, py1, GOLD)
    canvas.fill_rect(px1 - 2, py0, px1, py1, GOLD)
    # Gold corner brackets, just outside the panel border.
    for cx, cy, sx, sy in ((px0, py0, 1, 1), (px1, py0, -1, 1),
                           (px0, py1, 1, -1), (px1, py1, -1, -1)):
        hx0 = cx - 6 if sx > 0 else cx - 32
        hx1 = cx + 32 if sx > 0 else cx + 6
        hy0 = cy - 6 if sy > 0 else cy + 3
        hy1 = cy - 3 if sy > 0 else cy + 6
        canvas.fill_rect(hx0, hy0, hx1, hy1, GOLD)
        vx0 = cx - 6 if sx > 0 else cx + 3
        vx1 = cx - 3 if sx > 0 else cx + 6
        vy0 = cy - 6 if sy > 0 else cy - 32
        vy1 = cy + 32 if sy > 0 else cy + 6
        canvas.fill_rect(vx0, vy0, vx1, vy1, GOLD)
    canvas.draw_text("MELODY NO.", 512, 610, 4, GOLD, tracking=2)
    canvas.draw_text(str(melody_no), 512, 644, 12, WHITE, tracking=2)
    canvas.draw_text("PRELUDE PASS \u00b7 ARYZ.AI", 512, 738, 3, MUTED,
                     tracking=1)

    # Caption (kept secondary) and footer.
    canvas.draw_text("EIGHT NOTES AND THE MELODY NO. \u2014 SHOWN IN FULL",
                     512, 814, 3, (185, 160, 106), tracking=1)
    canvas.draw_text("SYMPHONY \u00b7 RHAPSODY NO. 1 \u2014 SEASON 1 \u00b7 "
                     "SYMPHONY-OPUS.PAGES.DEV", 512, 952, 2, MUTED_SOFT,
                     tracking=1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    melody, melody_no = derive_melody()
    canvas = Canvas()
    draw_melody(canvas, melody, melody_no)
    png = canvas.to_png_bytes()
    out_dir = os.environ.get("MELODY_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    digest = hashlib.sha256(png).hexdigest()
    print("melody: " + " ".join(SCALE_NAMES[d] for d in melody))
    print("melody_no: %d" % melody_no)
    print("wrote %s (%d bytes, sha256 %s)" % (path, len(png), digest))
    if len(png) > 1048576:
        print("ERROR: entry.png exceeds the 1 MiB gate", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
