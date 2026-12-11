# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Which dhatu a verb form comes from: पठति is पठँ, लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्.

The forms are the ones ashtadhyayi.com lists for every dhatu, read backwards:
- the tinanta forms of the active voice (kartari) in the ten lakaras, parasmaipada and atmanepada
  (dhatu/dhatuforms_vidyut_shuddha_kartari.txt), and
- the krdanta forms (dhatu/dhatuforms_krut.txt): भूतः (क्त), भूत्वा (क्त्वा), भवितुम् (तुमुन्) and others.

Not in the data, so not found: the passive and impersonal forms (पठ्यते), causative, desiderative and
intensive forms (पाठयति, पिपठिषति), and the forms with an upasarga. A form with an upasarga is tried
again without it: when the two simply join (अनुभवति = अनु + भवति, आगच्छति = आ + गच्छति), with the
common sandhi of an upasarga before a vowel (उपागच्छत् = उप + अगच्छत्, उपैति = उप + एति, अभ्यगच्छत् = अभि + अगच्छत्,
अध्येति = अधि + एति, अन्वभवत् = अनु + अभवत्) and with सम्, निस्, दुस् written सं, सङ्, निष्, दुश् and so on.
Other sandhi (सन्दधाति, उच्चरति) is not undone.
"""

import threading

from . import appstate, sections
from .search import needleOf

TIN_FILE = "dhatu/dhatuforms_vidyut_shuddha_kartari.txt"
KRUT_FILE = "dhatu/dhatuforms_krut.txt"

UPASARGAS = ("प्र", "परा", "अप", "सम्", "अनु", "अव", "निस्", "निर्", "दुस्", "दुर्", "वि", "आ", "नि", "अधि", "अपि",
             "अति", "सु", "उत्", "उद्", "अभि", "प्रति", "परि", "उप")
# other spellings of an upasarga before a consonant: (as written, the upasarga)
_SPELLINGS = (("सं", "सम्"), ("सङ्", "सम्"), ("सञ्", "सम्"), ("सण्", "सम्"), ("सन्", "सम्"), ("निष्", "निस्"),
              ("निश्", "निस्"), ("निः", "निस्"), ("दुष्", "दुस्"), ("दुश्", "दुस्"), ("दुः", "दुस्"), ("उच्", "उत्"),
              ("उज्", "उत्"), ("उल्", "उत्"), ("उन्", "उत्"))
# a + vowel: what the two become, and the vowels it can come from
_JOINED = {"ा": ("अ", "आ"), "े": ("इ", "ई"), "ो": ("उ", "ऊ"), "ै": ("ए", "ऐ"), "ौ": ("ओ", "औ")}
_VOWEL_OF_SIGN = {"ा": "आ", "ि": "इ", "ी": "ई", "ु": "उ", "ू": "ऊ", "ृ": "ऋ", "े": "ए", "ै": "ऐ", "ो": "ओ", "ौ": "औ"}

# an anusvara before a stop is written as the nasal of its class: भवंति -> भवन्ति
_NASAL = {}
for _nasal, _letters in (("ङ्", "कखगघ"), ("ञ्", "चछजझ"), ("ण्", "टठडढ"), ("न्", "तथदध"), ("म्", "पफबभ")):
    for _letter in _letters:
        _NASAL[_letter] = _nasal

_lock = threading.Lock()
_index = None


def forget():
    """After a data update: build the index again the next time."""
    global _index
    with _lock:
        _index = None


def normal(text):
    """The form as the data writes it: in Devanagari, with an anusvara before a stop as a nasal."""
    text = needleOf(text).replace(" ", "")
    result = []
    for index, letter in enumerate(text):
        following = text[index + 1] if index + 1 < len(text) else ""
        result.append(_NASAL[following] if letter == "ं" and following in _NASAL else letter)
    return "".join(result)


def index():
    """{form: [(baseindex, kind, key, cell)]}. kind is "tin" (key such as plat, cell 0 to 8) or "krut"
    (key such as क्त). Made once from the two files, in about a second."""
    global _index
    with _lock:
        if _index is not None:
            return _index
        found = {}

        def add(form, entry):
            form = form.strip()
            if form:
                entries = found.setdefault(form, [])
                if entry not in entries:
                    entries.append(entry)

        tin = sections.mapping(TIN_FILE)
        for base, lakaras in tin.items():
            if not isinstance(lakaras, dict):
                continue
            for key, cells in lakaras.items():
                for cell, value in enumerate(str(cells or "").split(";")):
                    for form in value.split(","):
                        add(normal(form), (base, "tin", key, cell))
        krut = sections.mapping(KRUT_FILE)
        for base, suffixes in krut.items():
            if not isinstance(suffixes, dict):
                continue
            for key, value in suffixes.items():
                for form in str(value or "").split(","):
                    add(normal(form), (base, "krut", key, 0))
        _index = found
        return _index


def analyse(text):
    """The analyses of a verb form: [{"base", "kind", "key", "cell", "upasarga", "form"}], the forms
    without an upasarga first. Empty when the form is not in the data."""
    form = normal(text)
    if len(form) < 2:
        return []
    forms = index()
    results = []
    for base, kind, key, cell in forms.get(form, []):
        results.append({"base": base, "kind": kind, "key": key, "cell": cell, "upasarga": "", "form": form})
    if not results:
        for upasarga, rest in withoutUpasarga(form):
            for base, kind, key, cell in forms.get(rest, []):
                entry = {"base": base, "kind": kind, "key": key, "cell": cell, "upasarga": upasarga, "form": rest}
                if entry not in results:
                    results.append(entry)
    return results


def withoutUpasarga(form):
    """[(upasarga, the form without it)] for every way the form can start with an upasarga."""
    found = []

    def add(upasarga, rest):
        if len(rest) >= 2 and (upasarga, rest) not in found:
            found.append((upasarga, rest))

    for upasarga in UPASARGAS:
        if form.startswith(upasarga):
            add(upasarga, form[len(upasarga):])
        final = upasarga[-1]
        if final not in "्ािीुूृेैोौ" or final == "ा":
            # ending in अ (उप, प्र) or आ (परा, आ): उप + अगच्छत् = उपागच्छत्, उप + एति = उपैति
            stem = upasarga[:-1] if final == "ा" else upasarga
            for sign, vowels in _JOINED.items():
                if form.startswith(stem + sign):
                    for vowel in vowels:
                        add(upasarga, vowel + form[len(stem) + 1:])
        elif final in "िु":
            # ending in इ (अभि, अधि) or उ (अनु): before a vowel it becomes य् or व्
            stem = upasarga[:-1] + ("्य" if final == "ि" else "्व")
            if form.startswith(stem) and len(form) > len(stem):
                after = form[len(stem)]
                if after in _VOWEL_OF_SIGN:
                    add(upasarga, _VOWEL_OF_SIGN[after] + form[len(stem) + 1:])
                elif after not in "्ं":
                    add(upasarga, "अ" + form[len(stem):])
    for spelling, upasarga in _SPELLINGS:
        if form.startswith(spelling):
            add(upasarga, form[len(spelling):])
    return found


def lakaraName(key):
    """plat -> लट्, परस्मैपदम्."""
    pada = next((name for code, name in sections.PADA_OF_FORMS if key.startswith(code)), "")
    lakara = next((name for code, name in sections.LAKARA if key[1:] == code), key)
    return f"{lakara}, {pada}" if pada else lakara


def describe(analysis):
    """What the form is, in words: 'लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्' or 'कृत् क्त'."""
    if analysis["kind"] == "tin":
        cell = analysis["cell"]
        text = f"{lakaraName(analysis['key'])}, {sections.PURUSHA[cell // 3]}, {sections.VACHANA[cell % 3]}"
    else:
        text = f"कृत् {analysis['key']}"
    if analysis["upasarga"]:
        text = f"उपसर्गः {analysis['upasarga']} + {analysis['form']}, {text}"
    return text


def label(analysis):
    """One line for the list of choices: the dhatu, its meaning, gana and number, then the analysis."""
    item = sections.dhatuIndex().get(analysis["base"], {})
    gana = sections.GANA.get(str(item.get("gana", "")), "")
    dhatu = sections.dhatuLabel(item) or analysis["base"]
    return appstate.show(f"{dhatu} ({gana}, {analysis['base']}): {describe(analysis)}")


def path(analysis):
    """The place of the forms in the Explorer: the table of that lakara, or the krdanta forms."""
    base = sections.dhatuPath(analysis["base"])
    if analysis["kind"] == "tin":
        return f"{base}/tin/{analysis['key']}"
    return f"{base}/krut"
