# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Looking up a word in all the dictionaries (Find, Look up in the dictionaries, Ctrl+K).

The dictionaries of ashtadhyayi.com come in three shapes:
- a word index and the text in chunks: name-0.json is {word: "1,2,3"}, name-1.json and on are {id: text};
- one file with both: {"data": {"words": {word: "1,2"}, "text": {id: text}}};
- one file of entries by word: {"data": {word: [entry, ...]}} (Abhyankar, the Kannada dictionary).
"""

from . import appstate
from .i18n import L
from .markup import plain
from .translit import toDevanagari

# (name of the files, Sanskrit name, English name)
DICTIONARIES = (
    ("abhyankar", "व्याकरणकोशः (अभ्यङ्करः)", "Abhyankar, grammar terms, English"),
    ("mw", "मोनियर विलियम्स", "Monier-Williams, English"),
    ("aptehindi", "आप्टे", "Apte, Hindi"),
    ("skd", "शब्दकल्पद्रुमः", "Shabdakalpadruma"),
    ("bharati", "भारतीकोशः", "Bharati kosha"),
    ("skk", "शब्दार्थकौस्तुभः", "Shabdartha Kaustubha, Kannada"),
    ("lan", "लॅनमन्", "Lanman, English"),
    ("vei", "वैदिकनामानि", "Vedic Index, English"),
    ("pgn", "गुप्तलेखनामानि", "Names in the Gupta inscriptions"),
    ("snp", "ओषधिनामानि", "Names of plants"),
    ("pd", "पदकोशः", "pd"),
)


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
    return entries


def variants(word):
    """The word as typed, and without a final visarga, anusvara or m, as the dictionaries list stems."""
    word = toDevanagari(word or "").strip()
    result = [word]
    for ending in ("ः", "ं", "म्"):
        if word.endswith(ending) and len(word) > len(ending):
            result.append(word[:-len(ending)])
    return [w for i, w in enumerate(result) if w and w not in result[:i]]


def lookup(word):
    """[(dictionary name, [entry, ...])] for the dictionaries that have the word."""
    results = []
    for name, sanskrit, english in DICTIONARIES:
        entries = []
        index = _words(name)
        for form in variants(word):
            if index is not None:
                if form in index:
                    entries += _texts(name, str(index[form]))
            else:
                data = _data(f"kosha/{name}.json")
                if isinstance(data, dict) and form in data:
                    value = data[form]
                    entries += [_entryText(v) for v in (value if isinstance(value, list) else [value])]
            if entries:
                break
        if entries:
            results.append((L(sanskrit, english), entries))
    return results


def asText(word, results):
    """The look-up results as one text for the reading window."""
    parts = [word]
    for name, entries in results:
        parts.append(f"{name}\n" + "\n\n".join(e for e in entries if e))
    return appstate.show("\n\n\n".join(parts))


def suggestions(prefix, limit=100):
    """Head words that start with prefix, for when a word is not found."""
    prefix = toDevanagari(prefix or "").strip()
    if not prefix:
        return []
    found = set()
    for name, _sanskrit, _english in DICTIONARIES:
        index = _words(name)
        if index is None:
            data = _data(f"kosha/{name}.json")
            index = data if isinstance(data, dict) else {}
        found.update(w for w in index if isinstance(w, str) and w.startswith(prefix))
        if len(found) > limit * 5:
            break
    return sorted(found)[:limit]
