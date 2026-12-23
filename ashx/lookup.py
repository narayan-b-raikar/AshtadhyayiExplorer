# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Looking up a word in all the dictionaries (Find, Look up in the dictionaries, Ctrl+K).

The dictionaries of ashtadhyayi.com come in three shapes:
- a word index and the text in chunks: name-0.json is {word: "1,2,3"}, name-1.json and on are {id: text};
- one file with both: {"data": {"words": {word: "1,2"}, "text": {id: text}}};
- one file of entries by word: {"data": {word: [entry, ...]}} (Abhyankar, the Kannada dictionary);
- a dictionary in verses: {"data": [{"num", "text", "words": [{word, linga, artha, synonyms}]}]} (Amarakosha,
  Halayudha, Vaijayanti). A word there is shown with its gender, meaning, synonyms and the verse.

The meanings are shown in this order: Shabdakalpadruma, Vachaspatyam and Bharati kosha first, then the koshas
(Amarakosha, Halayudha ...), then the Hindi dictionaries (Apte first), then the English ones; Kannada after them.
The German, French and Latin dictionaries are not used until they are chosen (View, Dictionaries to use).
"""

import re

from . import appstate, koshaindex
from .i18n import L
from .markup import plain
from .translit import toDevanagari

# The languages the meanings are written in, in the order they are shown: Sanskrit first, then Hindi,
# then English and English to Sanskrit; Kannada after them, and German, French and Latin last.
LANGUAGES = (
    ("sa", "संस्कृतम्", "Sanskrit"),
    ("hi", "हिन्दी", "Hindi"),
    ("en", "आङ्ग्लम्", "English"),
    ("ensa", "आङ्ग्लात् संस्कृतम्", "English to Sanskrit"),
    ("kn", "कन्नडम्", "Kannada"),
    ("de", "जर्मन्", "German"),
    ("fr", "फ्रेञ्च्", "French"),
    ("la", "लॅटिन्", "Latin"),
    ("", "अन्याः", "Other"),
)

# The languages whose dictionaries are not used until they are chosen (View, Dictionaries to use).
OFF_BY_DEFAULT = ("de", "fr", "la")

# (name of the files, language of the meanings, Sanskrit name, English name) of the dictionaries
# ashtadhyayi.com is known to have. Within a language the meanings are shown in this order. The Sanskrit ones: Shabdakalpadruma,
# Vachaspatyam and Bharati kosha first, then the koshas (Amarakosha, Halayudha, Vaijayanti,
# Abhidhanaratnamala), then Kridantarupamala. Hindi: Apte first, then any other Hindi dictionary.
KNOWN_DICTIONARIES = (
    ("skd", "sa", "शब्दकल्पद्रुमः", "Shabdakalpadruma"),
    ("vcp", "sa", "वाचस्पत्यम्", "Vachaspatyam"),
    ("bharati", "sa", "भारतीकोशः", "Bharati kosha"),
    ("amara", "sa", "अमरकोशः", "Amarakosha"),
    ("halayudha", "sa", "हलायुधकोशः", "Halayudha kosha"),
    ("yaadavakosha", "sa", "वैजयन्ती", "Vaijayanti (Yadavaprakasha)"),
    ("armh", "sa", "अभिधानरत्नमाला", "Abhidhanaratnamala (Cologne)"),
    ("krm", "sa", "कृदन्तरूपमाला", "Kridantarupamala"),
    ("skk", "kn", "शब्दार्थकौस्तुभः", "Shabdartha Kaustubha"),
    ("aptehindi", "hi", "आप्टे", "Apte"),
    ("abhyankar", "en", "व्याकरणकोशः (अभ्यङ्करः)", "Abhyankar, grammar terms"),
    ("ap90", "en", "आप्टे (आङ्ग्लम्)", "Apte, Sanskrit-English"),
    ("mw", "en", "मोनियर विलियम्स", "Monier-Williams"),
    ("md", "en", "मॅक्डोनल्", "Macdonell"),
    ("wil", "en", "विल्सन्", "Wilson"),
    ("yat", "en", "येट्स्", "Yates"),
    ("shs", "en", "शब्दसागरः", "Shabda-Sagara"),
    ("ben", "en", "बेन्फे", "Benfey"),
    ("cae", "en", "कॅपेलर्", "Cappeller"),
    ("gst", "en", "गोल्ड्स्टुकर्", "Goldstücker"),
    ("mw72", "en", "मोनियर विलियम्स (१८७२)", "Monier-Williams 1872"),
    ("bhs", "en", "बौद्धसङ्करसंस्कृतकोशः", "Buddhist Hybrid Sanskrit (Edgerton)"),
    ("lan", "en", "लॅनमन्", "Lanman"),
    ("vei", "en", "वैदिकनामानि", "Vedic Index"),
    ("pgn", "en", "गुप्तलेखनामानि", "Names in the Gupta inscriptions"),
    ("ieg", "en", "शिलालेखशब्दाः", "Indian epigraphical glossary"),
    ("snp", "en", "ओषधिनामानि", "Names of plants"),
    ("inm", "en", "महाभारतनामानि", "Names in the Mahabharata"),
    ("mci", "en", "महाभारतसंस्कृतिसूची", "Mahabharata cultural index"),
    ("pe", "en", "पुराणविश्वकोशः", "Puranic encyclopaedia"),
    ("pui", "en", "पुराणसूची", "Purana index"),
    ("acc", "en", "ग्रन्थसूची (ऑफ्रेख्ट्)", "Aufrecht, Catalogus Catalogorum"),
    ("pd", "en", "पदकोशः", "pd"),
    ("ae", "ensa", "आप्टे (आङ्ग्लात् संस्कृतम्)", "Apte, English-Sanskrit"),
    ("bor", "ensa", "बोरूआ", "Borooah, English-Sanskrit"),
    ("mwe", "ensa", "मोनियर विलियम्स (आङ्ग्लात् संस्कृतम्)", "Monier-Williams, English-Sanskrit"),
    ("pw", "de", "बोह्ट्लिङ्क् (लघुः)", "Böhtlingk, shorter"),
    ("pwg", "de", "बोह्ट्लिङ्क्-रोठ्", "Böhtlingk and Roth"),
    ("sch", "de", "श्मिट्", "Schmidt, Nachträge"),
    ("gra", "de", "ग्रास्मान् (ऋग्वेदः)", "Grassmann, Rigveda"),
    ("ccs", "de", "कॅपेलर् (जर्मन्)", "Cappeller, German"),
    ("stc", "fr", "स्टुपक्", "Stchoupak"),
    ("bur", "fr", "बर्नुफ्", "Burnouf"),
    ("bop", "la", "बॉप्", "Bopp"),
)

# The dictionaries searched: the known ones, and a dictionary that comes to the website later, found by
# its files (kosha/name.json or kosha/name-0.json) with the name taken from the file (refresh()).
DICTIONARIES = list(KNOWN_DICTIONARIES)

# kosha files that are books read verse by verse, or that are not dictionaries to search
BOOKS = {"akhyata_chandrika", "upasargartha_chandrika"}

# The dictionaries written as verses (नामलिङ्गानुशासनम्): each verse lists its words with their gender,
# meaning and synonyms. A word is found in them with the verse it is in.
VERSE_KOSHAS = ("amara", "halayudha", "yaadavakosha")

# How the verse dictionaries write the gender of a word (P, PN, "M, N", पुंनपुंसक ...)
_LINGA_WORDS = (
    (("पुंस्त्रीनपुंसक",), ("पुं", "स्त्री", "नपुं")), (("पुंनपुंसक",), ("पुं", "नपुं")), (("पुंस्त्री",), ("पुं", "स्त्री")),
    (("स्त्रीनपुंसक",), ("स्त्री", "नपुं")), (("नपुंसक", "नपुं", "napumsaka", "nap"), ("नपुं",)),
    (("पुंल्लिङ्ग", "पुं", "pum"), ("पुं",)), (("स्त्री", "stri"), ("स्त्री",)),
    (("त्रिलिङ्ग", "त्रि", "tri"), ("त्रि",)), (("avyaya", "indec", "ind"), ("अव्य",)),
)
_LINGA_LETTERS = {"P": "पुं", "M": "पुं", "S": "स्त्री", "F": "स्त्री", "N": "नपुं", "A": "अव्य", "V": "त्रि", "T": "त्रि",
                  "D": "द्वि", "B": "बहु"}
_LINGA_NAMES = {"पुं": "पुंलिङ्गम्", "स्त्री": "स्त्रीलिङ्गम्", "नपुं": "नपुंसकलिङ्गम्", "अव्य": "अव्ययम्",
                "त्रि": "त्रिलिङ्गम्", "द्वि": "द्विवचनम्", "बहु": "बहुवचनम्"}


def lingaName(code):
    """The gender of a word in a verse dictionary in words: P is पुंलिङ्गम्, PN पुंलिङ्गम्, नपुंसकलिङ्गम्,
    PB पुंलिङ्गम्, बहुवचनम्. A code that is not understood is shown as it is."""
    code = str(code or "").strip()
    if not code or code == "?":
        return ""
    found = []
    for part in re.split(r"[\s,/]+", code):
        if not part:
            continue
        low = part.lower()
        named = next((names for words, names in _LINGA_WORDS if low in words or part in words), None)
        if named:
            found += named
        elif part.isascii() and part.isalpha() and all(c in _LINGA_LETTERS for c in part.upper()):
            found += [_LINGA_LETTERS[c] for c in part.upper()]
        else:
            return code
    names = []
    for short in found:
        if _LINGA_NAMES[short] not in names:
            names.append(_LINGA_NAMES[short])
    return ", ".join(names)


def _koshaNames():
    """The names of the kosha files on this computer: skd for kosha/skd-0.json and kosha/skd-1.json."""
    names = set()
    for path in _store().paths():
        if not path.startswith("kosha/") or not path.endswith(".json"):
            continue
        stem = path[len("kosha/"):-len(".json")]
        base, dash, number = stem.rpartition("-")
        names.add(base if dash and number.isdigit() else stem)
    return names


def _isVerseBook(value):
    return isinstance(value, dict) and isinstance(value.get("data"), list)


def refresh():
    """Add the dictionaries that came to the website after this version of the program (at start and
    after an update of the texts). They are searched like the others, after the known ones."""
    known = {name for name, *_rest in KNOWN_DICTIONARIES} | set(VERSE_KOSHAS) | BOOKS
    found = []
    if _store() is not None:
        for name in sorted(_koshaNames() - known):
            value = _store().tryLoad(f"kosha/{name}.json", None) or _store().tryLoad(f"kosha/{name}-0.json", None)
            if _isVerseBook(value):
                continue                    # a book of verses: shown in the Dictionaries folder (bookFiles)
            title = value.get("name") if isinstance(value, dict) and isinstance(value.get("name"), str) else ""
            found.append((name, "", title or name, title or name))
    DICTIONARIES[:] = list(KNOWN_DICTIONARIES) + found


def bookFiles():
    """[(name, path, title)] of the books of verses in kosha that this version of the program does not
    know by name (one the website adds later)."""
    known = {name for name, *_rest in KNOWN_DICTIONARIES} | set(VERSE_KOSHAS) | BOOKS
    result = []
    for path in _store().paths():
        if not path.startswith("kosha/") or not path.endswith(".json"):
            continue
        stem = path[len("kosha/"):-len(".json")]
        if stem in known or "-" in stem:
            continue
        value = _store().tryLoad(path, None)
        if _isVerseBook(value):
            result.append((stem, path, str(value.get("name", stem))))
    return result


def languageName(code):
    for key, sanskrit, english in LANGUAGES:
        if key == code:
            return L(sanskrit, english)
    return code


def ordered(dictionaries=None):
    """The dictionaries in the order their meanings are shown: by language, then as listed."""
    rank = {code: index for index, (code, *_names) in enumerate(LANGUAGES)}
    return sorted(DICTIONARIES if dictionaries is None else dictionaries, key=lambda d: rank.get(d[1], len(rank)))


def defaultOff():
    return [name for name, language, *_rest in DICTIONARIES if language in OFF_BY_DEFAULT]


def offNames():
    """The names of the dictionaries that are not used (View, Dictionaries to use)."""
    stored = appstate.settings.option("dictionariesOff") if appstate.settings is not None else None
    return set(defaultOff() if stored is None else stored)


def enabled():
    """The dictionaries used in a look-up, in the order of DICTIONARIES."""
    off = offNames()
    return [d for d in DICTIONARIES if d[0] not in off]


def setOff(names):
    appstate.settings.set("dictionariesOff", sorted(set(names)))


def _store():
    return appstate.store


def _data(path):
    value = _store().tryLoad(path, None)
    return value.get("data") if isinstance(value, dict) else None


def _chunks(name):
    """The text chunks of a dictionary (name-1.json, name-2.json ...), in order."""
    found = []
    for path in _store().paths():
        if path.startswith(f"kosha/{name}-") and path.endswith(".json") and not path.endswith("-0.json"):
            number = path[len(f"kosha/{name}-"):-5]
            if number.isdigit():
                found.append((int(number), path))
    return [path for _n, path in sorted(found)]


def _entryText(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    if isinstance(value, dict):
        return "\n".join(f"{k}: {plain(v)}" for k, v in value.items() if v)
    return plain(value)


def _words(name):
    """The word index of a dictionary: {word: "id,id"}, or None."""
    data = _data(f"kosha/{name}-0.json")
    if isinstance(data, dict):
        return data
    data = _data(f"kosha/{name}.json")
    if isinstance(data, dict) and isinstance(data.get("words"), dict):
        return data["words"]
    return None


def _texts(name, ids):
    """The entries with these ids, from the chunks or the single file."""
    wanted = [i.strip() for i in ids.split(",") if i.strip()]
    found = {}
    single = _data(f"kosha/{name}.json")
    if isinstance(single, dict) and isinstance(single.get("text"), dict):
        found = {i: single["text"][i] for i in wanted if i in single["text"]}
    else:
        for path in _chunks(name):
            data = _data(path)
            if isinstance(data, dict):
                for i in wanted:
                    if i in data and i not in found:
                        found[i] = data[i]
            if len(found) == len(wanted):
                break
    entries = [_entryText(found[i]) for i in wanted if i in found]
    missing = len(wanted) - len(found)
    if missing:
        entries.append(_("({n} more entries are not on this computer. Use File, Check for data updates.)")
                       .format(n=missing))
    return entries, len(wanted)


def _verseEntryText(word, verse):
    """A word of a verse dictionary: the word with its gender and meaning, its synonyms, then the verse."""
    linga = lingaName(word.get("linga"))
    meaning = str(word.get("artha") or "").replace("_", " ").strip()
    head = str(word.get("word") or "").strip()
    if linga:
        head += f" ({linga})"
    if meaning:
        head += f": {meaning}"
    lines = [head]
    synonyms = [s for s in word.get("synonyms") or [] if isinstance(s, str) and s]
    if synonyms:
        lines.append(f"{L('पर्यायाः', 'Synonyms')}: {', '.join(synonyms)}")
    number = str(verse.get("num") or "").strip()
    text = plain(verse.get("text") or "").strip()
    if text:
        lines.append(f"{number}: {text}" if number else text)
    return "\n".join(lines)


def verseEntries(name):
    """(word, [entry text, ...]) of a verse dictionary. A synonym that is not a word of its own in the
    dictionary is found too, with the words it is listed with."""
    value = _store().tryLoad(f"kosha/{name}.json", None)
    verses = value.get("data") if isinstance(value, dict) else None
    if not isinstance(verses, list):
        return {}
    found = {}
    synonyms = {}
    for verse in verses:
        if not isinstance(verse, dict):
            continue
        for word in verse.get("words") or []:
            if not isinstance(word, dict) or not isinstance(word.get("word"), str):
                continue
            text = _verseEntryText(word, verse)
            key = word["word"].strip()
            if key and text not in found.setdefault(key, []):
                found[key].append(text)
            for other in word.get("synonyms") or []:
                if isinstance(other, str) and other.strip():
                    synonyms.setdefault(other.strip(), []).append(text)
    for word, texts in synonyms.items():
        if word not in found:
            found[word] = list(dict.fromkeys(texts))[:3]
    return found


_verseCache = {}


def _verseIndex(name):
    if name not in _verseCache:
        _verseCache[name] = verseEntries(name)
    return _verseCache[name]


def forget():
    """After a data update: the verse dictionaries are read again."""
    _verseCache.clear()


def variants(word):
    """The word as typed, and without a final visarga, anusvara or m, as the dictionaries list stems.
    A word in Roman letters (for the English to Sanskrit dictionaries) is also tried in small letters."""
    word = toDevanagari(word or "").strip()
    result = [word]
    for ending in ("ः", "ं", "म्"):
        if word.endswith(ending) and len(word) > len(ending):
            result.append(word[:-len(ending)])
    if word.lower() != word:
        result.append(word.lower())
    return [w for i, w in enumerate(result) if w and w not in result[:i]]


def _slowFind(name, form):
    """The entries of one dictionary for one word, read from its files (when the index is not ready)."""
    if name in VERSE_KOSHAS:
        return list(_verseIndex(name).get(form, []))
    index = _words(name)
    if index is not None:
        if form in index:
            return _texts(name, str(index[form]))[0]
        return []
    data = _data(f"kosha/{name}.json")
    if isinstance(data, dict) and form in data:
        value = data[form]
        return [_entryText(v) for v in (value if isinstance(value, list) else [value])]
    return []


def lookup(word, dictionaries=None):
    """[(dictionary name, language name, [entry, ...], number of entries)] for the dictionaries that have the word,
    in the order of ordered(): Sanskrit, Hindi, English, Kannada. dictionaries: which ones (the chosen ones)."""
    results = []
    fast = koshaindex.ready()
    for name, language, sanskrit, english in ordered(enabled() if dictionaries is None else dictionaries):
        entries = []
        for form in variants(word):
            found = koshaindex.find(name, form) if fast else None
            if found is None:
                found = _slowFind(name, form)
            entries = [e for e in found if e]
            if entries:
                break
        if entries:
            results.append((L(sanskrit, english), languageName(language), entries, len(entries)))
    return results


def heading(number, name, language, count):
    """The line that starts one dictionary in the results: what Alt+Down and Alt+Up stop at."""
    entries = _("1 entry") if count == 1 else _("{n} entries").format(n=count)
    return f"{number}. {name}, {language}, {entries}"


def asText(word, results):
    """The look-up results as one text for the reading window, and where each dictionary starts.

    The text begins with a summary (how many dictionaries, by language), then each dictionary under
    its heading line. Returns (text, [position of each heading line])."""
    counts = []
    for _name, language, _entries, _count in results:
        if counts and counts[-1][0] == language:
            counts[-1][1] += 1
        else:
            counts.append([language, 1])
    summary = _("{word}: in {n} dictionaries ({languages}). Alt+Down goes to the next dictionary.").format(
        word=appstate.show(word), n=len(results), languages=", ".join(f"{lang} {n}" for lang, n in counts))
    text, starts = summary, []
    for number, (name, language, entries, count) in enumerate(results, start=1):
        text += "\n\n\n"
        starts.append(len(text))
        body = "\n\n".join(appstate.show(e) for e in entries if e)
        text += appstate.show(heading(number, name, language, count)) + "\n" + body
    return text, starts


def _startingWith(prefix, limit):
    fast = koshaindex.startingWith(prefix, limit)
    if fast is not None:
        return fast
    found = set()
    for name, *_names in ordered(enabled()):
        if name in VERSE_KOSHAS:
            index = _verseIndex(name)
        else:
            index = _words(name)
        if index is None:
            data = _data(f"kosha/{name}.json")
            index = data if isinstance(data, dict) else {}
        found.update(w for w in index if isinstance(w, str) and w.startswith(prefix))
        if len(found) > limit * 5:
            break
    return sorted(found)[:limit]


def suggestions(prefix, limit=100):
    """Head words that start like the word, for when it is not found. A declined or conjugated form
    (धर्मस्य) is not a head word, so when nothing starts with the whole word, the end is taken off a
    letter at a time (धर्मस्, धर्मस, धर्म) until some head words start with what is left."""
    prefix = toDevanagari(prefix or "").strip()
    while len(prefix) >= 2:
        found = _startingWith(prefix, limit)
        if found:
            return found
        prefix = prefix[:-1]
    return []
