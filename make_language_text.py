"""On-screen text for the non-English menus (boards, hint line, menus).

The device font (terminalio) is ASCII only: no Hebrew, Arabic, Japanese,
not even Italian's "ì". So every non-English word on screen is drawn here,
on the PC, where the Noto fonts and text shaping (right-to-left, Arabic
joining) are available:

  * Board art. The English boards carry words in the picture (WATER, APPLE,
    ... on food_board.bmp; FOOD DRINK on base_board.bmp). Each language
    gets a copy with those words repainted:
        menus/images/base/base_board_<code>.bmp
        menus/images/food/food_board_<code>.bmp
  * Hint line (the item description at the bottom of the screen). Each
    language gets a tiny BDF font, menus/fonts/hints_<code>.bdf, in which
    every whole phrase is ONE glyph at a private-use code point
    (U+E000 + n). The menu header names the font (`hint_font`) and each
    item its glyph (`hint_glyph = n`); machine.py shows chr(0xE000 + n)
    in that font. Shaping and direction are baked into the glyph, so the
    device needs no bidi or shaping code.
    Right-to-left menus also set `hint_align = right`.
  * Bathroom layout (unit 2): base_board_bath_<code>.bmp also translates
    the WC tile, and base_fruitjam_bath_<code>.menu is made from
    base_fruitjam_bath.menu the same way.
  * Menus. base_fruitjam_<code>.menu and food_fruitjam_<code>.menu are
    regenerated from the English menus: same cells, the language's sounds
    (button_sounds/<code>/, see make_language_phrases.py), board, hint
    font, and native `text_description`. `label` stays English: it only
    appears in the serial log.

Needs Pillow with libraqm and the Noto fonts (fonts-noto, fonts-noto-cjk).

Usage: python3 make_language_text.py            # all languages
       python3 make_language_text.py he ar       # just these
"""

import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NOTO = "/usr/share/fonts/truetype/noto/"
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONTS = {
    "latin": NOTO + "NotoSans-Bold.ttf",
    "he": NOTO + "NotoSansHebrew-Bold.ttf",
    "ar": NOTO + "NotoSansArabic-Bold.ttf",
    "ja": CJK,
    # Noto Sans Hebrew has no "?"; DejaVu has Hebrew and Latin punctuation.
    "he_hint": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
}
INK = (30, 26, 29)
CREAM = (249, 232, 172)
FOOD_GREY = (215, 215, 215)

# Per language: script (font + direction), board words, hint text per cell.
# Cell keys are the [section] names in base_fruitjam.menu/food_fruitjam.menu.
TEXT = {
    "it": {
        "script": "latin", "name": "Italian",
        "board": {"water": "ACQUA", "apple": "MELA", "milk": "LATTE",
                  "banana": "BANANA", "cracker": "CRACKER",
                  "back_button": "INDIETRO", "bathroom": "BAGNO",
                  "fooddrink": ("CIBO", "BEVANDE")},
        "hint": {"yes": "Sì", "no": "No",
                 "thankyou": "Per favore e grazie",
                 "howmuch": "Quanto costa quello?",
                 "swaplang": "Scegli la lingua",
                 "fooddrink": "Cibo e bevande",
                 "water": "Voglio dell'acqua", "apple": "Voglio una mela",
                 "milk": "Voglio del latte", "banana": "Voglio una banana",
                 "cracker": "Voglio un cracker", "back_button": "Indietro",
                 "bathroom": "Devo andare in bagno"},
    },
    "he": {
        "script": "he", "name": "Hebrew",
        "board": {"water": "מים", "apple": "תפוח", "milk": "חלב",
                  "banana": "בננה", "cracker": "קרקר",
                  "back_button": "חזרה", "bathroom": "שירותים",
                  "fooddrink": ("אוכל", "ושתייה")},
        "hint": {"yes": "כן", "no": "לא",
                 "thankyou": "בבקשה ותודה",
                 "howmuch": "כמה זה עולה?",
                 "swaplang": "בחירת שפה",
                 "fooddrink": "אוכל ושתייה",
                 "water": "אפשר מים?", "apple": "אפשר תפוח?",
                 "milk": "אפשר חלב?", "banana": "אפשר בננה?",
                 "cracker": "אפשר קרקר?", "back_button": "חזרה",
                 "bathroom": "שירותים, בבקשה"},
    },
    "ar": {
        "script": "ar", "name": "Arabic",
        "board": {"water": "ماء", "apple": "تفاحة", "milk": "حليب",
                  "banana": "موزة", "cracker": "بسكويت",
                  "back_button": "رجوع", "bathroom": "حمام",
                  "fooddrink": ("طعام", "وشراب")},
        "hint": {"yes": "نعم", "no": "لا",
                 "thankyou": "من فضلك، وشكراً",
                 "howmuch": "بكم هذا؟",
                 "swaplang": "اختر اللغة",
                 "fooddrink": "طعام وشراب",
                 "water": "أريد ماءً", "apple": "أريد تفاحة",
                 "milk": "أريد حليباً", "banana": "أريد موزة",
                 "cracker": "أريد بسكويتاً", "back_button": "رجوع",
                 "bathroom": "أحتاج إلى الحمام"},
    },
    "ja": {
        "script": "ja", "name": "Japanese",
        "board": {"water": "おみず", "apple": "りんご", "milk": "ぎゅうにゅう",
                  "banana": "バナナ", "cracker": "クラッカー",
                  "back_button": "もどる", "bathroom": "トイレ",
                  "fooddrink": ("たべもの", "のみもの")},
        "hint": {"yes": "はい", "no": "いいえ",
                 "thankyou": "おねがいします、ありがとう",
                 "howmuch": "それはいくらですか",
                 "swaplang": "ことばをえらぶ",
                 "fooddrink": "たべもの・のみもの",
                 "water": "おみず", "apple": "りんご",
                 "milk": "ぎゅうにゅう", "banana": "バナナ",
                 "cracker": "クラッカー", "back_button": "もどる",
                 "bathroom": "トイレにいきたい"},
    },
}

FOOD_CELLS = ["water", "apple", "milk", "banana", "cracker", "back_button"]
COLS = [(0, 53), (53, 107), (107, 160)]
HINT_W, HINT_H = 156, 14       # glyph box for the hint line (160 px screen)


def font_for(script, size):
    return ImageFont.truetype(FONTS[script], size)


def shaping(script):
    if script in ("he", "ar", "he_hint"):
        return {"direction": "rtl", "language": script[:2]}
    return {}


def fit(draw, text, script, max_w, start, smallest=6):
    """Largest font size <= start whose rendering fits max_w."""
    for size in range(start, smallest - 1, -1):
        f = font_for(script, size)
        box = draw.textbbox((0, 0), text, font=f, **shaping(script))
        if box[2] - box[0] <= max_w:
            return f, box
    return f, box


def draw_centred(draw, cx, cy, text, script, max_w, start):
    f, box = fit(draw, text, script, max_w, start)
    w, h = box[2] - box[0], box[3] - box[1]
    draw.text((cx - w / 2 - box[0], cy - h / 2 - box[1]), text, font=f,
              fill=INK, **shaping(script))


def make_boards(code, spec):
    s = spec["script"]
    big = 9 if s == "latin" else 11
    # Food: repaint the word strip under each picture.
    im = Image.open(os.path.join(HERE, "menus/images/food/food_board.bmp"))
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    for i, key in enumerate(FOOD_CELLS):
        x0, x1 = COLS[i % 3]
        strip = (46, 63) if i < 3 else (109, 127)
        d.rectangle((x0 + 1, strip[0], x1 - 2, strip[1]), fill=FOOD_GREY)
        draw_centred(d, (x0 + x1) / 2, (strip[0] + strip[1]) / 2 + 1,
                     spec["board"][key], s, x1 - x0 - 4, big)
    im.save(os.path.join(HERE, "menus/images/food/food_board_%s.bmp" % code))
    # Base: repaint the inside of the Food/Drink tile (cell 6).
    im = Image.open(os.path.join(HERE, "menus/images/base/base_board.bmp"))
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((113, 74, 153, 117), fill=CREAM)
    l1, l2 = spec["board"]["fooddrink"]
    draw_centred(d, 133, 88, l1, s, 38, big)
    draw_centred(d, 133, 104, l2, s, 38, big)
    im.save(os.path.join(HERE, "menus/images/base/base_board_%s.bmp" % code))
    # Bathroom layout (unit 2): same Food/Drink tile, plus the WC tile in
    # cell 4.
    im = Image.open(os.path.join(HERE, "menus/images/base/base_board_bath.bmp"))
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((113, 74, 153, 117), fill=CREAM)
    draw_centred(d, 133, 88, l1, s, 38, big)
    draw_centred(d, 133, 104, l2, s, 38, big)
    d.rectangle((6, 74, 46, 117), fill=CREAM)
    draw_centred(d, 26, 96, spec["board"]["bathroom"], s, 38, big + 3)
    im.save(os.path.join(HERE,
                         "menus/images/base/base_board_bath_%s.bmp" % code))


def glyph_bitmap(text, script):
    """1-bit glyph of a whole phrase, at most HINT_W x HINT_H."""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    script = "he_hint" if script == "he" else script
    f, box = fit(probe, text, script, HINT_W, 12 if script != "latin" else 11)
    tw = min(HINT_W, box[2] - box[0] + 2)
    w = tw   # right-to-left menus right-align the label (hint_align)
    im = Image.new("L", (w, HINT_H), 0)
    d = ImageDraw.Draw(im)
    h = box[3] - box[1]
    d.text((w - tw + 1 - box[0], (HINT_H - h) // 2 - box[1]), text, font=f,
           fill=255, **shaping(script))
    return im.point(lambda v: 255 if v >= 110 else 0)


def make_hint_font(code, spec, order):
    """BDF with one glyph per phrase; returns {cell: glyph index}."""
    glyphs, index = [], {}
    for key in order:
        if key in spec["hint"]:
            index[key] = len(glyphs)
            glyphs.append(glyph_bitmap(spec["hint"][key], spec["script"]))
    out = ["STARTFONT 2.1", "FONT hints_%s" % code,
           "SIZE %d 75 75" % HINT_H,
           "FONTBOUNDINGBOX %d %d 0 -3" % (HINT_W, HINT_H),
           "STARTPROPERTIES 2", "FONT_ASCENT %d" % (HINT_H - 3),
           "FONT_DESCENT 3", "ENDPROPERTIES",
           "CHARS %d" % (len(glyphs) + 1)]
    # A space, so a label that briefly holds " " still has a glyph.
    out += ["STARTCHAR space", "ENCODING 32", "SWIDTH 500 0", "DWIDTH 4 0",
            "BBX 1 1 0 0", "BITMAP", "00", "ENDCHAR"]
    for n, im in enumerate(glyphs):
        w, h = im.size
        out += ["STARTCHAR hint%d" % n, "ENCODING %d" % (0xE000 + n),
                "SWIDTH %d 0" % (w * 72), "DWIDTH %d 0" % w,
                "BBX %d %d 0 -3" % (w, h), "BITMAP"]
        px = im.load()
        nbytes = (w + 7) // 8
        for y in range(h):
            row = 0
            for x in range(w):
                if px[x, y]:
                    row |= 1 << (nbytes * 8 - 1 - x)
            out.append("%0*X" % (nbytes * 2, row))
        out.append("ENDCHAR")
    out.append("ENDFONT")
    os.makedirs(os.path.join(HERE, "menus/fonts"), exist_ok=True)
    with open(os.path.join(HERE, "menus/fonts/hints_%s.bdf" % code), "w") as fp:
        fp.write("\n".join(out) + "\n")
    # Preview strip for a human to eyeball.
    return index, glyphs


def sections(path):
    return re.findall(r"^\[(\w+)\]", open(path, encoding="utf-8").read(), re.M)


def translate_menu(src, dst, code, spec, index, kind):
    """Rewrite an English menu into the language's twin."""
    text = open(os.path.join(HERE, src), encoding="utf-8").read()
    name = spec["name"]
    head = ("# GENERATED by make_language_text.py from %s -- edit that\n"
            "# script (or the English menu), not this file.\n"
            "# %s: %s audio, %s board, hint line from fonts/hints_%s.bdf.\n\n"
            % (src.split("/")[-1], name, name, name, code))
    out, section = [], None
    for line in text.split("\n"):
        m = re.match(r"^\[(\w+)\]", line)
        if m:
            section = m.group(1)
        if line.startswith("#"):
            continue
        if section == "menu":
            if line.startswith("name ="):
                line = line + " (%s)" % name
            elif line.startswith("background ="):
                line = re.sub(r"(\w+)\.bmp", r"\1_%s.bmp" % code, line)
                line += "\nhint_font = fonts/hints_%s.bdf" % code
                if spec["script"] in ("he", "ar"):
                    line += "\nhint_align = right"
            elif line.startswith("back ="):
                line = "back = base_fruitjam_%s.menu" % code
        elif section in spec["hint"]:
            if line.startswith("text_description ="):
                line = "text_description = " + spec["hint"][section]
                line += "\nhint_glyph = %d" % index[section]
            elif line.startswith("sound ="):
                stem = os.path.splitext(line.split("/")[-1])[0]
                line = "sound = /button_sounds/%s/%s.mp3" % (code, stem)
            elif line.startswith("submenu = food_fruitjam.menu"):
                line = "submenu = food_fruitjam_%s.menu" % code
        out.append(line)
    body = "\n".join(out).lstrip("\n")
    path = os.path.join(HERE, dst)
    with open(path + ".tmp", "w", encoding="utf-8") as fp:
        fp.write(head + body)
    os.replace(path + ".tmp", path)


def main(argv):
    codes = [a for a in argv if a in TEXT] or list(TEXT)
    base_src, food_src = "menus/base_fruitjam.menu", "menus/food_fruitjam.menu"
    bath_src = "menus/base_fruitjam_bath.menu"
    order = sections(os.path.join(HERE, base_src)) + \
        sections(os.path.join(HERE, food_src))
    # New cells go last so existing glyph numbers never move.
    order += [k for k in sections(os.path.join(HERE, bath_src))
              if k not in order]
    previews = []
    for code in codes:
        spec = TEXT[code]
        make_boards(code, spec)
        index, glyphs = make_hint_font(code, spec, order)
        translate_menu(base_src, "menus/base_fruitjam_%s.menu" % code,
                       code, spec, index, "base")
        translate_menu(food_src, "menus/food_fruitjam_%s.menu" % code,
                       code, spec, index, "food")
        translate_menu(bath_src, "menus/base_fruitjam_bath_%s.menu" % code,
                       code, spec, index, "base")
        previews.append((code, glyphs))
        print(code, "boards, hints_%s.bdf (%d phrases), 3 menus"
              % (code, len(glyphs)))
    if "--preview" in argv:
        rows = sum(len(g) for _, g in previews)
        im = Image.new("L", (HINT_W + 4, rows * (HINT_H + 2)), 40)
        y = 0
        for _, gl in previews:
            for g in gl:
                im.paste(g, (2, y))
                y += HINT_H + 2
        im.resize((im.size[0] * 3, im.size[1] * 3), Image.NEAREST).save(
            argv[argv.index("--preview") + 1])


if __name__ == "__main__":
    main(sys.argv[1:])
