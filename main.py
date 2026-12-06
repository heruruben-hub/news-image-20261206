#!/usr/bin/env python3
"""News Image 6 December 2026.

Draws a one-page newspaper front page summarising the day's world news
as a 1024x1024 PNG.  Standard library only: the PNG encoder and the
5x7 bitmap font below are written from scratch for this entry.
"""

import os
import struct
import textwrap
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- font
# Each glyph is seven rows of five pixels, '#' meaning ink.
_GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
}


def text_width(text, scale):
    """Pixel width of a single line of text at the given scale."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


# -------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour * (width * height))

    def set_pixel(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.width, x + w), min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.pixels[i:i + len(row)] = row

    def frame(self, x, y, w, h, colour, thickness=2):
        self.rect(x, y, w, thickness, colour)
        self.rect(x, y + h - thickness, w, thickness, colour)
        self.rect(x, y, thickness, h, colour)
        self.rect(x + w - thickness, y, thickness, h, colour)

    def circle(self, cx, cy, radius, colour):
        r2 = radius * radius
        for yy in range(cy - radius, cy + radius + 1):
            dy = yy - cy
            span = int((r2 - dy * dy) ** 0.5) if dy * dy <= r2 else 0
            self.rect(cx - span, yy, 2 * span + 1, 1, colour)

    def ring(self, cx, cy, radius, colour, thickness=3):
        for step in range(720):
            import math
            angle = step * math.pi / 360.0
            for t in range(thickness):
                r = radius - t
                self.set_pixel(int(cx + r * math.cos(angle)),
                               int(cy + r * math.sin(angle)), colour)

    def line(self, x0, y0, x1, y1, colour, thickness=2):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s // steps
            y = y0 + (y1 - y0) * s // steps
            self.rect(x, y, thickness, thickness, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        for yy in range(min(ys), max(ys) + 1):
            nodes = []
            for i in range(len(points)):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % len(points)]
                if y0 == y1:
                    continue
                if min(y0, y1) <= yy < max(y0, y1):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(int(nodes[i]), yy,
                          max(1, int(nodes[i + 1]) - int(nodes[i])), 1, colour)

    def text(self, x, y, text, scale, colour, bold=False):
        cx = x
        for ch in text.upper():
            glyph = _GLYPHS.get(ch, _GLYPHS["?"])
            for row_i, row in enumerate(glyph):
                for col_i, mark in enumerate(row):
                    if mark == "#":
                        px = cx + col_i * scale
                        py = y + row_i * scale
                        self.rect(px, py, scale, scale, colour)
                        if bold:
                            self.rect(px + max(1, scale // 3), py,
                                      scale, scale, colour)
            cx += 6 * scale
        return cx

    def centred(self, y, text, scale, colour, bold=False):
        x = (self.width - text_width(text, scale)) // 2
        if bold:
            x -= max(1, scale // 3)
        self.text(x, y, text, scale, colour, bold=bold)

    def wrapped(self, x, y, text, scale, colour, max_chars,
                line_height, bold=False):
        lines = textwrap.wrap(text.upper(), width=max_chars)
        for i, line in enumerate(lines):
            self.text(x, y + i * line_height, line, scale, colour,
                      bold=bold)
        return y + len(lines) * line_height


# ---------------------------------------------------------- PNG writer
def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.width * 3
    for yy in range(canvas.height):
        raw.append(0)  # filter type: none
        start = yy * stride
        raw.extend(canvas.pixels[start:start + stride])
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.width,
                                       canvas.height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ------------------------------------------------------------- palette
PAPER = (247, 240, 220)
INK = (26, 24, 22)
SOFT_INK = (62, 58, 52)
RED = (178, 34, 34)
NAVY = (24, 52, 86)
SEA = (31, 78, 120)
SKY = (196, 214, 224)
HULL = (52, 40, 38)
DECK = (120, 52, 40)
ORANGE = (238, 118, 26)
YELLOW = (250, 196, 52)
SMOKE = (96, 96, 100)
WHITE = (252, 250, 244)
GOLD = (176, 132, 32)


def draw_tanker_scene(c, x, y, w, h):
    """A burning oil tanker at sea, drawn with simple shapes."""
    horizon = y + h - 42
    c.rect(x, y, w, horizon - y, SKY)
    c.rect(x, horizon, w, y + h - horizon, SEA)
    # Low sun and distant headland.
    c.circle(x + w - 110, y + 34, 24, YELLOW)
    c.polygon([(x, horizon), (x + 150, horizon - 34),
               (x + 300, horizon)], (110, 128, 132))
    # Distant second tanker, small on the left.
    sx, sy = x + 66, horizon - 16
    c.polygon([(sx, sy), (sx + 118, sy), (sx + 104, sy + 14),
               (sx + 12, sy + 14)], (70, 72, 78))
    c.rect(sx + 88, sy - 18, 20, 18, (70, 72, 78))
    # Main tanker hull and deck.
    hx, hy = x + 250, horizon - 30
    c.polygon([(hx, hy), (hx + 520, hy), (hx + 478, hy + 46),
               (hx + 44, hy + 46)], HULL)
    c.rect(hx + 8, hy - 10, 500, 12, DECK)
    # Deck tanks / pipe runs.
    for i in range(5):
        c.rect(hx + 40 + i * 82, hy - 24, 58, 16, (88, 66, 58))
    # Bridge tower at the stern (right) and a mast at the bow (left).
    c.rect(hx + 438, hy - 56, 62, 48, WHITE)
    c.rect(hx + 438, hy - 56, 62, 9, NAVY)
    for i in range(4):
        c.rect(hx + 446 + i * 14, hy - 42, 9, 9, NAVY)
    c.rect(hx + 446, hy - 26, 46, 7, NAVY)
    c.line(hx + 26, hy - 8, hx + 26, hy - 54, INK, 4)
    c.line(hx + 26, hy - 54, hx + 90, hy - 10, INK, 2)
    # Smoke puffs drifting left above the bow, kept inside the frame.
    for dx, dy, r in [(132, 24, 13), (218, 19, 16), (304, 25, 12)]:
        c.circle(hx + dx, y + dy, r, SMOKE)
        c.circle(hx + dx - r // 3, y + dy - 5, r * 2 // 3,
                 (128, 128, 132))
    # Flames along the deck: layered teardrops, orange then yellow.
    flame_bases = [hx + 90, hx + 175, hx + 262, hx + 345]
    heights = [34, 42, 38, 30]
    for base, fh in zip(flame_bases, heights):
        # Three overlapping tongues per fire so it reads as flame,
        # not as a single triangle.
        c.polygon([(base - 30, hy - 14), (base - 15, hy - 14 - fh + 12),
                   (base - 2, hy - 14)], ORANGE)
        c.polygon([(base + 2, hy - 14), (base + 16, hy - 14 - fh + 16),
                   (base + 30, hy - 14)], ORANGE)
        c.polygon([(base - 20, hy - 15), (base + 2, hy - 15 - fh),
                   (base + 20, hy - 15)], ORANGE)
        c.polygon([(base - 10, hy - 15), (base + 3, hy - 12 - fh * 2 // 3),
                   (base + 11, hy - 15)], YELLOW)
        c.circle(base, hy - 18, 11, ORANGE)
    # White wave marks on the sea.
    for row in range(2):
        wy = horizon + 14 + row * 16
        for i in range(9):
            wx = x + 40 + i * 104 + row * 44
            c.line(wx, wy, wx + 34, wy, (210, 228, 238), 3)
    c.frame(x, y, w, h, INK, 3)


def draw_story(c, x, y, width, title, summary):
    """One news column item: bold title over a short summary."""
    after_title = c.wrapped(x, y, title, 3, INK, 24, 24, bold=True)
    after_text = c.wrapped(x, after_title + 3, summary, 2, SOFT_INK,
                           37, 17)
    return after_text


def draw_star_box(c, x, y, w, h):
    """Small night-sky panel echoing the Gaia star-map story."""
    c.rect(x, y, w, h, (16, 24, 52))
    # Deterministic star field (fixed pseudo-random walk, no imports).
    seed = 20261206
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = x + 8 + seed % (w - 16)
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = y + 8 + seed % (h - 40)
        size = 3 if seed % 7 == 0 else 2
        c.rect(sx, sy, size, size, WHITE if seed % 3 else YELLOW)
    c.ring(x + w - 62, y + 40, 26, GOLD, 3)
    c.circle(x + w - 62, y + 40, 5, YELLOW)
    c.text(x + 16, y + h - 30, "TWO BILLION STARS, ONE MAP", 2, WHITE,
           bold=True)
    c.frame(x, y, w, h, INK, 3)


def build_front_page():
    c = Canvas(WIDTH, HEIGHT, PAPER)
    margin = 44
    inner_w = WIDTH - 2 * margin

    # Double-ruled page border.
    c.frame(22, 22, WIDTH - 44, HEIGHT - 44, INK, 3)
    c.frame(30, 30, WIDTH - 60, HEIGHT - 60, INK, 1)

    # Masthead and date line.
    c.centred(38, "THE WORLD TODAY", 8, INK, bold=True)
    c.rect(margin, 104, inner_w, 4, INK)
    c.text(margin, 114, "WORLD NEWS", 2, RED, bold=True)
    c.centred(112, "SUNDAY 6 DECEMBER 2026", 3, INK, bold=True)
    right = "ONE IMAGE"
    c.text(WIDTH - margin - text_width(right, 2), 114, right, 2, RED,
           bold=True)
    c.rect(margin, 140, inner_w, 2, INK)
    c.rect(margin, 146, inner_w, 5, INK)

    # Headline block.
    c.centred(160, "FIVE TANKERS ABLAZE", 7, INK, bold=True)
    c.centred(218, "IN STRAIT OF HORMUZ", 7, INK, bold=True)
    c.rect(WIDTH // 2 - 90, 276, 180, 5, RED)
    summary = ("Iran says five oil tankers caught fire in the strait, "
               "stoking fears over Gulf shipping and energy supplies.")
    lines = textwrap.wrap(summary.upper(), width=52)
    for i, line in enumerate(lines):
        c.centred(288 + i * 25, line, 3, SOFT_INK)

    # Illustration of the headline story.
    draw_tanker_scene(c, margin, 370, inner_w, 132)
    c.rect(margin, 514, inner_w, 3, INK)

    # Two news columns.
    col_w = 448
    left_x = margin
    right_x = WIDTH - margin - col_w
    c.rect(WIDTH // 2 - 1, 526, 2, 402, (150, 140, 120))

    left_stories = [
        ("EIGHT HOSTAGES KILLED AT PAKISTAN MINE",
         "Militants stormed the Reko Diq copper-gold site in "
         "Balochistan; eight hostages died."),
        ("HAMAS MILITARY CHIEF KILLED IN GAZA",
         "Israel says it killed Hamas's military leader in Gaza."),
        ("TWELVE DEAD IN RUSSIAN ATTACKS ON UKRAINE",
         "Strikes hit homes and the Kaniv dam."),
        ("PAPUA DEATH TOLL RISES TO 62",
         "Unrest in Indonesia's Papua region."),
    ]
    right_stories = [
        ("GAMBIA VOTES WITH MARBLES",
         "Voters drop glass marbles into drums to choose a president."),
        ("GAIA MAPS TWO BILLION STARS",
         "Landmark star map and trove of discoveries released."),
        ("HADJAR TAKES MAIDEN F1 POLE",
         "Abu Dhabi finale, ahead of Verstappen."),
    ]

    y = 526
    for title, text in left_stories:
        y = draw_story(c, left_x, y, col_w, title, text)
        y += 7
        c.rect(left_x, y, col_w, 1, (170, 158, 134))
        y += 8

    y = 526
    for title, text in right_stories:
        y = draw_story(c, right_x, y, col_w, title, text)
        y += 7
        c.rect(right_x, y, col_w, 1, (170, 158, 134))
        y += 8
    draw_star_box(c, right_x, y + 2, col_w, 928 - y)

    # Footer.
    c.rect(margin, 942, inner_w, 3, INK)
    c.centred(954, "THE WORLD TODAY - SUNDAY 6 DECEMBER 2026", 2,
              SOFT_INK, bold=True)
    return c


def output_directory():
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return env_dir
    if os.path.isdir("/output") or os.access("/", os.W_OK):
        return "/output"
    return os.path.join(os.getcwd(), "output")


def main():
    out_dir = output_directory()
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    canvas = build_front_page()
    write_png(canvas, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
