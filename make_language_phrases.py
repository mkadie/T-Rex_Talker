"""Generate the non-English phrase sets with gTTS (same voice as English).

make_phrases.py speaks each menu item's English `text_description`. The
other languages need translated text, so it lives here, one table per
language. Each language has its own pair of menus (base_fruitjam_<code>.menu,
food_fruitjam_<code>.menu) whose `sound` keys point into
/button_sounds/<code>/, plus an announcement clip lang_<code>.mp3 that the
language picker (languages_fruitjam.menu) plays when you choose it.

Translation choices
  * Food items follow the English menu ("I want water"), not the single
    words of the Japanese set.
  * Hebrew "I want" is gendered (rotze / rotza), so the food phrases use
    the gender-neutral "Efshar ...?" ("May I have ...?").
  * Arabic is Modern Standard Arabic; "uridu" (I want) is the same for
    both genders.
  * Bathroom ("I need the bathroom", the Bathroom home layout used by
    unit 2): Hebrew again avoids the gendered verb ("Bathroom, please").
  * Japanese (ja) was made before this script (Oct 2026) and is kept as
    recorded; its table is here for reference and to regenerate it.

Output: 44.1 kHz mono 64 kbps MP3, like the English set.
Needs network (gTTS calls Google) and PyAV (pip install av gtts).

Usage:
    python3 make_language_phrases.py he ar it     # regenerate these
    python3 make_language_phrases.py --dry-run he # print, call nothing
    python3 make_language_phrases.py --only bathroom he ar it ja
"""

import io
import os
import sys

SAMPLE_RATE = 44100
BITRATE = 64000

# key -> file stem in /button_sounds/<code>/
LANGS = {
    "it": {
        "gtts": "it",
        "name": "Italiano",
        "phrases": {
            "lang_it": "Italiano",
            "yes": "Sì.",
            "no": "No.",
            "please_and_thank_you": "Per favore e grazie.",
            "how_much_for_that": "Quanto costa quello?",
            "water": "Voglio dell'acqua.",
            "apple": "Voglio una mela.",
            "milk": "Voglio del latte.",
            "banana": "Voglio una banana.",
            "cracker": "Voglio un cracker.",
            "bathroom": "Devo andare in bagno.",
        },
    },
    "he": {
        "gtts": "iw",
        "name": "עברית",
        "phrases": {
            "lang_he": "עברית",
            "yes": "כן.",
            "no": "לא.",
            "please_and_thank_you": "בבקשה ותודה.",
            "how_much_for_that": "כמה זה עולה?",
            "water": "אפשר מים?",
            "apple": "אפשר תפוח?",
            "milk": "אפשר חלב?",
            "banana": "אפשר בננה?",
            "cracker": "אפשר קרקר?",
            "bathroom": "שירותים, בבקשה.",
        },
    },
    "ar": {
        "gtts": "ar",
        "name": "العربية",
        "phrases": {
            "lang_ar": "العربية",
            "yes": "نعم.",
            "no": "لا.",
            "please_and_thank_you": "من فضلك، وشكراً.",
            "how_much_for_that": "بكم هذا؟",
            "water": "أريد ماءً.",
            "apple": "أريد تفاحة.",
            "milk": "أريد حليباً.",
            "banana": "أريد موزة.",
            "cracker": "أريد بسكويتاً.",
            "bathroom": "أحتاج إلى الحمام.",
        },
    },
    "ja": {
        "gtts": "ja",
        "name": "日本語",
        "phrases": {
            "lang_ja": "日本語",
            "yes": "はい",
            "no": "いいえ",
            "please_and_thank_you": "お願いします、ありがとう",
            "how_much_for_that": "それはいくらですか",
            "water": "お水",
            "apple": "りんご",
            "milk": "牛乳",
            "banana": "バナナ",
            "cracker": "クラッカー",
            "bathroom": "トイレにいきたい",
        },
    },
}


def synth(text, lang, dest):
    """gTTS -> 44.1 kHz mono MP3 at `dest` (written atomically)."""
    import av
    from gtts import gTTS

    raw = io.BytesIO()
    gTTS(text, lang=lang).write_to_fp(raw)
    raw.seek(0)

    tmp = dest + ".tmp"
    src = av.open(raw, format="mp3")
    out = av.open(tmp, "w", format="mp3")
    stream = out.add_stream("libmp3lame", rate=SAMPLE_RATE)
    stream.codec_context.layout = "mono"
    stream.codec_context.bit_rate = BITRATE
    resampler = av.AudioResampler(format=stream.codec_context.format.name, layout="mono",
                                  rate=SAMPLE_RATE)
    for frame in src.decode(audio=0):
        frame.pts = None
        for rf in resampler.resample(frame):
            for pkt in stream.encode(rf):
                out.mux(pkt)
    for rf in resampler.resample(None):
        for pkt in stream.encode(rf):
            out.mux(pkt)
    for pkt in stream.encode(None):
        out.mux(pkt)
    out.close()
    src.close()
    os.replace(tmp, dest)


def main(argv):
    dry = "--dry-run" in argv
    only = None
    if "--only" in argv:
        i = argv.index("--only")
        only = set(argv[i + 1].split(","))
        argv = argv[:i] + argv[i + 2:]
    codes = [a for a in argv if not a.startswith("-")] or ["he", "ar", "it"]
    here = os.path.dirname(os.path.abspath(__file__))
    for code in codes:
        spec = LANGS[code]
        folder = os.path.join(here, "button_sounds", code)
        os.makedirs(folder, exist_ok=True)
        for stem, text in spec["phrases"].items():
            if only and stem not in only:
                continue
            dest = os.path.join(folder, stem + ".mp3")
            print("%s  %-22s %s" % (code, stem, text))
            if not dry:
                synth(text, spec["gtts"], dest)


if __name__ == "__main__":
    main(sys.argv[1:])
