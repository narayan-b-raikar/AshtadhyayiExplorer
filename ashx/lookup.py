# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Looking up a word in all the dictionaries (Find, Look up in the dictionaries, Ctrl+K).

The dictionaries of ashtadhyayi.com come in three shapes:
- a word index and the text in chunks: name-0.json is {word: "1,2,3"}, name-1.json and on are {id: text};
- one file with both: {"data": {"words": {word: "1,2"}, "text": {id: text}}};
- one file of entries by word: {"data": {word: [entry, ...]}} (Abhyankar, the Kannada dictionary).

The meanings are shown by language: the Sanskrit dictionaries first, then Kannada, Hindi and English.
"""

from . import appstate, koshaindex
from .i18n import L
from .markup import plain
from .translit import toDevanagari

# The languages the meanings are written in, in the order they are shown: Sanskrit first, then
# Kannada, Hindi and English.
LANGUAGES = (
    ("sa", "संस्कृतम्", "Sanskrit"),
    ("kn", "कन्नडम्", "Kannada"),
    ("hi", "हिन्दी", "Hindi"),
    ("en", "आङ्ग्लम्", "English"),
    ("de", "जर्मन्", "German"),
    ("fr", "फ्रेञ्च्", "French"),
    ("la", "लॅटिन्", "Latin"),
    ("", "अन्याः", "Other"),
)

# The dictionaries ashtadhyayi.com is known to have: name of the files -> (language of the meanings,
# Sanskrit name, English name, searched unless turned off in Settings). A dictionary that comes to the
# website later is found by its files (kosha/name.json or kosha/name-0.json) and searched too; its name
# is taken from the file.
KNOWN = {
    "skd": ("sa", "शब्दकल्पद्रुमः", "Shabdakalpadruma", True),
    "vcp": ("sa", "वाचस्पत्यम्", "Vachaspatyam", True),
    "bharati": ("sa", "भारतीकोशः", "Bharati kosha", True),
    "krm": ("sa", "कृदन्तरूपमाला", "Krdantarupamala", True),
    "armh": ("sa", "अभिधानरत्नमाला", "Abhidhanaratnamala", True),
    "skk": ("kn", "शब्दार्थकौस्तुभः", "Shabdartha Kaustubha", True),
    "aptehindi": ("hi", "आप्टे", "Apte, Hindi", True),
    "abhyankar": ("en", "व्याकरणकोशः (अभ्यङ्करः)", "Abhyankar, grammar terms", True),
    "ap90": ("en", "आप्टे", "Apte, Sanskrit-English", True),
    "mw": ("en", "मोनियर विलियम्स", "Monier-Williams", True),
    "shs": ("en", "शब्दसागरः", "Shabda Sagara", True),
    "wil": ("en", "विल्सन्", "Wilson", True),
    "md": ("en", "मॅक्डोनेल्", "Macdonell", True),
    "cae": ("en", "कॅपेलर्", "Cappeller", True),
    "ben": ("en", "बेन्फे", "Benfey", True),
    "yat": ("en", "येट्स्", "Yates", True),
    "gst": ("en", "गोल्ड्स्टुकर्", "Goldstücker", True),
    "lan": ("en", "लॅनमन्", "Lanman", True),
    "ae": ("en", "आप्टे (आङ्ग्ल-संस्कृतम्)", "Apte, English-Sanskrit", True),
    "mwe": ("en", "मोनियर विलियम्स (आङ्ग्ल-संस्कृतम्)", "Monier-Williams, English-Sanskrit", True),
    "bor": ("en", "बोरूआ (आङ्ग्ल-संस्कृतम्)", "Borooah, English-Sanskrit", True),
    "vei": ("en", "वैदिकनामानि", "Vedic Index", True),
    "pe": ("en", "पुराणविश्वकोशः", "Puranic Encyclopedia", True),
    "pui": ("en", "पुराणसूची", "Purana Index", True),
    "inm": ("en", "महाभारतनामानि", "Names in the Mahabharata", True),
    "mci": ("en", "महाभारतसंस्कृतिसूची", "Mahabharata Cultural Index", True),
    "bhs": ("en", "बौद्धसंस्कृतम्", "Buddhist Hybrid Sanskrit", True),
    "ieg": ("en", "शिलालेखशब्दाः", "Indian Epigraphical Glossary", True),
    "pgn": ("en", "गुप्तलेखनामानि", "Names in the Gupta inscriptions", True),
    "snp": ("en", "ओषधिनामानि", "Names of plants", True),
    "acc": ("en", "ग्रन्थसूची", "Catalogus Catalogorum", False),
    "mw72": ("en", "मोनियर विलियम्स (१८७२)", "Monier-Williams 1872", False),
    "pw": ("de", "बोट्लिङ्क्", "Böhtlingk", False),
    "pwg": ("de", "पीटर्स्बर्ग्-कोशः", "Petersburg dictionary", False),
    "ccs": ("de", "कॅपेलर्", "Cappeller, German", False),
    "sch": ("de", "श्मिट्", "Schmidt", False),
    "gra": ("de", "ग्रास्मन् (ऋग्वेदः)", "Grassmann, Rigveda", False),
    "bur": ("fr", "बुर्नूफ़्", "Burnouf", False),
    "stc": ("fr", "श्चूपाक्", "Stchoupak", False),
    "bop": ("la", "बॉप्", "Bopp", False),
    "pd": ("en", "पदकोशः", "pd", True),
}

# kosha files that are books read verse by verse (Amarakosha and others), not dictionaries
BOOKS = {"amara", "halayudha", "yaadavakosha", "akhyata_chandrika", "upasargartha_chandrika"}

# (name of the files, language of the meanings, Sanskrit name, English name) of the dictionaries that are
# searched; filled by refresh() from the files on this computer and the Settings
DICTIONARIES = []


def available():
    """[(name, language, Sanskrit name, English name, on)] of every dictionary on this computer."""
    names = set()
    for path in _store().paths():
        if not path.startswith("kosha/") or not path.endswith(".json"):
            continue
        stem = path[len("kosha/"):-len(".json")]
        base, _dash, number = stem.rpartition("-")
        name = base if _dash and number.isdigit() else stem
        if name not in BOOKS:
            names.add(name)
    chosen = (appstate.settings.option("dictionaries") if appstate.settings else None) or {}
    result = []
    for name in names:
        if name in KNOWN:
            language, sanskrit, english, on = KNOWN[name]
        else:
            value = _store().tryLoad(f"kosha/{name}.json", None) or _store().tryLoad(f"kosha/{name}-0.json", None)
            if isinstance(value, dict) and isinstance(value.get("data"), list):
                continue                        # a book of verses, shown in the Dictionaries folder
            title = str(value.get("name", name)) if isinstance(value, dict) else name
            language, sanskrit, english, on = "", title, "", True
        result.append((name, language, sanskrit, english, bool(chosen.get(name, on))))
    order = list(KNOWN)
    return sorted(result, key=lambda d: (order.index(d[0]) if d[0] in order else len(order), d[0]))


def refresh():
    """Choose the dictionaries to search again (at start, after a data update, after Settings)."""
    DICTIONARIES[:] = [(name, language, sanskrit, english)
                       for name, language, sanskrit, english, on in available() if on]


def bookFiles():
    """kosha files that are verse books but not known by name (a new one on the website)."""
    known = {"amara", "halayudha", "yaadavakosha", "akhyata_chandrika", "upasargartha_chandrika"}
    result = []
    for path in _store().paths():
        if path.startswith("kosha/") and path.endswith(".json"):
            stem = path[len("kosha/"):-len(".json")]
            if stem in known or stem in KNOWN or "-" in stem:
                continue
            value = _store().tryLoad(path, None)
            if isinstance(value, dict) and isinstance(value.get("data"), list):
                result.append((stem, path, str(value.get("name", stem))))
    return result


def languageName(code):
    for key, sanskrit, english in LANGUAGES:
        if key == code:
            return L(sanskrit, english)
    return code


def ordered():
    """The dictionaries in the order their meanings are shown: by language, then as listed."""
    rank = {code: index for index, (code, *_names) in enumerate(LANGUAGES)}
    return sorted(DICTIONARIES, key=lambda d: rank.get(d[1], len(rank)))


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


def variants(word):
    """The word as typed, and without a final visarga, anusvara or m, as the dictionaries list stems."""
    word = toDevanagari(word or "").strip()
    result = [word]
    for ending in ("ः", "ं", "म्"):
        if word.endswith(ending) and len(word) > len(ending):
            result.append(word[:-len(ending)])
    return [w for i, w in enumerate(result) if w and w not in result[:i]]


def lookup(word):
    """[(dictionary name, language name, [entry, ...], number of entries)] for the dictionaries that have the word,
    Sanskrit dictionaries first, then Kannada, Hindi and English."""
    results = []
    fast = koshaindex.ready()
    for name, language, sanskrit, english in ordered():
        entries, count = [], 0
        index = None if fast else _words(name)
        for form in variants(word):
            if fast:
                entries = [e for e in (koshaindex.find(name, form) or []) if e]
                count = len(entries)
                if entries:
                    break
                continue
            if index is not None:
                if form in index:
                    entries, count = _texts(name, str(index[form]))
            else:
                data = _data(f"kosha/{name}.json")
                if isinstance(data, dict) and form in data:
                    value = data[form]
                    entries = [_entryText(v) for v in (value if isinstance(value, list) else [value])]
                    count = len(entries)
            if entries:
                break
        if entries:
            results.append((L(sanskrit, english), languageName(language), entries, count))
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
    for name, *_names in DICTIONARIES:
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
