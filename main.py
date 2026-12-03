#!/usr/bin/env python3
"""THE WORLD TODAY - Thursday 3 December 2026 world news in one image.

Stdlib-only front-page renderer: pure-Python PNG encoder (zlib + struct)
and a hand-drawn 5x7 bitmap font. Writes /output/entry.png (1024x1024).
Deterministic: no randomness, no time, no network - two runs are identical.
"""
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (247, 243, 232)
INK = (17, 17, 17)
RED = (163, 18, 18)
BLUE = (26, 58, 107)
GREY = (90, 86, 76)
LIGHT = (232, 226, 210)

# 5x7 bitmap font, uppercase only. Each glyph is 7 rows of 5 chars.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
}

FONT.update({
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
})


class Canvas:
    """Simple RGB canvas backed by a bytearray."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        for i in range(w * h):
            self.px[i * 3:i * 3 + 3] = bytes(bg)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = yy * self.w * 3
            for xx in range(x0, x1):
                self.px[base + xx * 3: base + xx * 3 + 3] = bytes(color)

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def frame(self, x, y, w, h, color, thick=2):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, thick, h, color)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color):
    """Draw uppercase text; unknown chars render as space."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.rect(cx + col * scale, y + row * scale,
                            scale, scale, color)
        cx += 6 * scale
    return cx


def draw_centered(cv, y, s, scale, color, x0=0, x1=W):
    w = text_w(s, scale)
    draw_text(cv, x0 + (x1 - x0 - w) // 2, y, s, scale, color)


def wrap(s, scale, max_w):
    """Greedy word wrap; returns list of lines that fit max_w pixels."""
    lines, cur = [], ""
    for word in s.upper().split():
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_block(cv, x, y, lines, scale, color, leading=None):
    lh = leading if leading is not None else 9 * scale
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * lh, line, scale, color)
    return y + len(lines) * lh


def png_bytes(cv):
    """Encode the canvas as a PNG (truecolour, 8-bit)."""
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---- Stories for Thursday 3 December 2026 (researched this morning) ----
LEAD = {
    "kicker": "OBITUARY - LEAD STORY",
    "headline": "BUFFETT DEAD AT 96",
    "body": [
        "WARREN BUFFETT, THE LEGENDARY INVESTOR AND BERKSHIRE",
        "HATHAWAY CHAIRMAN, HAS DIED AT 96. GLOBAL LEADERS AND",
        "INVESTORS PAID TRIBUTE TO THE ORACLE OF OMAHA, WHOSE",
        "SIX DECADES OF DEALS RESHAPED WORLD FINANCE.",
    ],
}

PANELS = [
    ("ASIA", "KIM IN BEIJING",
     "KIM JONG UN ARRIVED IN BEIJING FOR HIS FIRST STATE VISIT "
     "TO CHINA IN 15 YEARS. XI PLEDGED CLOSER TIES."),
    ("WASHINGTON", "TRUMP SEEKS $1.5TN DEFENCE BUDGET",
     "TRUMP URGED CONGRESS TO PASS A $1.5 TRILLION DEFENCE "
     "BUDGET, CITING CHINA'S RECORD MILITARY SPENDING."),
    ("AFRICA", "HUNDREDS FEARED DEAD OFF MAURITANIA",
     "A BOAT CAPSIZED OFF MAURITANIA. AT LEAST 50 DIED AND "
     "DOZENS ARE MISSING; HUNDREDS FEARED DEAD."),
    ("INDIA", "LOK SABHA PASSES DELIMITATION BILL",
     "LOK SABHA PASSED THE DELIMITATION BILL, 363-166. SEATS "
     "RISE TO 850, WITH A 33% WOMEN'S QUOTA."),
    ("UNITED STATES", "EPSTEIN FILES BILL HEADS TO TRUMP",
     "THE SENATE UNANIMOUSLY PASSED A BILL REQUIRING THE "
     "RELEASE OF MORE EPSTEIN FILES. IT NOW GOES TO TRUMP."),
    ("UKRAINE", "KYIV STRIKES HIT BRITISH ENVOY'S HOME",
     "RUSSIAN STRIKES ON KYIV DAMAGED THE BRITISH AMBASSADOR'S "
     "RESIDENCE. GERMANY'S EMBASSY WAS ALSO HIT."),
]

SPORT = ("SPORT", "GUKESH DREW GAME 7; SINDAROV LEADS BY TWO. "
         "INDIA V NZ TEST DRAWN. MESSI'S MIAMI OUT OF THE "
         "MLS PLAYOFFS.")
MARKETS = ("MARKETS + WORD OF THE YEAR", "YEN PAST 160 PER "
           "DOLLAR, WEAKEST SINCE JULY. BRENT ABOVE $96. "
           "OXFORD WORD OF THE YEAR: 'SLOPAGANDA'.")


def draw_panel(cv, x, y, w, h, tag, headline, body):
    cv.frame(x, y, w, h, INK, 2)
    cv.rect(x + 2, y + 2, w - 4, 28, LIGHT)
    draw_text(cv, x + 14, y + 8, tag, 2, RED)
    head_lines = wrap(headline, 3, w - 28)
    yy = draw_block(cv, x + 14, y + 40, head_lines, 3, INK)
    cv.hline(x + 14, yy + 3, w - 28, GREY, 1)
    body_lines = wrap(body, 2, w - 28)
    draw_block(cv, x + 14, yy + 10, body_lines, 2, INK, leading=15)


def build():
    cv = Canvas(W, H, PAPER)
    # Masthead
    cv.hline(32, 20, W - 64, INK, 4)
    draw_centered(cv, 30, "THE WORLD TODAY", 6, INK)
    draw_centered(cv, 82, "THURSDAY, 3 DECEMBER 2026", 3, RED)
    draw_centered(cv, 108,
                  "INTERNATIONAL DAY OF PERSONS WITH DISABILITIES", 2, GREY)
    cv.hline(32, 128, W - 64, INK, 2)
    cv.hline(32, 133, W - 64, INK, 1)
    # Lead story
    cv.frame(32, 144, W - 64, 186, INK, 3)
    cv.rect(32, 144, W - 64, 30, INK)
    draw_text(cv, 48, 152, LEAD["kicker"], 2, PAPER)
    draw_text(cv, 48, 186, LEAD["headline"], 5, RED)
    yy = 232
    for line in LEAD["body"]:
        draw_text(cv, 48, yy, line, 2, INK)
        yy += 17
    # Big "96" badge on the right of the lead box
    cv.frame(800, 186, 160, 128, RED, 3)
    draw_centered(cv, 202, "96", 7, RED, x0=800, x1=960)
    draw_centered(cv, 266, "1930-2026", 2, INK, x0=800, x1=960)
    # Story grid: 2 columns x 3 rows
    px, pw = 32, 464
    py, ph, gap = 346, 158, 12
    for i, (tag, head, body) in enumerate(PANELS):
        col, row = i % 2, i // 2
        draw_panel(cv, px + col * (pw + 32), py + row * (ph + gap),
                   pw, ph, tag, head, body)
    # Bottom strip: sport + markets
    by = 860
    bh = H - by - 48
    cv.frame(32, by, 464, bh, INK, 2)
    cv.rect(34, by + 2, 460, 30, BLUE)
    draw_text(cv, 46, by + 10, SPORT[0], 2, PAPER)
    draw_block(cv, 46, by + 42, wrap(SPORT[1], 2, 436), 2, INK, leading=16)
    cv.frame(528, by, 464, bh, INK, 2)
    cv.rect(530, by + 2, 460, 30, BLUE)
    draw_text(cv, 542, by + 10, MARKETS[0], 2, PAPER)
    draw_block(cv, 542, by + 42, wrap(MARKETS[1], 2, 436), 2, INK,
               leading=16)
    # Footer
    draw_centered(cv, H - 38,
                  "THE WORLD TODAY - 3 DECEMBER 2026 - ALL STORIES VERIFIED TODAY",
                  2, GREY)
    return cv


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    data = png_bytes(build())
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (out, len(data)))


if __name__ == "__main__":
    main()
