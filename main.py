#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame picture, drawn with the Python standard library only.
A guilty orange tabby sits ON the keyboard, one paw raised in denial,
the other still planted on ENTER, while the monitor glows with the
gibberish it just typed. Rendered at 2x and box-downsampled for
smooth edges, then written as a hand-encoded PNG (zlib + struct).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS    # canvas size
canvas = bytearray(CW * CH * 3)


def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))


def blend(px, py, col, alpha):
    if 0 <= px < CW and 0 <= py < CH:
        i = (py * CW + px) * 3
        if alpha >= 1.0:
            canvas[i], canvas[i + 1], canvas[i + 2] = col
        else:
            ia = 1.0 - alpha
            canvas[i] = int(canvas[i] * ia + col[0] * alpha)
            canvas[i + 1] = int(canvas[i + 1] * ia + col[1] * alpha)
            canvas[i + 2] = int(canvas[i + 2] * ia + col[2] * alpha)


_tables = {}


def _blend_tables(col, alpha):
    key = (col, round(alpha, 3))
    if key not in _tables:
        ia = 1.0 - alpha
        _tables[key] = tuple(
            bytes(int(v * ia + col[ch] * alpha) for v in range(256))
            for ch in range(3))
    return _tables[key]


def span(y, x0, x1, col, alpha=1.0):
    """Fill one horizontal run (canvas coordinates)."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    n = (x1 - x0 + 1) * 3
    if alpha >= 1.0:
        canvas[i:i + n] = bytes(col) * (x1 - x0 + 1)
    elif n < 90:
        for x in range(x0, x1 + 1):
            blend(x, y, col, alpha)
    else:
        # C-speed alpha blend: one translation table per channel
        seg = bytearray(canvas[i:i + n])
        tables = _blend_tables(col, alpha)
        for ch in range(3):
            seg[ch::3] = seg[ch::3].translate(tables[ch])
        canvas[i:i + n] = seg


def rect(x0, y0, x1, y1, col, alpha=1.0):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, x0 * SS, x1 * SS, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    cy *= SS; rx *= SS; ry *= SS; cx *= SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, col, alpha)


def ring(cx, cy, rx, ry, width, col, alpha=1.0, a0=0.0, a1=math.tau):
    """Elliptical arc stroke, angles in radians (0 = +x, clockwise)."""
    arc = abs(a1 - a0) * max(rx, ry)
    steps = max(12, int(arc / max(4.0, width * 0.7)))
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            line(prev[0], prev[1], pt[0], pt[1], width, col, alpha)
        prev = pt


def polygon(points, col, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], col, alpha)


def line(x0, y0, x1, y1, width, col, alpha=1.0):
    """Capsule: a rectangle along the segment plus round ends."""
    dist = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx = -(y1 - y0) / dist * width / 2
    ny = (x1 - x0) / dist * width / 2
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col, alpha)
    ellipse(x0, y0, width / 2, width / 2, col, alpha)
    ellipse(x1, y1, width / 2, width / 2, col, alpha)


def rrect(x0, y0, x1, y1, r, col, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, col, alpha)
    rect(x0, y0 + r, x1, y1 - r, col, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col, alpha)


def vgrad(x0, y0, x1, y1, top, bottom, steps=48):
    for s in range(steps):
        t = s / steps
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        ya = y0 + (y1 - y0) * s / steps
        yb = y0 + (y1 - y0) * (s + 1) / steps
        rect(x0, ya, x1, yb + 1, col)


# ---------------------------------------------------------------- text
FONT = {
    'A': ".#./#.#/###/#.#/#.#", 'B': "##./#.#/##./#.#/##.",
    'C': ".##/#../#../#../.##", 'D': "##./#.#/#.#/#.#/##.",
    'E': "###/#../##./#../###", 'F': "###/#../##./#../#..",
    'G': ".##/#../#.#/#.#/.#.", 'H': "#.#/#.#/###/#.#/#.#",
    'I': "###/.#./.#./.#./###", 'J': "..#/..#/..#/#.#/.#.",
    'K': "#.#/#.#/##./#.#/#.#", 'L': "#../#../#../#../###",
    'M': "#.#/###/###/#.#/#.#", 'N': "#.#/###/###/###/#.#",
    'O': ".#./#.#/#.#/#.#/.#.", 'P': "##./#.#/##./#../#..",
    'Q': ".#./#.#/#.#/##./.##", 'R': "##./#.#/##./#.#/#.#",
    'S': ".##/#../.#./..#/##.", 'T': "###/.#./.#./.#./.#.",
    'U': "#.#/#.#/#.#/#.#/###", 'V': "#.#/#.#/#.#/#.#/.#.",
    'W': "#.#/#.#/###/###/#.#", 'X': "#.#/#.#/.#./#.#/#.#",
    'Y': "#.#/#.#/.#./.#./.#.", 'Z': "###/..#/.#./#../###",
    ';': ".#./.#./.../.#./#..", ',': ".../.../.../.#./#..",
    '.': ".../.../.../.../.#.", '?': "##./..#/.#./.../.#.",
    '!': ".#./.#./.#./.../.#.", "'": ".#./.#./#../.../...",
    ' ': ".../.../.../.../...",
}


def text(s, x, y, scale, col, alpha=1.0, tracking=1.35):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split('/')
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '#':
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale + 0.5,
                         y + (gy + 1) * scale + 0.5, col, alpha)
        cx += 3 * scale * tracking
    return cx


def text_width(s, scale, tracking=1.35):
    return len(s) * 3 * scale * tracking


# ---------------------------------------------------------------- palette
NAVY = C('#131c33'); NAVY2 = C('#24365c')
INK = C('#1b2340'); SLATE = C('#2b3550'); SLATE_D = C('#1d2742')
SCREEN_T = C('#c9f6ff'); SCREEN_B = C('#7fd8ec')
ORANGE = C('#f59a3c'); ORANGE_D = C('#d9772a'); ORANGE_L = C('#ffb45e')
CREAM = C('#fff1d6'); PINK = C('#ff8fa3'); PINK_D = C('#e56b84')
RED = C('#e5484d'); TEAL = C('#2ec4b6'); GOLD = C('#ffd166')
WOOD = C('#8a5a3b'); WOOD_D = C('#6e452b')
WHITE = C('#ffffff'); BLACK = C('#14141f')


def background():
    vgrad(0, 0, W, H, NAVY, NAVY2, 64)
    # faint wall stars / dust in the dark room
    for i in range(70):
        x = (i * 173 + 41) % 1024
        y = (i * 97 + 23) % 640
        ellipse(x, y, 2.2, 2.2, C('#9fc7e8'), 0.20)
    # warm lamp glow, upper left
    for r, a in ((330, 0.05), (250, 0.06), (175, 0.08), (110, 0.10)):
        ellipse(70, 60, r, r, GOLD, a)
    # cool screen glow halo
    for r, a in ((560, 0.05), (460, 0.06), (370, 0.07)):
        ellipse(512, 300, r, r * 0.72, C('#7fd8ec'), a)


def monitor():
    # stand
    polygon([(462, 470), (562, 470), (592, 560), (432, 560)], SLATE_D)
    rrect(392, 548, 632, 578, 14, SLATE_D)
    # bezel + screen
    rrect(78, 44, 946, 486, 30, C('#10182b'))
    rrect(78, 44, 946, 486, 30, C('#2e3d63'), 0.35)
    vgrad(108, 74, 916, 456, SCREEN_T, SCREEN_B, 40)
    rrect(108, 74, 916, 118, 10, C('#eafcff'), 0.85)
    for i, col in enumerate((RED, GOLD, TEAL)):
        ellipse(140 + i * 34, 96, 10, 10, col)
    rect(268, 88, 560, 104, C('#b9d9e6'))
    # the gibberish the cat just typed — big, glowing, undeniable
    ink = C('#14425e')
    lines = [
        ("ASDFGHJKL;;;;;;", 132),
        ("QQQQ WWW EEEE RR", 186),
        ("ZXCVBNM,,,,....", 240),
    ]
    for s, y in lines:
        w = text_width(s, 9)
        text(s, 512 - w / 2 + 3, y + 3, 9, WHITE, 0.55)
        text(s, 512 - w / 2, y, 9, ink)
    # side columns that stay visible beside the cat's head
    for s, x, y in ((";;;;", 132, 330), (";;;;", 800, 330),
                    ("MRRP", 132, 392), ("MRRP", 800, 392)):
        text(s, x, y, 8, ink, 0.9)
    # blinking cursor block, bottom right of the screen
    rrect(858, 420, 892, 452, 4, ink)
    # glass sheen
    polygon([(150, 456), (430, 74), (560, 74), (300, 456)], WHITE, 0.10)


def desk_and_keyboard():
    vgrad(0, 690, W, H, WOOD, WOOD_D, 36)
    rect(0, 690, W, 700, C('#a06a42'))
    for i in range(5):  # wood grain
        line(0, 760 + i * 56, W, 748 + i * 56, 3, WOOD_D, 0.35)
    # keyboard body, wide in the foreground
    polygon([(86, 742), (938, 742), (1004, 1006), (20, 1006)], SLATE_D)
    polygon([(102, 758), (922, 758), (982, 992), (42, 992)], SLATE)
    # key rows in perspective
    rows = [(776, 44, 118, 894), (832, 48, 96, 916),
            (890, 52, 72, 940), (948, 40, 60, 952)]
    key_cols = [C('#e8ecf6'), C('#cfd8ec'), C('#e8ecf6'), C('#b9c6e2')]
    for ri, (y, h, x0, x1) in enumerate(rows):
        n = 13 if ri < 3 else 9
        kw = (x1 - x0) / n
        for k in range(n):
            kx = x0 + k * kw
            pressed = (ri, k) in {(1, 3), (2, 6), (0, 9), (2, 2)}
            col = C('#8fa3c8') if pressed else key_cols[(k + ri) % 4]
            rrect(kx + 4, y + (6 if pressed else 0), kx + kw - 4,
                  y + h - 6, 9, C('#141c33'))
            rrect(kx + 4, y + (6 if pressed else 0), kx + kw - 4,
                  y + h - 12, 9, col)
            ellipse(kx + kw / 2, y + h / 2 - 4, 5, 5, SLATE, 0.55)
    # spacebar, bent under the cat's weight
    rrect(330, 946, 660, 984, 12, C('#141c33'))
    rrect(330, 946, 660, 976, 12, C('#e8ecf6'))
    # the big red ENTER key under the guilty paw (label peeks out left)
    rrect(688, 838, 948, 918, 14, C('#8f1d22'))
    rrect(688, 838, 948, 906, 14, RED)
    text("ENTER", 764, 880, 6, WHITE)
    # scattered popped keycaps on the desk
    for (x, y, ch, col) in ((128, 668, 'A', GOLD), (896, 660, ';', TEAL),
                            (70, 800, 'Q', PINK)):
        polygon([(x, y), (x + 52, y + 10), (x + 44, y + 56), (x - 8, y + 46)],
                C('#141c33'))
        polygon([(x, y - 6), (x + 52, y + 4), (x + 44, y + 50), (x - 8, y + 40)],
                col)
        text(ch, x + 14, y + 6, 6, INK)
    # tipped coffee mug, left — more evidence
    ellipse(150, 716, 58, 16, C('#5b3a24'), 0.55)          # spill
    ellipse(120, 706, 44, 12, C('#7a4e2e'), 0.6)
    rrect(168, 656, 238, 724, 12, TEAL)
    rrect(168, 656, 238, 676, 10, C('#25a99a'))
    ring(252, 690, 22, 24, 11, TEAL, 1.0, -1.2, 1.2)
    ellipse(203, 690, 20, 16, WHITE, 0.9)                    # paw print
    for dx, dy in ((-20, -16), (0, -22), (20, -16)):
        ellipse(203 + dx, 690 + dy, 7, 9, WHITE, 0.9)


def cat_shadow():
    ellipse(512, 918, 330, 66, BLACK, 0.38)
    ellipse(512, 906, 270, 50, BLACK, 0.30)


def tail_and_mouse():
    # tail curls out right, wrapped around the mouse cord
    ring(742, 820, 150, 108, 46, ORANGE_D, 1.0, -1.25, 0.75)
    ring(742, 820, 150, 108, 46, ORANGE, 1.0, -1.05, 0.6)
    for a in (-0.7, -0.15, 0.4):  # tail stripes
        x = 742 + 150 * math.cos(a); y = 820 + 108 * math.sin(a)
        line(x - 14, y - 18, x + 14, y + 18, 15, ORANGE_D)
    ellipse(884, 742, 30, 30, CREAM)  # tail tip
    # mouse, dragged sideways, cord trailing to the keyboard
    line(916, 656, 848, 616, 6, SLATE_D)
    line(848, 616, 788, 652, 6, SLATE_D)
    ellipse(924, 706, 46, 58, C('#3b4a6e'))
    ellipse(924, 696, 39, 49, C('#54688f'))
    line(924, 654, 924, 704, 6, SLATE_D)
    rrect(917, 668, 931, 692, 7, GOLD)


def cat_body():
    # haunches spread over the keys
    ellipse(330, 806, 128, 118, ORANGE_D)
    ellipse(694, 806, 128, 118, ORANGE_D)
    ellipse(330, 792, 112, 104, ORANGE)
    ellipse(694, 792, 112, 104, ORANGE)
    # torso
    ellipse(512, 706, 228, 238, ORANGE_D)
    ellipse(512, 692, 218, 230, ORANGE)
    ellipse(452, 620, 130, 160, ORANGE_L, 0.55)   # screen-lit side
    ellipse(512, 760, 138, 162, CREAM)            # belly
    ellipse(512, 792, 108, 126, C('#ffe9c4'))
    # body stripes
    for (x, y, dx) in ((330, 640, -1), (322, 706, -1), (694, 640, 1),
                       (702, 706, 1)):
        line(x, y, x + 52 * dx, y + 26, 17, ORANGE_D, 0.85)
    # hind paws planted on the keys, toes splayed
    for cx in (300, 648):
        ellipse(cx, 918, 86, 44, C('#141c33'), 0.35)
        ellipse(cx, 904, 84, 46, CREAM)
        for t in (-48, -16, 16, 48):
            ellipse(cx + t, 878, 19, 24, CREAM)
            ellipse(cx + t, 884, 9, 11, PINK, 0.85)
        for t in (-32, 0, 32):
            line(cx + t, 884, cx + t, 916, 5, C('#d9b98c'))


def raised_paw():
    """Left arm up, clear of the head: the universal 'wasn't me' gesture."""
    line(398, 668, 224, 548, 88, ORANGE_D)
    line(398, 658, 230, 544, 80, ORANGE)
    line(296, 596, 332, 634, 15, ORANGE_D, 0.8)
    # paw pad facing the viewer
    ellipse(196, 492, 70, 80, ORANGE_D)
    ellipse(196, 484, 64, 74, CREAM)
    ellipse(196, 510, 32, 27, PINK)                       # main pad
    for dx, dy in ((-45, -40), (-16, -55), (16, -55), (45, -40)):
        ellipse(196 + dx, 484 + dy, 16, 20, CREAM)
        ellipse(196 + dx, 484 + dy + 4, 8, 10, PINK)
    # 'no no no' shake arcs
    for r in (106, 142):
        ring(196, 484, r, r, 9, GOLD, 0.9, math.pi * 0.95, math.pi * 1.55)
        ring(196, 484, r, r, 9, GOLD, 0.9, -math.pi * 0.55, -math.pi * 0.05)


def guilty_paw():
    """Right arm down, paw still planted on ENTER."""
    line(636, 660, 782, 786, 88, ORANGE_D)
    line(636, 652, 776, 782, 80, ORANGE)
    line(706, 716, 742, 692, 15, ORANGE_D, 0.8)
    ellipse(806, 820, 78, 50, ORANGE_D)
    ellipse(806, 812, 72, 45, CREAM)
    for t in (-50, -17, 17, 50):
        ellipse(806 + t, 846, 18, 19, CREAM)
        ellipse(806 + t, 852, 8, 9, PINK, 0.9)
    for t in (-34, 0, 34):
        line(806 + t, 832, 806 + t, 858, 5, C('#d9b98c'))
    # pressure starburst where paw meets ENTER
    for a in (-2.6, -2.0, -1.4, -0.8):
        x0 = 806 + 92 * math.cos(a); y0 = 820 + 60 * math.sin(a)
        x1 = 806 + 126 * math.cos(a); y1 = 820 + 86 * math.sin(a)
        line(x0, y0, x1, y1, 8, GOLD)


def cat_head():
    # flat, sideways guilty ears
    polygon([(356, 322), (196, 268), (262, 408), (372, 402)], ORANGE_D)
    polygon([(668, 322), (828, 268), (762, 408), (652, 402)], ORANGE_D)
    polygon([(348, 330), (232, 292), (278, 388), (360, 390)], PINK)
    polygon([(676, 330), (792, 292), (746, 388), (664, 390)], PINK)
    # skull + cheeks
    ellipse(512, 440, 232, 196, ORANGE_D)
    ellipse(512, 430, 224, 188, ORANGE)
    ellipse(424, 366, 140, 110, ORANGE_L, 0.5)
    ellipse(356, 516, 92, 76, ORANGE)
    ellipse(668, 516, 92, 76, ORANGE)
    # forehead + cheek stripes
    for dx in (-64, 0, 64):
        line(512 + dx, 258, 512 + dx * 0.8, 318, 19, ORANGE_D, 0.9)
    for s in (-1, 1):
        line(512 + 168 * s, 470, 512 + 214 * s, 452, 15, ORANGE_D, 0.8)
        line(512 + 164 * s, 520, 512 + 208 * s, 518, 15, ORANGE_D, 0.8)
    # muzzle
    ellipse(512, 540, 118, 82, CREAM)
    ellipse(462, 528, 62, 52, CREAM)
    ellipse(562, 528, 62, 52, CREAM)
    # raised, worried brows
    ring(424, 402, 62, 44, 13, ORANGE_D, 1.0, math.pi * 1.08, math.pi * 1.78)
    ring(600, 402, 62, 44, 13, ORANGE_D, 1.0, math.pi * 1.22, math.pi * 1.92)
    # huge eyes, pupils slid sideways: looking anywhere but at you
    for cx in (424, 600):
        ellipse(cx, 448, 58, 66, WHITE)
        ellipse(cx, 448, 58, 66, C('#bfe6f2'), 0.35)
        ellipse(cx - 34, 444, 27, 36, C('#2e7d5b'))       # iris, averted
        ellipse(cx - 37, 444, 15, 24, BLACK)               # pupil
        ellipse(cx - 44, 428, 8, 11, WHITE)                # highlight
        ellipse(cx - 26, 464, 4, 6, WHITE, 0.9)
        # heavy upper lid: unimpressed innocence
        polygon([(cx - 60, 402), (cx + 60, 402), (cx + 56, 426),
                 (cx - 56, 418)], ORANGE)
        line(cx - 58, 420, cx + 58, 426, 9, ORANGE_D)
    # nose + tiny flat 'who, me?' mouth
    polygon([(486, 516), (538, 516), (512, 544)], PINK_D)
    ellipse(512, 520, 24, 12, PINK)
    ring(488, 548, 26, 20, 8, C('#8a4b2a'), 1.0, 0.15, math.pi * 0.85)
    ring(536, 548, 26, 20, 8, C('#8a4b2a'), 1.0, math.pi * 0.15, math.pi * 0.85)
    ellipse(512, 588, 13, 16, C('#8a4b2a'))                # small o
    ellipse(512, 590, 7, 10, C('#5e2f1a'))
    # blush + whiskers
    ellipse(372, 548, 42, 24, PINK, 0.45)
    ellipse(652, 548, 42, 24, PINK, 0.45)
    for s in (-1, 1):
        for dy, tilt in ((-26, -34), (0, -6), (26, 24)):
            line(512 + 92 * s, 536 + dy, 512 + 238 * s, 536 + dy + tilt,
                 6, WHITE, 0.85)
    # sweat drops of a cat denying everything
    for (x, y, s) in ((238, 372, 0.95), (800, 356, 1.2), (736, 232, 0.8)):
        polygon([(x, y - 34 * s), (x + 20 * s, y + 16 * s),
                 (x - 20 * s, y + 16 * s)], C('#7fd8ec'))
        ellipse(x, y + 14 * s, 20 * s, 20 * s, C('#7fd8ec'))
        ellipse(x - 7 * s, y + 6 * s, 6 * s, 9 * s, WHITE, 0.85)
    # a popped keycap landed on its head — the final evidence
    polygon([(470, 252), (540, 238), (556, 292), (486, 306)], C('#141c33'))
    polygon([(470, 244), (540, 230), (556, 284), (486, 298)], GOLD)
    text(";", 500, 248, 7, INK)


def foreground_sparkles():
    for (x, y, s, col) in ((96, 470, 16, GOLD), (928, 500, 20, GOLD),
                           (150, 580, 12, TEAL), (884, 596, 13, PINK)):
        polygon([(x, y - s), (x + s * 0.28, y - s * 0.28), (x + s, y),
                 (x + s * 0.28, y + s * 0.28), (x, y + s),
                 (x - s * 0.28, y + s * 0.28), (x - s, y),
                 (x - s * 0.28, y - s * 0.28)], col, 0.9)


def vignette():
    for i in range(18):
        a = 0.030 * (18 - i) / 18
        ring(512, 512, 726 - i * 8, 726 - i * 8, 17, BLACK, a)


def render():
    background()
    monitor()
    desk_and_keyboard()
    tail_and_mouse()
    cat_shadow()
    cat_body()
    guilty_paw()
    cat_head()
    raised_paw()          # in front, so the denial gesture reads clearly
    foreground_sparkles()
    vignette()


def _byte_avg(a, b):
    """Floor average of two equal-length byte strings, byte by byte,
    using big-integer arithmetic so the work runs in C."""
    n = len(a)
    ai = int.from_bytes(a, 'little')
    bi = int.from_bytes(b, 'little')
    mask = int.from_bytes(b'\x7f' * n, 'little')
    return ((ai & bi) + (((ai ^ bi) >> 1) & mask)).to_bytes(n, 'little')


def downsample():
    # horizontal pass: average each pair of neighbouring pixels
    stride = CW * 3
    half = bytearray(W * CH * 3)
    for y in range(CH):
        row = bytes(canvas[y * stride:(y + 1) * stride])
        out = bytearray(W * 3)
        for ch in range(3):
            out[ch::3] = _byte_avg(row[ch::6], row[ch + 3::6])
        half[y * W * 3:(y + 1) * W * 3] = out
    # vertical pass: average each pair of neighbouring rows
    out = bytearray(W * H * 3)
    rstride = W * 3
    for y in range(H):
        out[y * rstride:(y + 1) * rstride] = _byte_avg(
            bytes(half[(2 * y) * rstride:(2 * y + 1) * rstride]),
            bytes(half[(2 * y + 1) * rstride:(2 * y + 2) * rstride]))
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
