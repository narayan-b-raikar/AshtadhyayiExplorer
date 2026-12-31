# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""What File, Export to Word or PDF writes: the chosen texts with the chosen commentaries, as blocks for export.py.

A text is a folder of the Explorer (sutraani, shiksha/paniniya, kosha/amara); its parts are the sutra and its commentaries,
or the fields of its items. The Siddhanta Kaumudi and the Laghu Siddhanta Kaumudi are texts of their own too, in their own
order, with the commentaries on them.
"""

import re

from . import appstate, sections, sutrabooks
from .export import shortTitle
from .i18n import L
from .markup import fieldText, plain, sidToDotted
from .nodes import folder, resolve
from .sections import SITE, mapping, num, section, store, sutraIndex, sutraLabel

hasNotes = False            # nothing like footnotes, which could be left out
SUTRAS = "sutraani"
BOOKS = {"vyakhyana/kaumudi": ("kaumudi", "सिद्धान्तकौमुदी, स्वक्रमेण सव्याख्या", "Siddhanta Kaumudi in its own order, with its commentaries"),
         "vyakhyana/laghukaumudi": ("laghukaumudi", "लघुसिद्धान्तकौमुदी, स्वक्रमेण सव्याख्या",
                                    "Laghu Siddhanta Kaumudi in its own order, with its commentaries")}
NOT_TEXTS = {"vyakhyana", "sutratype", "wordindex", "sutrakrama"}      # the same sutras in other ways
GROUPS = {"shiksha", "kosha", "krut", "newdata"}                       # folders whose folders are texts of their own


def show(text):
    return appstate.show(text)


def _tree():
    """The folders of the texts (a new tree, so that what an export reads is not kept)."""
    made = {}
    for path, make in sections.SECTIONS:
        if store().has(path):
            node = make()
            if node.key in NOT_TEXTS:
                continue
            made[node.key] = node
            if node.key == SUTRAS:
                for textId, (key, sanskrit, english) in BOOKS.items():
                    if store().has(f"sutraani/{key}.txt"):
                        made[textId] = folder(textId, section(sanskrit, english), [])
    from . import newdata
    more = newdata.section_()
    if more is not None:
        made[more.key] = more
    result = {}
    for key, node in made.items():
        if key in GROUPS:
            result.update((f"{key}/{child.key}", child) for child in node.children() if child.isFolder)
        else:
            result[key] = node
    return result


def choices():
    """[(id, name)] of the texts that can be exported, in the order of Home."""
    return [(key, node.title) for key, node in _tree().items()]


def here(frame):
    """(id of the text the person is in or None, [(name, chapter)] of what of it can be exported)."""
    node = frame.readerNode if frame.reader is not None and frame.focusedPane() is frame.reader else frame.selected()
    node = node or frame.current
    if node.target:
        node = resolve(frame.root, node.target)[0]
    if node.key in sections.PLACES and node.parent is not None and not node.isFolder:
        node = node.parent                                  # a commentary: its sutra
    line = [n for n in node.ancestors()[1:] + [node] if n.parent is not None]
    keys = [n.key for n in line]
    known = _tree()
    if not keys:
        return None, []
    if keys[0] == "vyakhyana" and len(keys) > 1:
        order = sutrabooks.BOOK_ORDER.get(keys[1])
        if order is None:                                   # Kashika and the others: the sutras with that commentary
            if len(keys) > 2 and re.fullmatch(r"\d\.\d", keys[2]):
                line = [frame.root.child(SUTRAS)] + _sutraLine(frame, keys[2].split("."))
                keys = [n.key for n in line]
            else:
                return SUTRAS, []
        else:
            textId = "vyakhyana/kaumudi" if order is sutrabooks.KAUMUDI_ORDER else "vyakhyana/laghukaumudi"
            return (textId if textId in known else None,
                    [(n.title, tuple(keys[2:end])) for end, n in enumerate(line[2:], start=3)])
    depth = 2 if keys[0] in GROUPS else 1
    textId = "/".join(keys[:depth])
    if textId not in known:
        return None, []
    line, keys = line[depth:], keys[depth:]
    if textId == SUTRAS:
        line, keys = line[:3], keys[:3]
    elif textId == "dhatu":
        line, keys = line[:2], keys[:2]
    return textId, [(n.title, tuple(keys[:end])) for end, n in enumerate(line, start=1)]


def _sutraLine(frame, keys):
    node, line = frame.root.child(SUTRAS), []
    for key in keys:
        node = node.child(key)
        if node is None:
            break
        line.append(node)
    return line


# ----- the items of a text: (keys, titles of the chapters, title, label, read) -----
# label: what stands above the text, or None: made from the title. read(names) gives [(key, name, text, main)], the
# parts of the item that have a text.

def _items(textId, node):
    if textId == SUTRAS:
        return _sutras()
    if textId in BOOKS:
        return _book(BOOKS[textId][0])
    return _walk(node, (), ())


def _sutraFields():
    """The names of the parts that sections.sutraFields gives, the sutra itself first."""
    return [name for name, _value in sections.sutraFields(next(iter(sutraIndex()), ""))]


def _commentaries(book=None):
    """[(key, path, name)]: the commentaries on the sutras, or those that follow the order of a Kaumudi."""
    order = sutrabooks.BOOK_ORDER.get(book)
    return [(key, path, section("सूत्रार्थः सविवरणः", "Meaning in Sanskrit with its explanation") if key == "sutrartha"
             else section(sanskrit, english))
            for key, path, sanskrit, english in sections.COMMENTARIES
            if store().has(path) and (book is None or sutrabooks.BOOK_ORDER.get(key) is order)]


def _commentary(data, sid):
    value = data.get(sid)
    if isinstance(value, dict):                 # sutrartha: the short meaning, then the explanation
        value = "\n\n".join(str(v) for v in (value.get("sa"), value.get("sd")) if v)
    return plain(value or "")


def _reader(sid, data, vartikas=None, prayogas=None):
    dotted = sidToDotted(sid)

    def read(names):
        found = []
        if sid in sutraIndex() and any(name.startswith("field") for name in names):
            for index, (label, value) in enumerate(sections.sutraFields(sid)):
                if f"field{index}" in names:
                    found.append((f"field{index}", label, fieldText(value), index == 0))
        for key, (label, texts) in data.items():
            if key in names:
                found.append((key, label, _commentary(texts, sid), False))
        if vartikas and "vartika" in names:
            found.append(("vartika", section("वार्तिकानि", "Vartikas"),
                          "\n\n".join(plain(v) for v in vartikas.get(dotted) or []), False))
        if prayogas and "prayoga" in names:
            found.append(("prayoga", section("काव्यप्रयोगाः", "Uses in literature"),
                          sections._formatPrayogas(prayogas.get(dotted)), False))
        return [f for f in found if f[2].strip()]
    return read


def _sutras():
    data = {key: (name, mapping(path)) for key, path, name in _commentaries()}
    vartikas, prayogas = sections._vartikas(), sections._prayogas()
    adhyaya, pada = show("अध्यायः"), show("पादः")
    for sid, item in sutraIndex().items():
        a, p = str(item.get("a")), str(item.get("p"))
        dotted = sidToDotted(sid)
        yield ((a, p, str(item.get("n") or dotted.rsplit(".", 1)[-1])),
               (f"{adhyaya} {num(a)}", f"{pada} {num(f'{a}.{p}')}"), sutraLabel(sid), num(dotted),
               _reader(sid, data, vartikas, prayogas))


def _book(book):
    """The sutras in the order of a Kaumudi, by its chapters, each with its commentaries."""
    field, chapterField, chapters = sutrabooks.BOOK_ORDER[book]
    data = {key: (name, mapping(path)) for key, path, name in _commentaries(book)}
    index = sutraIndex()
    groups = {}
    for sid, item in index.items():
        number = sutrabooks._number(item, field)
        if number is not None:
            groups.setdefault(str(item.get(chapterField) or "0"), []).append((number, sid))
    intros, others = {}, []
    for _name, texts in data.values():
        for key in texts:
            if key.startswith("p") and key[1:].isdigit():       # the opening words of a chapter
                intros[key[1:]] = key
                groups.setdefault(key[1:], [])
            elif key not in index and key not in others:        # an introduction, or a sutra that the Sutra text lacks
                others.append(key)
    for key in others:
        name = num(sidToDotted(key)) if len(key) == 5 and key.isdigit() else f"{_('Introduction')} {num(key)}"
        yield (key,), (), name, name, _reader(key, data)
    for chapter in sorted(groups, key=lambda c: int(c) if c.isdigit() else 0):
        place = int(chapter) - 1 if chapter.isdigit() else -1
        title = f"{num(chapter)} {show(chapters[place])}" if 0 <= place < len(chapters) else f"{_('Chapter')} {num(chapter)}"
        if chapter in intros:
            yield (f"c{chapter}", intros[chapter]), (title,), _("Introduction"), _("Introduction"), _reader(intros[chapter], data)
        for number, sid in sorted(groups[chapter]):
            yield (f"c{chapter}", sid), (title,), f"{num(number)}. {sutraLabel(sid)}", num(number), _reader(sid, data)


def _walk(node, keys, titles):
    """The items below a folder of the Explorer. An item with fields is one text (a dhatu too: its forms are not taken)."""
    for child in node.children():
        if child.fields is None and child.isFolder:
            yield from _walk(child, keys + (child.key,), titles + (re.sub(r" \(\d+\)$", "", child.title),))
            continue
        fields = child.fields if child.fields is not None else lambda n=child: [("", n.detail())]
        yield keys + (child.key,), titles, child.title, None, lambda names, f=fields: _fieldsOf(f(), names)


def _fieldsOf(fields, names):
    main = _mainNames()
    found = [(label, label, fieldText(value), label in main) for label, value in fields if names is None or label in names]
    found = [f for f in found if f[2].strip()]
    if sum(1 for f in found if f[3]) > 1:                       # a name and the text: the name is the heading already
        name = next(f for f in found if f[3])
        found = [f for f in found if f is not name]
    return found


def _mainNames():
    return {"", section("कारिका", "Karika"), section("भाष्यम्", "Bhashya")}


def _label(title, found):
    """The heading of an item whose text is written under it: its number, when its line is the number and the text."""
    number, _space, rest = title.partition(" ")
    main = next((show(text) for _key, _name, text, main in found if main), "")
    if re.fullmatch(r"[\d.]+", number) and rest and " ".join(main.split()).startswith(" ".join(rest.split()).rstrip("…")[:60]):
        return number
    return title


def _shortNames(labels):
    """{label: name in the document}: काशिका instead of काशिका (Kashika), which a voice would read at every sutra. Two parts
    with the same Sanskrit name (अर्थः in English and Hindi) keep the whole."""
    short = {label: re.sub(r" \([^()]*\)$", "", label) for label in labels}
    said = list(short.values())
    return {label: name if said.count(name) == 1 and name != show("अर्थः") else label for label, name in short.items()}


# ----- what the dialogs and the file need -----

def parts(ids):
    """[(key, label, usual)] of the parts of these texts: the text itself and each commentary. usual: ticked at first."""
    tree, made = _tree(), []
    for textId in ids:
        if textId not in tree:
            continue
        names = []                                              # (name of the part, label, usual)
        if textId == SUTRAS or textId in BOOKS:
            book = BOOKS[textId][0] if textId in BOOKS else None
            names = [(f"field{i}", name or section("सूत्रम्", "Sutra"), i == 0) for i, name in enumerate(_sutraFields())]
            names += [(key, name, key == book) for key, _path, name in _commentaries(book)]
            if not book:
                names += [("vartika", section("वार्तिकानि", "Vartikas"), False),
                          ("prayoga", section("काव्यप्रयोगाः", "Uses in literature"), False)]
        else:
            order = {}
            for item in _walk(tree[textId], (), ()):
                for key, _name, _text, _main in item[4](None):
                    order.setdefault(key)
            main = _mainNames()
            names = [(key, key or show(L("मूलम्", "Text")), key in main or not main & set(order)) for key in order]
            names.sort(key=lambda n: n[0] != "")
        for name, label, usual in names:
            made.append(((textId, name), f"{tree[textId].title}: {label}" if len(ids) > 1 else label, usual))
    return made


def count(ids, chapter=()):
    tree = _tree()
    return sum(1 for i in ids if i in tree for item in _items(i, tree[i]) if item[0][:len(chapter)] == tuple(chapter)) or 1


def blocks(ids, chosen, chapter=(), notes=True, progress=None):
    """The blocks of the texts. chosen: the keys of parts(); chapter: only what is under these keys;
    progress(number of items done)."""
    tree, done = _tree(), 0
    for textId in ids:
        names = {name for key, name in chosen if key == textId}
        if textId not in tree or not names:
            continue
        labels = [label for (key, name), label, _usual in parts([textId]) if name in names]
        short = _shortNames(labels)
        yield "text", shortTitle(tree[textId].title), _about(labels, chapter, tree[textId], textId)
        before = ()
        for keys, titles, title, label, read in _items(textId, tree[textId]):
            if keys[:len(chapter)] != tuple(chapter):
                continue
            done += 1
            if progress:
                progress(done)
            found = read(names)
            if not found:
                continue
            for depth, name in enumerate(titles):               # the chapters that begin here
                if before[:depth + 1] != titles[:depth + 1]:
                    yield "chapter", depth + 1, name
            before = titles
            yield ("item", len(titles) + 1, title, label or _label(title, found),
                   [(short.get(name, name), show(text), main) for _key, name, text, main in found])


def _about(labels, chapter, node, textId):
    lines = []
    if chapter:
        lines.append(" / ".join(str(k) for k in _chapterNames(chapter, node, textId)))
    if labels:
        lines.append(f"{section('भागाः', 'Parts')}: {', '.join(labels)}")
    lines.append(SITE)
    return lines


def _chapterNames(chapter, node, textId):
    for keys, titles, title, _label, _read in _items(textId, node):
        if keys[:len(chapter)] == tuple(chapter):
            return (titles + (title,))[:len(chapter)]
    return chapter
