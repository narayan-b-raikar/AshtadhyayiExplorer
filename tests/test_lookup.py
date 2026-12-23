# Ashtadhyayi Explorer: checks of the dictionary look-up (no window needed).
#     python tests/test_lookup.py
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ashx import appstate, i18n  # noqa: E402

i18n.install("en")
appstate.init(tempfile.mkdtemp())

from ashx import koshaindex, lookup  # noqa: E402

failures = []


def check(condition, what):
    print(("ok   " if condition else "FAIL ") + what)
    if not condition:
        failures.append(what)


for code, expected in (("P", "पुंलिङ्गम्"), ("PN", "पुंलिङ्गम्, नपुंसकलिङ्गम्"), ("PB", "पुंलिङ्गम्, बहुवचनम्"),
                       ("V", "त्रिलिङ्गम्"), ("M, N", "पुंलिङ्गम्, नपुंसकलिङ्गम्"), ("पुंनपुंसक", "पुंलिङ्गम्, नपुंसकलिङ्गम्"),
                       ("avyaya", "अव्ययम्"), ("?", "")):
    check(lookup.lingaName(code) == expected, f"gender {code!r} is {expected!r}")


# The order of the meanings: Shabdakalpadruma, Vachaspatyam, Bharati kosha, the koshas, then Hindi
# (Apte first), English, English to Sanskrit, Kannada, and German, French, Latin last.
order = [name for name, *_rest in lookup.ordered()]
check(order[:7] == ["skd", "vcp", "bharati", "amara", "halayudha", "yaadavakosha", "armh"],
      "Shabdakalpadruma, Vachaspatyam, Bharati kosha, then the koshas come first")
languages = [language for _name, language, *_rest in lookup.ordered()]
firsts = [code for i, code in enumerate(languages) if code not in languages[:i]]
check(firsts == ["sa", "hi", "en", "ensa", "kn", "de", "fr", "la"],
      "Sanskrit, then Hindi, English, English to Sanskrit, Kannada, then German, French, Latin")
check(order[languages.index("hi")] == "aptehindi", "Apte is the first Hindi dictionary")


def names(word):
    return [name for name, _language, _entries, _count in lookup.lookup(word)]


def amara(word):
    return next((entries for name, _l, entries, _c in lookup.lookup(word) if "Amarakosha" in name), None)


for word in ("अमरः", "देवता", "इन्द्रः", "ಅಮರ"):
    check(amara(word) is not None, f"{word} is found in the Amarakosha")
entries = amara("अमरः") or [""]
check("पर्यायाः" in entries[0] and "1.1.7" in entries[0], "an Amarakosha entry has the synonyms and the verse")
check(any("Halayudha" in n for n in names("धर्म")), "धर्म is found in the Halayudha kosha")
check(any("Vaijayanti" in n for n in names("धर्म")), "धर्म is found in the Vaijayanti")
check(any("Vachaspatyam" in n for n in names("धर्म")), "धर्म is found in the Vachaspatyam")
check(any("English-Sanskrit" in n for n in names("Abandon")), "Abandon is found in an English-Sanskrit dictionary")
check(not any("Böhtlingk" in n for n in names("धर्म")), "the German dictionaries are not used until chosen")
check(lookup.suggestions("बर्हिर्मु")[:1] == ["बर्हिर्मुख"], "suggestions come from the Amarakosha words too")

# Every kosha file of this version is known by name; a dictionary or a book of verses that the
# website adds later is found by its file.
lookup.refresh()
check(len(lookup.DICTIONARIES) == len(lookup.KNOWN_DICTIONARIES), "every dictionary here is known by name")
check(lookup.bookFiles() == [], "every book of verses here is known by name")


class _NewFiles:
    """The texts here, and two files the website might add later."""
    def __init__(self, store):
        self.store = store
        self.added = {"kosha/newdict.json": {"name": "नूतनकोशः", "data": {"words": {"धर्म": "1"}, "text": {"1": "x"}}},
                      "kosha/newbook.json": {"name": "नूतनग्रन्थः", "data": [{"num": "1", "text": "", "words": []}]}}

    def paths(self):
        return list(self.store.paths()) + list(self.added)

    def tryLoad(self, path, default=None):
        return self.added[path] if path in self.added else self.store.tryLoad(path, default)


real = appstate.store
appstate.store = _NewFiles(real)
lookup.refresh()
check(lookup.DICTIONARIES[-1] == ("newdict", "", "नूतनकोशः", "नूतनकोशः"), "a new dictionary file is searched too")
check([b[0] for b in lookup.bookFiles()] == ["newbook"], "a new book of verses is shown in the Dictionaries")
appstate.store = real
lookup.refresh()

print("Making the index of the dictionaries...")
koshaindex.make()
koshaindex._ready = True
check(amara("अमरः") == entries, "the index gives the same Amarakosha entry")
lookup.setOff(lookup.defaultOff() + ["amara"])
check(amara("अमरः") is None, "a dictionary that is not chosen is not used")

print(f"{len(failures)} failed." if failures else "All passed.")
sys.exit(1 if failures else 0)
