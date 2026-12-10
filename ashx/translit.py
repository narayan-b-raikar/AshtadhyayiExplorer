# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Showing the Devanagari text in another script (View, Script).

Indian scripts follow the same Unicode layout as Devanagari, so a letter moves to the same place in
the other block; a letter the other script lacks stays in Devanagari. IAST is written by rule.
"""

import unicodedata

SCRIPTS = (
    ("devanagari", "देवनागरी"),
    ("kannada", "ಕನ್ನಡ"),
    ("telugu", "తెలుగు"),
    ("malayalam", "മലയാളം"),
    ("tamil", "தமிழ்"),
    ("gujarati", "ગુજરાતી"),
    ("bengali", "বাংলা"),
    ("gurmukhi", "ਗੁਰਮੁਖੀ"),
    ("oriya", "ଓଡ଼ିଆ"),
    ("iast", "IAST (Roman)"),
)
_BLOCKS = {"bengali": 0x0980, "gurmukhi": 0x0A00, "gujarati": 0x0A80, "oriya": 0x0B00, "tamil": 0x0B80,
           "telugu": 0x0C00, "kannada": 0x0C80, "malayalam": 0x0D00}
_tables = {}


def _table(script):
    if script not in _tables:
        start = _BLOCKS[script]
        table = {}
        for code in range(0x0900, 0x0980):
            if code in (0x0964, 0x0965):          # danda and double danda are shared by all scripts
                continue
            target = start + (code - 0x0900)
            try:
                unicodedata.name(chr(target))
            except ValueError:
                continue                            # the other script has no such letter
            table[code] = chr(target)
        _tables[script] = table
    return _tables[script]


_IAST_VOWELS = {"अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū", "ऋ": "ṛ", "ॠ": "ṝ", "ऌ": "ḷ",
                "ॡ": "ḹ", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au"}
_IAST_SIGNS = {"ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū", "ृ": "ṛ", "ॄ": "ṝ", "ॢ": "ḷ", "ॣ": "ḹ",
               "े": "e", "ै": "ai", "ो": "o", "ौ": "au"}
_IAST_CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ṅ", "च": "c", "छ": "ch", "ज": "j", "झ": "jh",
              "ञ": "ñ", "ट": "ṭ", "ठ": "ṭh", "ड": "ḍ", "ढ": "ḍh", "ण": "ṇ", "त": "t", "थ": "th", "द": "d",
              "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
              "ल": "l", "ळ": "ḷ", "व": "v", "श": "ś", "ष": "ṣ", "स": "s", "ह": "h"}
_IAST_OTHER = {"ं": "ṃ", "ः": "ḥ", "ँ": "m̐", "ऽ": "'", "्": "", "।": "|", "॥": "||", "ॐ": "oṃ", "़": ""}
_DIGITS = "०१२३४५६७८९"


def _toIast(text):
    out = []
    chars = list(text)
    for i, ch in enumerate(chars):
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch in _IAST_CONS:
            out.append(_IAST_CONS[ch])
            if nxt == "़" and i + 2 < len(chars):
                nxt = chars[i + 2]
            if nxt not in _IAST_SIGNS and nxt != "्":
                out.append("a")
        elif ch in _IAST_VOWELS:
            out.append(_IAST_VOWELS[ch])
        elif ch in _IAST_SIGNS:
            out.append(_IAST_SIGNS[ch])
        elif ch in _IAST_OTHER:
            out.append(_IAST_OTHER[ch])
        elif ch in _DIGITS:
            out.append(str(_DIGITS.index(ch)))
        else:
            out.append(ch)
    return "".join(out)


def convert(text, script="devanagari", westernDigits=False):
    """Devanagari text in the chosen script; westernDigits turns ० to ९ into 0 to 9."""
    if not text:
        return text or ""
    if westernDigits:
        text = text.translate({0x0966 + i: str(i) for i in range(10)})
    if script == "devanagari" or not script:
        return text
    if script == "iast":
        return _toIast(text)
    if script not in _BLOCKS:
        return text
    return text.translate(_table(script))


def toDevanagari(text):
    """Text typed in another Indian script (Kannada and so on) written in Devanagari, for searching."""
    if not text:
        return ""
    result = []
    for ch in text:
        code = ord(ch)
        for start in _BLOCKS.values():
            if start <= code < start + 0x80:
                ch = chr(0x0900 + code - start)
                break
        result.append(ch)
    return "".join(result)


def digits(number, script="devanagari", westernDigits=True):
    """A number written by the program (1.1.1) in the digits the person chose."""
    number = str(number)
    if westernDigits or script == "iast":
        return number
    if script == "devanagari":
        return number.translate({ord(str(i)): _DIGITS[i] for i in range(10)})
    start = _BLOCKS.get(script)
    return number.translate({ord(str(i)): chr(start + 0x66 + i) for i in range(10)}) if start else number
