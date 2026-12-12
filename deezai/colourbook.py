# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The colour book: traditional Japanese colours, and the colours of the solar system.

Reference data only. The Index draws its circles in colours from the Japanese list and sits on the space palette.
The colour values are the closest matches I know for each traditional name, not an official standard: check them
against a reference you trust before relying on them for anything but looks.
"""

# (romaji, kanji, plain English, hex, what it looks like)
JAPANESE = [
    ("nezumi-iro", "鼠色", "Mouse grey", "#949495", "a soft, neutral grey"),
    ("gin-nezumi", "銀鼠", "Silver mouse", "#AFAFB0", "a pale silvery grey"),
    ("asagi-iro", "浅葱色", "Pale spring-onion teal", "#00A3AF", "a clear blue-green"),
    ("ai-iro", "藍色", "Indigo dye", "#165E83", "the deep blue of indigo cloth"),
    ("kon-iro", "紺色", "Navy", "#0F2540", "a very dark blue"),
    ("ruri-iro", "瑠璃色", "Lapis lazuli", "#1E50A2", "a rich jewel blue"),
    ("fuji-iro", "藤色", "Wisteria", "#BBBCDE", "a pale blue-violet"),
    ("sakura-iro", "桜色", "Cherry blossom", "#FEF4F4", "the faintest pink"),
    ("toki-iro", "鴇色", "Crested ibis pink", "#F4B3C2", "a soft pink"),
    ("kurenai", "紅", "Deep red", "#CB1B45", "a strong crimson"),
    ("shu-iro", "朱色", "Vermilion", "#EB6101", "a bright red-orange"),
    ("yamabuki-iro", "山吹色", "Kerria gold", "#F8B500", "a warm golden yellow"),
    ("wakakusa-iro", "若草色", "Young grass", "#C3D825", "a fresh yellow-green"),
    ("kinari-iro", "生成り色", "Undyed cream", "#FBFAF0", "the off-white of raw cloth"),
]
BY_NAME = {c[0]: c[3] for c in JAPANESE}

# How the Index uses them: soft colours that stay quiet on a dark sky.
INDEX = {"subject": "asagi-iro", "guide": "gin-nezumi", "pole": "kinari-iro",
         "types": {"places": "fuji-iro", "links": "yamabuki-iro"},
         "slices": ["asagi-iro", "fuji-iro", "yamabuki-iro", "toki-iro", "ruri-iro", "wakakusa-iro", "shu-iro", "gin-nezumi"]}   # slices take these in turn

# The solar system, picked by hand from how each body looks. Not sampled from photographs.
SPACE = {"void": "#05070D", "deep": "#0A0F1E", "sun": "#FFC878", "venus": "#E8D9A8", "earth": "#346EBE", "mars": "#C1603E",
         "jupiter": "#D6A876", "saturn": "#ECD08C", "neptune": "#3C50C8", "star": "#EAF0FF"}


def palette():
    """What the Index page needs: circle colours as hex values, and the space colours."""
    return {"subject": BY_NAME[INDEX["subject"]], "guide": BY_NAME[INDEX["guide"]], "pole": BY_NAME[INDEX["pole"]],
            "types": {t: BY_NAME[n] for t, n in INDEX["types"].items()}, "slices": [BY_NAME[n] for n in INDEX["slices"]],
            "space": dict(SPACE)}
