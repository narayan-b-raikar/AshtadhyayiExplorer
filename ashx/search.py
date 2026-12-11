# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Searching the texts (Find menu) and finding the sutras a text refers to (Go, References).

A search gives a list of (title, path); the Explorer shows it as the Search results folder, and opening
a result goes to its place. Text typed in another Indian script (Kannada and so on) is searched as
Devanagari.
"""

import re

from . import sections
from .markup import dottedToSid, oneLine, plain
from .translit import toDevanagari

LIMIT = 1000
_DIGITS = {code: str(i) for start in (0x0966, 0x09E6, 0x0A66, 0x0AE6, 0x0B66, 0x0BE6, 0x0C66, 0x0CE6, 0x0D66)
           for i, code in enumerate(range(start, start + 10))}


def needleOf(text):
    """The text to look for: in Devanagari, in lower case, with single spaces."""
    return " ".join(toDevanagari(text or "").lower().split())


def _found(needle, *values):
    for value in values:
        if value and needle in str(value).lower():
            return True
    return False


def _compact(text):
    return re.sub(r"[\s\-]", "", (text or "").lower())


def everywhere(text, cancelled=None):
    """The sutras, dhatus, words and other entries whose name or meaning has the text."""
    needle = needleOf(text)
    if not needle:
        return []
    results = []
    roman = _compact(text)

    def add(title, path):
        if len(results) < LIMIT:
            results.append((title, path))

    from . import verbforms         # here, not at the top: verbforms reads this module
    for analysis in verbforms.analyse(text):
        add(f"{_('Verb form')} {verbforms.label(analysis)}", verbforms.path(analysis))
    sid = dottedToSid(text)
    if sid and sid in sections.sutraIndex():
        add(f"{_('Sutra')} {sections.sutraLabel(sid)}", sections.sutraPath(sid))
    for sid, item in sections.sutraIndex().items():
        if _found(needle, item.get("s")) or (roman.isascii() and len(roman) > 2 and roman in _compact(item.get("e"))):
            add(f"{_('Sutra')} {sections.sutraLabel(sid)}", sections.sutraPath(sid))
    if cancelled and cancelled():
        return results
    for base, item in sections.dhatuIndex().items():
        if _found(needle, item.get("dhatu"), item.get("aupadeshik"), item.get("artha"), item.get("artha_english"),
                  item.get("artha_hindi")):
            add(f"{_('Dhatu')} {sections.dhatuLabel(item)} ({base})", sections.dhatuPath(base))
    if cancelled and cancelled():
        return results
    for urlid, item in sections.shabdaIndex().items():
        if _found(needle, item.get("word"), item.get("artha"), item.get("artha_eng"), item.get("artha_hin")):
            add(f"{_('Word')} {sections.shabdaLabel(item)}", sections.shabdaPath(urlid))
    simple = (("pratyahara/data.txt", "pratyahara", ("name", "list"), None),
              ("ganapath/data.txt", "ganapath", ("name", "words"), None),
              ("paribhashendushekhar/data.txt", "paribhashendushekhar", ("paribhasha",), None),
              ("linganushasanam/data.txt", "linganushasanam", ("sutra",), None),
              ("unaadi/data.txt", "unaadi", ("sutra", "pratyay"), lambda i: str(i.get("i", ""))[:-3] or "0"),
              ("fit/data.txt", "fit", ("s",), lambda i: i.get("p", "")))
    for path, key, fields, group in simple:
        for index, item in enumerate(sections.records(path), start=1):
            if _found(needle, *(item.get(f) for f in fields)):
                where = f"{key}/{group(item)}/{index}" if group else f"{key}/{index}"
                label = sections.show(oneLine(item.get(fields[0], ""), 100))
                add(f"{sections.section(*_SECTION_NAMES[key])}: {label}", where)
    return results


_SECTION_NAMES = {"pratyahara": ("प्रत्याहारः", "Pratyahara"), "ganapath": ("गणः", "Gana"),
                  "paribhashendushekhar": ("परिभाषा", "Paribhasha"), "linganushasanam": ("लिङ्गानुशासनम्", "Gender rule"),
                  "unaadi": ("उणादिसूत्रम्", "Unadi sutra"), "fit": ("फिट्सूत्रम्", "Phit sutra")}


def commentaries(text, keys=None, cancelled=None):
    """The commentaries on the sutras that have the text, with a few words around it."""
    needle = needleOf(text)
    if not needle:
        return []
    results = []
    for key, path, sanskrit, english in sections.COMMENTARIES:
        if keys and key not in keys:
            continue
        if cancelled and cancelled():
            break
        name = sections.section(sanskrit, english)
        for sid, value in sections.mapping(path).items():
            value = sections._textOf(value)
            if needle not in value.lower():
                continue
            if sid not in sections.sutraIndex():
                continue
            title = f"{sections.sutraLabel(sid)} — {name}: {snippet(plain(value), needle)}"
            results.append((title, f"{sections.sutraPath(sid)}/{key}"))
            if len(results) >= LIMIT:
                return results
    return results


def snippet(text, needle, around=60):
    """A few words before and after the first place of needle in text, on one line."""
    flat = " ".join(text.split())
    index = flat.lower().find(needle)
    if index < 0:
        return sections.show(flat[:around * 2])
    start = max(0, index - around)
    end = min(len(flat), index + len(needle) + around)
    return sections.show(("…" if start else "") + flat[start:end] + ("…" if end < len(flat) else ""))


_REF = re.compile(r"(?<![\d.])([1-8])\.([1-4])\.(\d{1,3})(?![\d.])")


def references(text):
    """The sutras named in a text by number (1.2.3), in order, each once: [(label, path)]."""
    text = (text or "").translate(_DIGITS)
    seen, result = set(), []
    for match in _REF.finditer(text):
        sid = dottedToSid(".".join(match.groups()))
        if sid and sid not in seen and sid in sections.sutraIndex():
            seen.add(sid)
            result.append((sections.sutraLabel(sid), sections.sutraPath(sid)))
    return result


def findSutras(text):
    """Sutras for Go to sutra: by number (1.1.1, 11001) or by the start of the sutra text."""
    text = (text or "").strip()
    western = text.translate(_DIGITS)
    sid = dottedToSid(western) or (western if western in sections.sutraIndex() else None)
    if sid and sid in sections.sutraIndex():
        return [sid]
    needle = _compact(needleOf(text))
    if not needle:
        return []
    starts, contains = [], []
    for sid, item in sections.sutraIndex().items():
        words = _compact(item.get("s", ""))
        if words.startswith(needle) or (needle.isascii() and _compact(item.get("e")).startswith(needle)):
            starts.append(sid)
        elif needle in words:
            contains.append(sid)
    return (starts + contains)[:LIMIT]


def findDhatus(text):
    """Dhatus for Go to dhatu: by number (01.0001), by the root, or by its meaning."""
    text = (text or "").strip()
    index = sections.dhatuIndex()
    if text in index:
        return [text]
    needle = needleOf(text)
    if not needle:
        return []
    exact, starts, meaning = [], [], []
    for base, item in index.items():
        names = (item.get("dhatu", ""), item.get("aupadeshik", ""))
        if needle in names:
            exact.append(base)
        elif any(n.startswith(needle) for n in names):
            starts.append(base)
        elif _found(needle, item.get("artha"), item.get("artha_english"), item.get("artha_hindi")):
            meaning.append(base)
    return (exact + starts + meaning)[:LIMIT]


def sidOf(path):
    """The sutra number of a path under sutraani (sutraani/1/1/1/kashika -> 11001), or None."""
    parts = (path or "").split("/")
    if len(parts) >= 4 and parts[0] == "sutraani":
        return dottedToSid(".".join(parts[1:4]))
    return None

