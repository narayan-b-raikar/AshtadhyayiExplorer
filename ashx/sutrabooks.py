# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The parts of ashtadhyayi.com that show the sutras in other ways:

- व्याख्यानानि: each commentary read as a book, sutra after sutra, in its own order (the Siddhanta
  Kaumudi and its commentaries by prakarana, the Laghu Kaumudi by its chapters, the others by adhyaya
  and pada);
- सूत्रप्रभेदाः: the sutras by kind (samjna, paribhasha, atidesha, adhikara, vidhi);
- विशिष्टसूत्रक्रमाः: the sutras of the Kaumudis and other books in their order;
- अष्टाध्यायीशब्दानुक्रमः: every word of the sutras, with the sutras it is in;
- अकारादिक्रमः: all the sutras in alphabetical order.
"""

from . import sections
from .markup import plain, sidToDotted
from .nodes import Node, folder, leaf
from .sections import SITE, mapping, num, section, show, store, sutraIndex, sutraLabel, sutraPath

KAUMUDI_CHAPTERS = (
    "संज्ञाप्रकरणम्", "परिभाषाप्रकरणम्", "अच्सन्धिप्रकरणम्", "अच्सन्धौ प्रकृतिभावः", "हल्सन्धिप्रकरणम्",
    "विसर्गसन्धिप्रकरणम्", "स्वादिसन्धिप्रकरणम्", "अजन्तपुंलिङ्गप्रकरणम्", "अजन्तस्त्रीलिङ्गप्रकरणम्",
    "अजन्तनपुंसकलिङ्गप्रकरणम्", "हलन्तपुंलिङ्गप्रकरणम्", "हलन्तस्त्रीलिङ्गप्रकरणम्", "हलन्तनपुंसकलिङ्गप्रकरणम्",
    "अव्ययप्रकरणम्", "स्त्रीप्रत्ययप्रकरणम्", "कारकप्रकरणम्", "अव्ययीभावसमासप्रकरणम्", "तत्पुरुषसमासप्रकरणम्",
    "बहुव्रीहिसमासप्रकरणम्", "द्वन्द्वसमासप्रकरणम्", "एकशेषप्रकरणम्", "सर्वसमासशेषप्रकरणम्",
    "सर्वसमासान्तप्रकरणम्", "अलुक्समासप्रकरणम्", "समासाश्रयविधिप्रकरणम्", "तद्धिताधिकारप्रकरणम्",
    "तद्धितेषु चातुरर्थिकप्रकरणम्", "तद्धितेषु शैषिकप्रकरणम्", "तद्धितेषु प्राग्दीव्यतीयप्रकरणम्",
    "तद्धितेषु प्राग्वहतीयप्रकरणम्", "तद्धितेषु प्राग्घितीयप्रकरणम्", "तद्धितेषु छयद्विधिप्रकरणम्",
    "तद्धितेष्वार्हीयप्रकरणम्", "तद्धितेषु कालाधिकारप्रकरणम्", "तद्धितेषु ठञ्विधिप्रकरणम्", "तद्धितेषु भावकर्मार्थाः",
    "तद्धितेषु पाञ्चमिकप्रकरणम्", "तद्धितेषु मत्वर्थीयप्रकरणम्", "तद्धितेषु प्राग्दिशीयप्रकरणम्",
    "तद्धितेषु प्रागिवीयप्रकरणम्", "तद्धितेषु स्वार्थिकप्रकरणम्", "द्विरुक्तप्रकरणम्", "तिङन्ते भ्वादिप्रकरणम्",
    "तिङन्ते अदादिप्रकरणम्", "तिङन्ते जुहोत्यादिप्रकरणम्", "तिङन्ते दिवादिप्रकरणम्", "तिङन्ते स्वादिप्रकरणम्",
    "तिङन्ते तुदादिप्रकरणम्", "तिङन्ते रुधादिप्रकरणम्", "तिङन्ते तनादिप्रकरणम्", "तिङन्ते क्र्यादिप्रकरणम्",
    "तिङन्ते चुरादिप्रकरणम्", "तिङन्ते णिच्प्रकरणम्", "तिङन्ते सन्प्रकरणम्", "तिङन्ते यङ्प्रकरणम्",
    "तिङन्ते यङ्लुक्प्रकरणम्", "तिङन्ते नामधातुप्रकरणम्", "तिङन्ते कण्ड्वादिप्रकरणम्", "तिङन्ते प्रत्ययमालाप्रकरणम्",
    "तिङन्ते आत्मनेपदप्रकरणम्", "तिङन्ते परस्मैपदप्रकरणम्", "भावकर्मतिङ्प्रकरणम्", "कर्मकर्तृतिङ्प्रकरणम्",
    "लकारार्थप्रकरणम्", "कृदन्ते कृत्यप्रकरणम्", "पूर्वकृदन्तप्रकरणम्", "उणादयः", "उत्तरकृदन्तप्रकरणम्",
    "वैदिकीप्रक्रिया", "स्वरप्रक्रिया")

LAGHU_CHAPTERS = (
    "संज्ञाप्रकरणम्", "अच्सन्धिः", "हल्सन्धिः", "विसर्गसन्धिः", "अजन्तपुंलिङ्गाः", "अजन्तस्त्रीलिङ्गाः",
    "अजन्तनपुंसकलिङ्गाः", "हलन्तपुंलिङ्गाः", "हलन्तस्त्रीलिङ्गाः", "हलन्तनपुंसकलिङ्गाः", "अव्ययानि", "भ्वादयः",
    "अदादयः", "जुहोत्यादयः", "दिवादयः", "स्वादयः", "तुदादयः", "रुधादयः", "तनादयः", "क्र्यादयः", "चुरादयः",
    "ण्यन्तप्रक्रिया", "सन्नन्तप्रक्रिया", "यङन्तप्रक्रिया", "यङ्लुक्प्रक्रिया", "नामधातवः", "कण्ड्वादयः",
    "आत्मनेपदप्रक्रिया", "परस्मैपदप्रक्रिया", "भावकर्मप्रक्रिया", "कर्मकर्तृप्रक्रिया", "लकारार्थप्रक्रिया",
    "कृदन्ते कृत्यप्रक्रिया", "पूर्वकृदन्तम्", "उणादयः", "उत्तरकृदन्तम्", "विभक्त्यर्थाः", "समासाः", "अव्ययीभावः",
    "तत्पुरुषः", "बहुव्रीहिः", "द्वन्द्वः", "समासान्ताः", "तद्धिताः", "अपत्याधिकारः", "रक्ताद्यर्थकाः",
    "चातुरर्थिकाः", "शैषिकाः", "विकारार्थकाः", "ठगधिकारः", "यदधिकारः", "छयतोऽधिकारः", "ठञधिकारः",
    "त्वतलोरधिकारः", "भवनाद्यर्थकाः", "मत्वर्थीयाः", "प्राग्दिशीयाः", "प्रागिवीयाः", "स्वार्थिकाः", "स्त्रीप्रत्ययाः")

# which order each commentary is read in on ashtadhyayi.com: (number field, chapter field, chapter names)
KAUMUDI_ORDER = ("skn", "sk_chapter", KAUMUDI_CHAPTERS)
LAGHU_ORDER = ("lskn", "lsk_chapter", LAGHU_CHAPTERS)
BOOK_ORDER = {"kaumudi": KAUMUDI_ORDER, "balamanorama": KAUMUDI_ORDER, "tattvabodhini": KAUMUDI_ORDER,
              "praudhamanorama": KAUMUDI_ORDER, "laghushabdendushekhar": KAUMUDI_ORDER,
              "laghukaumudi": LAGHU_ORDER, "sudha": LAGHU_ORDER, "sarala": LAGHU_ORDER}

# the books whose sutras ashtadhyayi.com lists in their own order: (number field, chapter field or None,
# chapter names, Sanskrit name, English name, website key)
ORDERS = (
    ("skn", "sk_chapter", KAUMUDI_CHAPTERS, "सिद्धान्तकौमुदी", "Siddhanta Kaumudi", "sk"),
    ("mskn", None, (), "मध्यसिद्धान्तकौमुदी", "Madhya Siddhanta Kaumudi", "msk"),
    ("lskn", "lsk_chapter", LAGHU_CHAPTERS, "लघुसिद्धान्तकौमुदी", "Laghu Siddhanta Kaumudi", "lsk"),
    ("sskn", None, (), "सारसिद्धान्तकौमुदी", "Sara Siddhanta Kaumudi", "ssk"),
    ("plskn", None, (), "परमलघुसिद्धान्तकौमुदी", "Paramalaghu Siddhanta Kaumudi", "plsk"),
    ("lpn", None, (), "लघुपाणिनीयम्", "Laghu Paniniyam", "lp"),
    ("rpn", None, (), "ऋजुपाणिनीयम्", "Rju Paniniyam", "rp"),
)

KINDS = (("S", "संज्ञासूत्राणि", "Definitions"), ("P", "परिभाषासूत्राणि", "Rules of reading"),
         ("AT", "अतिदेशसूत्राणि", "Extensions"), ("AD", "अधिकारसूत्राणि", "Headings"),
         ("V", "विधिसूत्राणि", "Operations"))


def _number(item, field):
    value = str(item.get(field) or "")
    return int(value) if value.isdigit() and value != "0" else None


def _link(sid, label=None, key=None):
    """An item that leads to the sutra in the Sutra text (Enter goes there)."""
    return Node(key or sid, label or sutraLabel(sid), target=sutraPath(sid), kind="result",
                detail=lambda s=sid: sections.sutraDetail(s))


def _firstLetter(text):
    text = (text or "").strip()
    if not text:
        return "?"
    letter = text[0]
    if len(text) > 1 and "ा" <= text[1] <= "ौ":       # a consonant with its vowel sign
        letter += text[1]
    return letter


def _byLetter(pairs, make):
    """Folders by first letter: pairs is [(text, value)], make(value) the items of one letter."""
    groups = {}
    for text, value in pairs:
        groups.setdefault(_firstLetter(text), []).append(value)
    return [folder(f"l{index}", f"{show(letter)} ({num(len(values))})", lambda v=values: make(v))
            for index, (letter, values) in enumerate(groups.items(), start=1)]


# ----- commentaries as books -----

def _bookLeaf(key, path, name, sid, label):
    def detail():
        value = mapping(path).get(sid)
        if isinstance(value, dict):
            value = "\n\n".join(str(v) for v in (value.get("sa"), value.get("sd")) if v)
        head = sutraLabel(sid) if sid in sutraIndex() else ""
        return f"{head}\n{name}\n\n".lstrip() + show(plain(value or ""))
    dotted = sidToDotted(sid)
    return leaf(sid, label, detail=detail, kind="bookpage",
                url=f"{SITE}/sutraani/{dotted.replace('.', '/')}" if sid in sutraIndex() else None)


def _book(key, path, sanskrit, english):
    name = section(sanskrit, english)

    def children():
        data = mapping(path)
        keys = [k for k, v in data.items() if str(v or "").strip()]
        index = sutraIndex()
        others = [k for k in keys if k not in index]
        # p1, p10: the opening words of chapter 1, 10 of a Kaumudi; 23084: a sutra the commentary reads
        # that the Sutra text does not have; 1: an introduction
        intros = {k[1:]: k for k in others if k.startswith("p") and k[1:].isdigit()}
        order = BOOK_ORDER.get(key)
        result = []
        for k in others:
            if order and k in intros.values():
                continue
            label = num(sidToDotted(k)) if len(k) == 5 and k.isdigit() else f"{_('Introduction')} {num(k)}"
            result.append(_bookLeaf(key, path, name, k, label))
        if order:
            field, chapterField, chapters = order
            numbered = sorted((n, sid) for sid in keys if sid in index
                              for n in [_number(index[sid], field)] if n is not None)
            groups = {chapter: [] for chapter in intros}
            for n, sid in numbered:
                groups.setdefault(str(index[sid].get(chapterField) or "0"), []).append((n, sid))
            for chapter in sorted(groups, key=lambda c: int(c) if c.isdigit() else 0):
                position = int(chapter) - 1 if chapter.isdigit() else -1
                title = chapters[position] if 0 <= position < len(chapters) else f"{_('Chapter')} {chapter}"

                def pages(items=groups[chapter], intro=intros.get(chapter)):
                    found = [_bookLeaf(key, path, name, intro, f"{_('Introduction')}")] if intro else []
                    return found + [_bookLeaf(key, path, name, sid, f"{num(n)}. {sutraLabel(sid)}") for n, sid in items]
                result.append(folder(f"c{chapter}", f"{num(chapter)} {show(title)}", pages))
            return result
        padas = {}
        for sid in keys:
            if sid in index:
                item = index[sid]
                padas.setdefault((item.get("a"), item.get("p")), []).append(sid)
        for (a, p), sids in padas.items():
            result.append(folder(f"{a}.{p}", f"{_('Pada')} {num(f'{a}.{p}')} ({num(len(sids))})",
                                 lambda sids=sids: [_bookLeaf(key, path, name, s, sutraLabel(s)) for s in sids]))
        return result

    return folder(key, name, children, url=f"{SITE}/{key}",
                  detail=lambda: name + "\n" + _("Read it sutra after sutra: Enter opens a part, F4 reads, "
                                                "Alt+Down in the reading window goes on to the next sutra."))


def commentaryBooks():
    def books():
        return [_book(key, path, sanskrit, english) for key, path, sanskrit, english in sections.COMMENTARIES
                if store().has(path)]
    return folder("vyakhyana", section("सूत्रपाठव्याख्यानानि", "Commentaries as books"), books,
                  detail=lambda: _("Each commentary on the sutras as a book, in the order it is read on "
                                   "ashtadhyayi.com: the Kaumudis by their chapters, the others by adhyaya and pada."))


# ----- the sutras by kind, in other orders, and their words -----

def sutraKinds():
    def kinds():
        index = sutraIndex()
        result = []
        for code, sanskrit, english in KINDS:
            sids = [sid for sid, item in index.items() if str(item.get("type", "")).split("$")[0] == code]
            if not sids:
                continue

            def items(sids=sids):
                result = []
                for sid in sids:
                    name = str(index[sid].get("type", "")).split("$")
                    extra = f" — {show(name[1])}" if len(name) > 1 and name[1] else ""
                    result.append(_link(sid, sutraLabel(sid) + extra))
                return result
            if len(sids) > 400:                 # the many vidhi sutras by adhyaya
                byAdhyaya = {}
                for sid in sids:
                    byAdhyaya.setdefault(index[sid].get("a"), []).append(sid)
                make = (lambda groups=byAdhyaya, items=items: [
                    folder(a, f"{_('Adhyaya')} {num(a)} ({num(len(s))})", lambda s=s: items(s))
                    for a, s in groups.items()])
            else:
                make = items
            result.append(folder(code, f"{section(sanskrit, english)} ({num(len(sids))})", make))
        return result
    return folder("sutratype", section("सूत्रप्रभेदाः", "Sutras by kind"), kinds, url=f"{SITE}/sutratype")


def sutraOrders():
    def orders():
        index = sutraIndex()
        result = []
        for field, chapterField, chapters, sanskrit, english, site in ORDERS:
            numbered = sorted((n, sid) for sid, item in index.items() for n in [_number(item, field)] if n is not None)
            if not numbered:
                continue
            result.append(folder(site, f"{section(sanskrit, english)} ({num(len(numbered))})",
                                 lambda numbered=numbered, cf=chapterField, ch=chapters, f=field:
                                 _orderParts(numbered, cf, ch, f), url=f"{SITE}/sutraani/{site}n"))
        everything = list(index)
        result.append(folder("az", section("अकारादिक्रमः", "All sutras, alphabetical"),
                             lambda: _byLetter(sorted((index[s].get("s", ""), s) for s in everything),
                                               lambda sids: [_link(s) for s in sids])))
        return result
    return folder("sutrakrama", section("विशिष्टसूत्रक्रमाः", "Sutras in other orders"), orders,
                  url=f"{SITE}/sutrakrama")


def _orderParts(numbered, chapterField, chapters, field):
    index = sutraIndex()

    def line(n, sid):
        return _link(sid, f"{num(n)}. {sutraLabel(sid)}")
    parts = [
        folder("own", section("ग्रन्थक्रमः", "In the order of the book"), lambda: _ownOrder(numbered, chapterField, chapters, line)),
        folder("ashtadhyayi", section("अष्टाध्यायीक्रमः", "In the order of the Ashtadhyayi"),
               lambda: [line(n, sid) for n, sid in sorted(numbered, key=lambda x: x[1])]),
        folder("az", section("अकारादिक्रमः", "Alphabetical"),
               lambda: _byLetter(sorted((index[sid].get("s", ""), (n, sid)) for n, sid in numbered),
                                 lambda pairs: [line(n, sid) for n, sid in pairs]))]
    return parts


def _ownOrder(numbered, chapterField, chapters, line):
    index = sutraIndex()
    if not chapterField:
        parts = [numbered[i:i + 100] for i in range(0, len(numbered), 100)]
        return [folder(str(part[0][0]), f"{num(part[0][0])} - {num(part[-1][0])}",
                       lambda part=part: [line(n, sid) for n, sid in part]) for part in parts]
    groups = {}
    for n, sid in numbered:
        groups.setdefault(str(index[sid].get(chapterField) or "0"), []).append((n, sid))
    result = []
    for chapter in sorted(groups, key=lambda c: int(c) if c.isdigit() else 0):
        position = int(chapter) - 1 if chapter.isdigit() else -1
        title = chapters[position] if 0 <= position < len(chapters) else chapter
        result.append(folder(f"c{chapter}", f"{num(chapter)} {show(title)}",
                             lambda items=groups[chapter]: [line(n, sid) for n, sid in items]))
    return result


def wordIndex():
    def letters():
        words = {}
        for sid, item in sutraIndex().items():
            for part in str(item.get("pc", "")).split("##"):
                word = part.split("$")[0].strip()
                if word:
                    sids = words.setdefault(word, [])
                    if sid not in sids:
                        sids.append(sid)
        pairs = sorted(words.items())
        return _byLetter([(word, (word, sids)) for word, sids in pairs], lambda entries: [
            folder(f"w{i}", f"{show(word)} ({num(len(sids))})", lambda sids=sids: [_link(s) for s in sids])
            for i, (word, sids) in enumerate(entries, start=1)])
    return folder("wordindex", section("अष्टाध्यायीशब्दानुक्रमः", "Words of the sutras"), letters,
                  url=f"{SITE}/wordindex",
                  detail=lambda: _("Every word of the sutras (from their padaccheda), with the sutras it is in."))
