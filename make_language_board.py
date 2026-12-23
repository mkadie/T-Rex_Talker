"""Draw menus/images/languages/languages_board.bmp (160x128, 3x2 grid).

Same look as base_board.bmp: dark-teal grid, white cells, cream rounded
tiles with a teal edge. Each language tile shows its name in its own
script (rendered here with Noto fonts, so the device needs no Hebrew,
Arabic or Japanese font), with the English name small underneath.

Needs Pillow with libraqm (Arabic shaping, right-to-left).

Usage: python3 make_language_board.py
"""

import os

from PIL import Image, ImageDraw, ImageFont

W, H = 160, 128
GRID = (50, 99, 104)
CREAM = (249, 232, 172)
EDGE = (21, 174, 171)
INK = (30, 26, 29)
PINK = (236, 64, 146)

NOTO = "/usr/share/fonts/truetype/noto/"
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

# (native name, English caption, font file, size)
TILES = [
    ("English", "", NOTO + "NotoSans-Bold.ttf", 13),
    ("日本語", "Japanese", CJK, 14),
    ("עברית", "Hebrew", NOTO + "NotoSansHebrew-Bold.ttf", 15),
    ("العربية", "Arabic", NOTO + "NotoSansArabic-Bold.ttf", 15),
    ("Italiano", "Italian", NOTO + "NotoSans-Bold.ttf", 12),
    None,   # back
]

COLS = [(0, 53), (53, 107), (107, 160)]
ROWS = [(0, 64), (64, 128)]


def centred(draw, cx, y, text, font, fill, **kw):
    box = draw.textbbox((0, 0), text, font=font, **kw)
    w = box[2] - box[0]
    draw.text((cx - w / 2 - box[0], y - box[1]), text, font=font,
              fill=fill, **kw)
    return box[3] - box[1]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    small = ImageFont.truetype(NOTO + "NotoSans-Bold.ttf", 8)
    for i, tile in enumerate(TILES):
        x0, x1 = COLS[i % 3]
        y0, y1 = ROWS[i // 3]
        cx = (x0 + x1) / 2
        if tile is None:
            # Back: pink arrow + BACK, like the food board's back cell.
            cy = y0 + 26
            d.polygon([(cx - 16, cy), (cx - 3, cy - 12), (cx - 3, cy - 5),
                       (cx + 15, cy - 5), (cx + 15, cy + 5), (cx - 3, cy + 5),
                       (cx - 3, cy + 12)], fill=PINK, outline=INK)
            centred(d, cx, y0 + 44, "BACK", small, INK)
            continue
        d.rounded_rectangle((x0 + 3, y0 + 4, x1 - 4, y1 - 5), radius=7,
                            fill=CREAM, outline=EDGE, width=2)
        native, english, font_file, size = tile
        font = ImageFont.truetype(font_file, size)
        kw = {}
        if english in ("Hebrew", "Arabic"):
            kw = {"direction": "rtl", "language": english[:2].lower()}
        if english:
            centred(d, cx, y0 + 15, native, font, INK, **kw)
            centred(d, cx, y0 + 41, english, small, GRID)
        else:
            centred(d, cx, y0 + 25, native, font, INK, **kw)
    # Grid lines last so they sit on top, as on base_board.bmp.
    for x in (0, 53, 106, 159):
        d.line((x, 0, x, H - 1), fill=GRID)
    for y in (0, 63, 64, 127):
        d.line((0, y, W - 1, y), fill=GRID)
    out = os.path.join(here, "menus", "images", "languages")
    os.makedirs(out, exist_ok=True)
    im.save(os.path.join(out, "languages_board.bmp"))
    im.resize((W * 4, H * 4), Image.NEAREST).save(
        os.path.join(out, "languages_board_preview.png"))


if __name__ == "__main__":
    main()
