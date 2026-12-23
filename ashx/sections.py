# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The tree the Explorer shows: one folder for each text of ashtadhyayi.com, made from the data files.

Folders are made only when they are opened, so the program starts quickly. A path is the keys from
the top down, for example sutraani/1/1/1/kashika (Kashika on sutra 1.1.1) or dhatu/1/01.0001/tin/plat.
"""

from . import appstate
from .i18n import L
from .markup import joinFields, oneLine, plain, sidToDotted
from .nodes import Node, folder, leaf

SITE = "https://ashtadhyayi.com"

# names used in many places
VIBHAKTI = ("प्रथमा", "द्वितीया", "तृतीया", "चतुर्थी", "पञ्चमी", "षष्ठी", "सप्तमी", "सम्बोधनम्")
VACHANA = ("एकवचनम्", "द्विवचनम्", "बहुवचनम्")
PURUSHA = ("प्रथमपुरुषः", "मध्यमपुरुषः", "उत्तमपुरुषः")
LINGA = {"P": "पुंलिङ्गम्", "S": "स्त्रीलिङ्गम्", "N": "नपुंसकलिङ्गम्", "A": "अव्ययम्"}
GANA = {"1": "भ्वादिः", "2": "अदादिः", "3": "जुहोत्यादिः", "4": "दिवादिः", "5": "स्वादिः", "6": "तुदादिः",
        "7": "रुधादिः", "8": "तनादिः", "9": "क्र्यादिः", "10": "चुरादिः"}
PADA = {"P": "परस्मैपदी", "A": "आत्मनेपदी", "U": "उभयपदी"}
IT = {"S": "सेट्", "A": "अनिट्", "V": "वेट्"}
KARMA = {"S": "सकर्मकः", "A": "अकर्मकः", "D": "द्विकर्मकः"}
SUTRA_TYPE = {"S": "संज्ञासूत्रम्", "P": "परिभाषासूत्रम्", "V": "विधिसूत्रम्", "AT": "अतिदेशसूत्रम्",
              "AD": "अधिकारसूत्रम्", "N": "निषेधसूत्रम्", "NY": "नियमसूत्रम्"}
LAKARA = (("lat", "लट्"), ("lit", "लिट्"), ("lut", "लुट्"), ("lrut", "लृट्"), ("lot", "लोट्"), ("lang", "लङ्"),
          ("vidhiling", "विधिलिङ्"), ("ashirling", "आशीर्लिङ्"), ("lung", "लुङ्"), ("lrung", "लृङ्"))
PADA_OF_FORMS = (("p", "परस्मैपदम्"), ("a", "आत्मनेपदम्"))

# commentaries on the sutras: (key, file, Sanskrit name, English name). A commentary that comes to the
# website later (a new file in sutraani keyed by sutra numbers) is added by discoverCommentaries().
COMMENTARIES = [
    ("sutrartha", "sutraani/sutrartha.txt", "सूत्रार्थः", "Meaning in Sanskrit"),
    ("english", "sutraani/vasu_english.txt", "वसुः", "English, Vasu"),
    ("kashika", "sutraani/kashika.txt", "काशिका", "Kashika"),
    ("nyaas", "sutraani/nyaas.txt", "न्यासः", "Nyasa"),
    ("padamanjari", "sutraani/padamanjari.txt", "पदमञ्जरी", "Padamanjari"),
    ("bhashya", "sutraani/bhashya.txt", "महाभाष्यम्", "Mahabhashya"),
    ("kaumudi", "sutraani/kaumudi.txt", "सिद्धान्तकौमुदी", "Siddhanta Kaumudi"),
    ("balamanorama", "sutraani/balamanorama.txt", "बालमनोरमा", "Balamanorama"),
    ("tattvabodhini", "sutraani/tattvabodhini.txt", "तत्त्वबोधिनी", "Tattvabodhini"),
    ("praudhamanorama", "sutraani/praudhamanorama.txt", "प्रौढमनोरमा", "Praudhamanorama"),
    ("laghushabdendushekhar", "sutraani/laghushabdendushekhar.txt", "लघुशब्देन्दुशेखरः", "Laghushabdendushekhara"),
    ("sudha", "sutraani/sudha.txt", "सुधा", "Sudha"),
    ("laghukaumudi", "sutraani/laghukaumudi.txt", "लघुसिद्धान्तकौमुदी", "Laghu Siddhanta Kaumudi"),
    ("sarala", "sutraani/sarala.txt", "सरला", "Sarala"),
    ("prakriyasarvasvam", "sutraani/prakriyasarvasvam.txt", "प्रक्रियासर्वस्वम्", "Prakriyasarvasva"),
]
_KNOWN_COMMENTARIES = len(COMMENTARIES)
# files in sutraani that are not commentaries
SUTRA_FILES = {"sutraani/data.txt", "sutraani/vartika.txt", "sutraani/sutra_prayogas.txt",
               "sutraani/sutrartha_english.txt", "sutraani/vasu_english_summary.txt"}


def discoverCommentaries():
    """Add the commentaries that came to the website after this version of the program: a file in
    sutraani whose keys are sutra numbers (11001). Its name is taken from the file."""
    del COMMENTARIES[_KNOWN_COMMENTARIES:]
    known = {path for _k, path, *_n in COMMENTARIES} | SUTRA_FILES
    for path in store().paths():
        if not path.startswith("sutraani/") or path in known or not path.endswith((".txt", ".json")):
            continue
        value = store().tryLoad(path, None)
        data = value.get("data") if isinstance(value, dict) and isinstance(value.get("data"), dict) else value
        if not isinstance(data, dict) or not data:
            continue
        keys = list(data)[:50]
        if sum(1 for k in keys if str(k).isdigit() and len(str(k)) == 5) * 2 < len(keys):
            continue
        key = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        name = str(value.get("name", "")) if isinstance(value, dict) and isinstance(value.get("name"), str) else ""
        COMMENTARIES.append((key, path, name or key.replace("_", " "), ""))
        PLACES.add(key)

results = []        # [(title, path)] of the last search, shown in the Search results folder
resultsTitle = ""


# ----- reading the data -----

def store():
    return appstate.store


def show(text):
    return appstate.show(text or "")


def num(number):
    return appstate.num(number)


def records(path):
    """The list of records of a data file ({"name", "data": [...]}), or [] when it is not there."""
    value = store().tryLoad(path, None)
    if isinstance(value, dict):
        value = value.get("data", [])
    return value if isinstance(value, list) else []


def mapping(path):
    """The dict of a data file that maps keys to texts ({key: text} or {"name", "data": {key: text}})."""
    value = store().tryLoad(path, None)
    if isinstance(value, dict) and isinstance(value.get("data"), dict) and "name" in value:
        value = value["data"]
    return value if isinstance(value, dict) else {}


_keySets = {}


def hasText(path, key):
    """Whether a commentary file has a text for key. The keys are remembered, so the file need not stay
    in memory."""
    if path not in _keySets:
        _keySets[path] = {k for k, v in mapping(path).items() if _textOf(v).strip()}
    return key in _keySets[path]


def forget():
    """After a data update: read the files again."""
    _keySets.clear()
    _index.clear()
    from . import verbforms         # here, not at the top: verbforms reads this module
    verbforms.forget()
    from . import koshaindex
    koshaindex.forget()


def _textOf(value):
    if isinstance(value, dict):
        return "\n\n".join(str(v) for v in value.values() if v)
    if isinstance(value, list):
        return "\n".join(str(v) for v in value if v)
    return "" if value is None else str(value)


def section(sanskrit, english):
    """The name of a part, in the language of the menus and the script of the texts."""
    return show(L(sanskrit, english))


def detailOf(fields):
    """The detail text of a node from (label, value) fields, in the chosen script."""
    return show(joinFields(fields))


# ----- sutras of the Ashtadhyayi -----

_index = {}


def sutraIndex():
    """{sid: record} for the sutras, in order."""
    if "sutras" not in _index:
        _index["sutras"] = {item.get("i"): item for item in records("sutraani/data.txt") if item.get("i")}
    return _index["sutras"]


def sutraPath(sid):
    dotted = sidToDotted(sid)
    return "sutraani/" + dotted.replace(".", "/")


def sutraLabel(sid):
    item = sutraIndex().get(sid)
    dotted = sidToDotted(sid)
    return f"{num(dotted)} {show(item.get('s', ''))}" if item else num(dotted)


def _padaccheda(pc):
    words = []
    for part in (pc or "").split("##"):
        fields = part.split("$")
        if not fields or not fields[0]:
            continue
        word = fields[0]
        kind = fields[1] if len(fields) > 1 else ""
        vib = fields[2] if len(fields) > 2 else ""
        vac = fields[3] if len(fields) > 3 else ""
        if kind == "T":
            words.append(f"{word} (तिङन्तम्)")
        elif vib == "0":
            words.append(f"{word} (अव्ययम्)")
        elif vib.isdigit() and vac.isdigit() and 1 <= int(vib) <= 8 and 1 <= int(vac) <= 3:
            words.append(f"{word} ({VIBHAKTI[int(vib) - 1]}, {VACHANA[int(vac) - 1]})")
        else:
            words.append(word)
    return ", ".join(words)


def _anuvritti(an):
    words = []
    for part in (an or "").split("##"):
        fields = part.split("$")
        if fields and fields[0]:
            sid = fields[1] if len(fields) > 1 else ""
            words.append(f"{fields[0]} ({sidToDotted(sid)})" if sid else fields[0])
    return ", ".join(words)


def _adhikara(ad):
    fields = (ad or "").split("$")
    if not fields or not fields[0]:
        return ""
    numbers = [f for f in fields[1:] if f.isdigit()]
    return f"{fields[0]} ({'.'.join(numbers)})" if len(numbers) == 3 else fields[0]


def _sutraType(value):
    fields = (value or "").split("$")
    kind = SUTRA_TYPE.get(fields[0], fields[0])
    name = fields[1] if len(fields) > 1 else ""
    return f"{kind}, {name}" if name and kind else (kind or name)


def _number(value):
    return value if value and value not in ("0", "-") else ""


def sutraDetail(sid):
    item = sutraIndex().get(sid, {})
    meaning = mapping("sutraani/sutrartha.txt").get(sid)
    meaning = meaning.get("sa", "") if isinstance(meaning, dict) else meaning
    english = mapping("sutraani/sutrartha_english.txt").get(sid) or mapping("sutraani/vasu_english_summary.txt").get(sid)
    fields = [
        ("", item.get("s", "")),
        (section("पदच्छेदः", "Words"), _padaccheda(item.get("pc"))),
        (section("सूत्रप्रकारः", "Kind"), _sutraType(item.get("type"))),
        (section("अनुवृत्तिः", "Carried over"), _anuvritti(item.get("an"))),
        (section("अधिकारः", "Heading"), _adhikara(item.get("ad"))),
        (section("सम्पूर्णसूत्रम्", "Whole sutra"), item.get("ss", "")),
        (section("सूत्रार्थः", "Meaning"), meaning),
        (section("अर्थः", "English"), english),
        (section("सिद्धान्तकौमुदी", "Siddhanta Kaumudi number"), _number(item.get("skn"))),
        (section("लघुसिद्धान्तकौमुदी", "Laghu Siddhanta Kaumudi number"), _number(item.get("lskn"))),
    ]
    detail = show(joinFields(fields))
    if item.get("s"):
        detail = num(sidToDotted(sid)) + " " + detail
    return detail


def _vartikas():
    if "vartika" not in _index:
        found = {}
        for item in records("sutraani/vartika.txt"):
            found.setdefault(str(item.get("sutra", "")).strip(), []).append(item.get("vartika", ""))
        _index["vartika"] = found
    return _index["vartika"]


def _prayogas():
    value = store().tryLoad("sutraani/sutra_prayogas.txt", {})
    data = value.get("data") if isinstance(value, dict) else None
    return data if isinstance(data, dict) else {}


def _formatPrayogas(entries):
    lines = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        where = " ".join(x for x in (entry.get("text", ""), entry.get("loc", "")) if x)
        line = f"{entry.get('word', '')} — {where}"
        if entry.get("pada"):
            line += f"\n{entry['pada']}"
        if entry.get("ref"):
            line += f"\n{plain(entry['ref'])}"
        lines.append(line)
    return "\n\n".join(lines)


def commentaryText(key, sid):
    for ckey, path, sanskrit, english in COMMENTARIES:
        if ckey == key:
            value = mapping(path).get(sid)
            if isinstance(value, dict):         # sutrartha: short meaning, then the explanation
                value = "\n\n".join(v for v in (value.get("sa"), value.get("sd")) if v)
            return value or ""
    return ""


def _sutraChildren(sid, item):
    dotted = sidToDotted(sid)
    children = []
    for key, path, sanskrit, english in COMMENTARIES:
        if not store().has(path) or not hasText(path, sid):
            continue
        children.append(leaf(key, section(sanskrit, english),
                             detail=lambda k=key, s=sid, n=section(sanskrit, english):
                             f"{sutraLabel(s)}\n{n}\n\n" + show(plain(commentaryText(k, s))),
                             url=_sutraUrl(dotted), kind="commentary"))
    vartikas = _vartikas().get(dotted)
    if vartikas:
        children.append(leaf("vartika", section("वार्तिकानि", "Vartikas"),
                             detail=lambda v=vartikas, s=sid:
                             f"{sutraLabel(s)}\n\n" + show("\n\n".join(plain(x) for x in v)),
                             kind="commentary"))
    prayogas = _prayogas().get(dotted)
    if prayogas:
        children.append(leaf("prayoga", section("काव्यप्रयोगाः", "Uses in literature"),
                             detail=lambda e=prayogas, s=sid:
                             f"{sutraLabel(s)}\n\n" + show(_formatPrayogas(e)),
                             kind="commentary"))
    return children


def _sutraUrl(dotted):
    return f"{SITE}/sutraani/{dotted.replace('.', '/')}"


def _sutraNode(sid, item):
    dotted = sidToDotted(sid)
    return folder(item.get("n") or dotted.rsplit(".", 1)[-1], f"{num(dotted)} {show(item.get('s', ''))}",
                  lambda s=sid, i=item: _sutraChildren(s, i),
                  detail=lambda s=sid: sutraDetail(s), url=_sutraUrl(dotted), kind="sutra")


def _sutraSection():
    def adhyayas():
        result = []
        for a in range(1, 9):
            result.append(folder(str(a), f"{_('Adhyaya')} {num(a)}", lambda a=a: padas(a), kind="adhyaya"))
        return result

    def padas(a):
        return [folder(str(p), f"{_('Pada')} {num(f'{a}.{p}')}", lambda a=a, p=p: sutras(a, p), kind="pada")
                for p in range(1, 5)]

    def sutras(a, p):
        return [_sutraNode(sid, item) for sid, item in sutraIndex().items()
                if item.get("a") == str(a) and item.get("p") == str(p)]

    return folder("sutraani", section("सूत्रपाठः", "Sutra text"), adhyayas,
                  detail=lambda: section("अष्टाध्यायी", "Ashtadhyayi") + "\n" +
                  _("The 3983 sutras of Panini, each with its commentaries."), url=f"{SITE}/sutraani")


# ----- Shiva sutras and pratyaharas -----

def _shivasutra():
    def items():
        return [leaf(item.get("id"), f"{num(item.get('id'))} {show(item.get('sutra', ''))}",
                     detail=lambda i=item: detailOf([("", i.get("sutra")),
                                                     (section("काशिका", "Kashika"), i.get("kashika")),
                                                     (section("व्याख्या", "Explanation"), i.get("vyakhya"))]))
                for item in records("shivasutra/data.txt")]
    return folder("shivasutra", section("माहेश्वरसूत्राणि", "Shiva sutras"), items)


def _pratyahara():
    def items():
        return [leaf(str(index), f"{show(item.get('name', ''))} — {show(item.get('list', ''))}",
                     detail=lambda i=item: detailOf(
                         [("", i.get("name")), (section("वर्णाः", "Letters"), i.get("list")),
                          (section("सूत्रम्", "Sutra"), f"{i.get('sutra', '')} {i.get('sutranum', '')}")]))
                for index, item in enumerate(records("pratyahara/data.txt"), start=1)]
    return folder("pratyahara", section("प्रत्याहाराः", "Pratyaharas"), items)


# ----- dhatus -----

def dhatuIndex():
    if "dhatu" not in _index:
        _index["dhatu"] = {item.get("baseindex"): item for item in records("dhatu/data.txt") if item.get("baseindex")}
    return _index["dhatu"]


def dhatuPath(baseindex):
    item = dhatuIndex().get(baseindex, {})
    return f"dhatu/{item.get('gana', baseindex.split('.')[0].lstrip('0'))}/{baseindex}"


def dhatuLabel(item):
    return f"{show(item.get('dhatu', ''))} {show(item.get('artha', ''))}".strip()


def _dhatuDetail(item):
    upasargas = []
    for entry in item.get("upasargas") or []:
        if isinstance(entry, dict):
            meaning = entry.get("artha_hindi") or entry.get("artha") or ""
            upasargas.append(f"{entry.get('name', '')}: {meaning}" if meaning else entry.get("name", ""))
    fields = [
        ("", f"{item.get('dhatu', '')} {item.get('artha', '')}"),
        (section("औपदेशिकः", "As taught"), item.get("aupadeshik")),
        (section("गणः", "Class"), f"{GANA.get(item.get('gana'), item.get('gana', ''))} ({item.get('gana', '')})"),
        (section("पदम्", "Voice"), PADA.get(item.get("pada"), "")),
        (section("इट्", "It"), IT.get(item.get("settva"), "")),
        (section("कर्म", "Object"), KARMA.get(item.get("karma"), "")),
        (section("अर्थः", "English"), item.get("artha_english")),
        (section("अर्थः", "Hindi"), item.get("artha_hindi")),
        (section("अन्तर्गणः", "Sub-group"), item.get("antarganas")),
        (section("उपसर्गाः", "With prefixes"), "\n".join(upasargas)),
        (section("सङ्ख्या", "Number"), item.get("baseindex")),
        (section("सिद्धान्तकौमुदी", "Siddhanta Kaumudi sutra"), _number(item.get("sk_sutra"))),
        (section("लघुसिद्धान्तकौमुदी", "Laghu Siddhanta Kaumudi sutra"), _number(item.get("lsk_sutra"))),
    ]
    for key, name in (("artha_note", "अर्थटिप्पणी"), ("dhatu_note", "धातुटिप्पणी"), ("pada_note", "पदटिप्पणी"),
                      ("karma_note", "कर्मटिप्पणी"), ("pathabhed_note", "पाठभेदः"),
                      ("dhaturoopnandini_note", "धातुरूपनन्दिनी")):
        fields.append((name, item.get(key)))
    return detailOf(fields)


def _formsTable(forms, rows, columns=VACHANA):
    """Forms separated by ; laid out as rows: 'प्रथमपुरुषः: भवति, भवतः, भवन्ति'."""
    values = [f.strip() for f in (forms or "").split(";")]
    lines = []
    for index, row in enumerate(rows):
        part = values[index * len(columns):(index + 1) * len(columns)]
        if any(part):
            lines.append(f"{row}: " + ", ".join(p.replace(",", " / ") or "-" for p in part))
    return "\n".join(lines)


# The forms of a dhatu, in the files of ashtadhyayi.com (made with Vidyut): for the dhatu itself (शुद्ध)
# and for its causative (णिजन्त), desiderative (सन्नन्त) and intensive (यङन्त, यङ्लुगन्त) stems, each in
# the active voice (कर्तरि), the passive and impersonal voice (कर्मणि / भावे) and as krdantas.
# (key, file part, Sanskrit name, English name); the dhatu itself has no folder of its own, so the
# places of the forms stay what they were (dhatu/1/01.0001/tin/plat).
PRAKRIYAS = (("", "shuddha", "शुद्धधातुः", "The dhatu itself"),
             ("nich", "nich", "णिजन्तम्", "Causative (nich)"),
             ("san", "san", "सन्नन्तम्", "Desiderative (san)"),
             ("yang", "yang", "यङन्तम्", "Intensive (yang)"),
             ("yangluk", "yangluk", "यङ्लुगन्तम्", "Intensive without yang (yangluk)"))
# (key, file part, Sanskrit name, English name)
VOICES = (("tin", "kartari", "कर्तरि प्रयोगः", "Active voice"),
          ("karmani", "karmani", "कर्मणि / भावे प्रयोगः", "Passive and impersonal voice"),
          ("krut", "krut", "कृदन्तरूपाणि", "Participles and nouns"))
OLD_KRUT_FILE = "dhatu/dhatuforms_krut.txt"     # the older list of krdantas (some forms differ from Vidyut's)
KRUT_CELLS = ("प्रातिपदिकम्", "पुंलिङ्गम्", "स्त्रीलिङ्गम्", "नपुंसकलिङ्गम्", "अव्ययम्")


def prakriyaHint():
    """The last line of a table of forms or a krdanta: how to see its prakriya."""
    return "\n\n" + _("Ctrl+P: the prakriya of a form, step by step with the sutras.")


def formsFile(prakriya, voice):
    """dhatu/dhatuforms_vidyut_nich_kartari.txt for ("nich", "tin")."""
    part = next(p for key, p, *_ in PRAKRIYAS if key == prakriya)
    kind = next(p for key, p, *_ in VOICES if key == voice)
    return f"dhatu/dhatuforms_vidyut_{part}_{kind}.txt"


def formKey(pada, lakara):
    """The key of a table in the data: plat, aashirling."""
    return pada + lakara


def splitFormKey(key):
    """plat -> (परस्मैपदम्, लट्); None for a key that is not one."""
    for code, padaName in PADA_OF_FORMS:
        if key.startswith(code):
            lakara = next((name for lcode, name in LAKARA if key[len(code):] == lcode), None)
            if lakara:
                return padaName, lakara
    return None


def alternatives(cell):
    """The forms of one cell: 'भवति' or 'बभूव,बभूविथ' or 'भूतवत्/भूतवद्'."""
    return [f.strip() for f in str(cell or "").replace("/", ",").split(",") if f.strip()]


def prakriyaName(prakriya):
    return next((section(sa, en) for key, _p, sa, en in PRAKRIYAS if key == prakriya), "")


def voiceName(voice):
    return next((section(sa, en) for key, _p, sa, en in VOICES if key == voice), "")


def _tinForms(item, forms, heading):
    """A leaf for each table: 'लट् परस्मैपदम्: भवति'. The first form is in the title, so the list can be
    read through like a summary."""
    result = []
    for prefix, padaName in PADA_OF_FORMS:
        for key, name in LAKARA:
            value = forms.get(formKey(prefix, key))
            if value:
                title = f"{name} {padaName}"
                first = ", ".join(alternatives(str(value).split(";")[0]))
                result.append(leaf(formKey(prefix, key), show(f"{title}: {first}" if first else title),
                                   detail=lambda v=value, t=title:
                                   (show(f"{dhatuLabel(item)}\n{heading}{t}\n\n" + _formsTable(v, PURUSHA))
                                    + prakriyaHint())))
    return result


def _krutLine(name, value):
    """'क्त: भूतः, भूता, भूतम्' (the words; the stem alone when there are none, as for क्त्वा)."""
    groups = []
    for group in str(value or "").split(";"):
        cells = group.split(",")
        words = [", ".join(alternatives(c)) for c in cells[1:] if alternatives(c)]
        if not words and cells and alternatives(cells[0]):
            words = [", ".join(alternatives(cells[0]))]
        if words:
            groups.append(", ".join(words))
    return f"{name}: {' / '.join(groups)}" if groups else ""


def _krutDetail(name, value):
    """The krdanta of one suffix, a line for each gender."""
    lines = [name]
    for group in str(value or "").split(";"):
        cells = group.split(",")
        if len(cells) == 1 or not any(alternatives(c) for c in cells[1:]):
            lines.append(f"अव्ययम्: {', '.join(alternatives(cells[0]))}")
            continue
        for cellName, cell in zip(KRUT_CELLS, cells):
            if alternatives(cell):
                lines.append(f"{cellName}: {', '.join(alternatives(cell))}")
    return "\n".join(lines)


def _krutForms(forms):
    return "\n".join(line for line in (_krutLine(name, value) for name, value in forms.items()) if line)


def _krutItems(item, forms, heading):
    """A leaf for each suffix, its forms in the title: 'क्त: भूतः, भूता, भूतम्'."""
    return [leaf(name, show(_krutLine(name, value)), kind="krutform",
                 detail=lambda n=name, v=value: show(f"{dhatuLabel(item)}\n{heading}\n\n" + _krutDetail(n, v))
                 + prakriyaHint())
            for name, value in forms.items() if _krutLine(name, value)]


def _formsOf(prakriya, voice, baseindex):
    """The forms of a dhatu in one file: {key: forms}."""
    path = formsFile(prakriya, voice)
    forms = mapping(path).get(baseindex) if store().has(path) else None
    return forms if isinstance(forms, dict) else {}


def _mayHave(prakriya, voice, baseindex):
    """Whether the dhatu has forms in that file, without reading the file when the verb-form index knows."""
    from . import verbforms         # here, not at the top: verbforms reads this module
    path = formsFile(prakriya, voice)
    known = verbforms.hasForms(path, baseindex)
    if known is not None:
        return known
    return store().has(path)


def _oldKrut(baseindex, item):
    """The older list of krdantas: some words differ from Vidyut's (मोदितः beside मुदितः)."""
    from . import verbforms
    known = verbforms.hasForms(OLD_KRUT_FILE, baseindex)
    if known is False or (known is None and not store().has(OLD_KRUT_FILE)):
        return None
    heading = section("कृदन्तरूपाणि, पूर्वसङ्ग्रहः", "Participles and nouns, the older list")

    def forms():
        value = mapping(OLD_KRUT_FILE).get(baseindex)
        return value if isinstance(value, dict) else {}

    def line(name, value):
        return f"{name}: {', '.join(alternatives(value))}"

    def children():
        items = [leaf(name, show(line(name, value)), kind="krutform",
                      detail=lambda n=name, v=value: show(f"{dhatuLabel(item)}\n{heading}\n\n{line(n, v)}")
                      + prakriyaHint())
                 for name, value in forms().items() if alternatives(value)]
        return items or [leaf("none", _("No forms of this kind in the data."))]

    return folder("oldkrut", heading, children, detail=lambda: show(
        f"{dhatuLabel(item)}\n{heading}\n\n" + "\n".join(line(n, v) for n, v in forms().items() if alternatives(v))))


def _summary(baseindex, item):
    """The main forms of every kind in one text: the first thing to read about a dhatu."""
    from . import verbforms

    def detail():
        text = verbforms.summary(baseindex)
        if text is None:
            verbforms.prepare()
            return show(f"{dhatuLabel(item)}\n\n") + _("The verb forms are being read (about half a minute the "
                                                          "first time). Select this item again in a moment.")
        return show(f"{dhatuLabel(item)}\n\n{text}")

    return leaf("summary", section("मुख्यरूपाणि", "Main forms"), detail=detail)


def _voiceNodes(baseindex, item, prakriya):
    nodes = []
    for voice, _part, sanskrit, english in VOICES:
        if not _mayHave(prakriya, voice, baseindex):
            continue
        heading = ", ".join(n for n in (prakriyaName(prakriya) if prakriya else "", section(sanskrit, english)) if n)

        def children(voice=voice, heading=heading):
            forms = _formsOf(prakriya, voice, baseindex)
            if not forms:
                return [leaf("none", _("No forms of this kind in the data."))]
            if voice == "krut":
                return _krutItems(item, forms, heading)
            return _tinForms(item, forms, heading + ", ")

        def detail(voice=voice, heading=heading):
            forms = _formsOf(prakriya, voice, baseindex)
            if voice == "krut":
                body = _krutForms(forms)
            else:
                body = "\n\n".join(f"{lakara} {pada}\n" + _formsTable(value, PURUSHA)
                                     for key, value in forms.items()
                                     for pada, lakara in [splitFormKey(key) or ("", key)])
            return show(f"{dhatuLabel(item)}\n{heading}\n\n{body}")

        nodes.append(folder(voice, section(sanskrit, english), children, detail=detail))
    return nodes


def _dhatuPrayogas(entries):
    lines = []
    for key, uses in sorted(entries.items()):
        parts = key.split("_")
        form = parts[-1] if parts else key
        lakara = next((name for code, name in LAKARA if parts and parts[0][1:] == code), "")
        lines.append(f"{form} ({lakara})" if lakara else form)
        for use in uses if isinstance(uses, list) else []:
            if isinstance(use, dict):
                lines.append(f"  {use.get('book', '')} {use.get('num', '')}: {use.get('text', '')}")
        lines.append("")
    return "\n".join(lines).strip()


def _dhatuChildren(baseindex, item):
    children = [_summary(baseindex, item)] + _voiceNodes(baseindex, item, "")
    children.append(_oldKrut(baseindex, item))
    for prakriya, _part, sanskrit, english in PRAKRIYAS[1:]:
        if any(_mayHave(prakriya, voice, baseindex) for voice, *_rest in VOICES):
            children.append(folder(prakriya, section(sanskrit, english),
                                   lambda p=prakriya: _voiceNodes(baseindex, item, p)))
    uses = mapping("dhatu/dhatuprayogas.txt").get(baseindex)
    if uses:
        children.append(leaf("prayoga", section("प्रयोगाः", "Uses in literature"),
                             detail=lambda: (show(f"{dhatuLabel(item)}\n\n" + _dhatuPrayogas(uses)))))
    return children


def _dhatuSection():
    def ganas():
        return [folder(g, f"{num(g)} {GANA[g]}", lambda g=g: dhatus(g), kind="gana") for g in GANA]

    def dhatus(g):
        return [folder(b, dhatuLabel(item), lambda b=b, i=item: _dhatuChildren(b, i),
                       detail=lambda i=item: _dhatuDetail(i),
                       url=f"{SITE}/dhatu/{b}", kind="dhatu")
                for b, item in dhatuIndex().items() if item.get("gana") == g]

    return folder("dhatu", section("धातुपाठः", "Verb roots"), ganas, url=f"{SITE}/dhatu")


# ----- nouns (shabda) -----

def shabdaIndex():
    if "shabda" not in _index:
        _index["shabda"] = {item.get("urlid"): item for item in records("shabda/data2.txt") if item.get("urlid")}
    return _index["shabda"]


def _firstLetter(word):
    return word[:1] if word else "?"


def shabdaPath(urlid):
    item = shabdaIndex().get(urlid, {})
    return f"shabda/{_firstLetter(item.get('word', ''))}/{urlid}"


def shabdaLabel(item):
    linga = LINGA.get(item.get("linga"), "")
    meaning = item.get("artha") or item.get("artha_eng") or ""
    text = f"{item.get('word', '')} {linga}".strip()
    return show(f"{text} — {meaning}" if meaning else text)


MEANING_NAMES = (("kosha_ap_eng", "आप्टे", "Apte, English"), ("kosha_ap_hin", "आप्टे", "Apte, Hindi"),
                 ("kosha_mw_eng", "मोनियर विलियम्स", "Monier-Williams"), ("kosha_bh_san", "भारतीकोशः", "Bharati kosha"))


def _shabdaDetail(item):
    fields = [
        ("", item.get("word")),
        (section("लिङ्गम्", "Gender"), LINGA.get(item.get("linga"), "")),
        (section("अर्थः", "Meaning"), item.get("artha")),
        (section("अर्थः", "English"), item.get("artha_eng")),
        (section("अर्थः", "Hindi"), item.get("artha_hin")),
        (section("व्युत्पत्तिः", "Derivation"), item.get("vyutpatti")),
        (section("टिप्पणी", "Notes"), item.get("shabda_notes")),
        (section("सूचना", "Information"), item.get("info")),
        (section("रूपाणि", "Forms"), _formsTable(item.get("forms"), VIBHAKTI)),
    ]
    meanings = mapping("shabda/shabda_meanings.txt").get(item.get("urlid")) or {}
    if isinstance(meanings, dict):
        for key, sanskrit, english in MEANING_NAMES:
            fields.append((section(sanskrit, english), meanings.get(key)))
    fields.append((section("प्रक्रिया", "Derivation step by step"), _shabdaPrakriya(item)))
    return detailOf(fields)


def _baseKey(value):
    """01.001 and 1.1 are the same word."""
    parts = str(value or "").split(".")
    return ".".join(str(int(p)) if p.isdigit() else p for p in parts)


def _shabdaPrakriya(item):
    """The steps of the forms of a word (shabda/shabdaprakriya.txt): each step with its sutras, which
    Ctrl+R lists."""
    if "shabdaPrakriya" not in _index:
        found = {}
        for entry in records("shabda/shabdaprakriya.txt"):
            found.setdefault(_baseKey(entry.get("baseindex")), []).append(entry)
        _index["shabdaPrakriya"] = found
    lines = []
    for entry in _index["shabdaPrakriya"].get(_baseKey(item.get("zbaseindex")), []):
        vib, vac = str(entry.get("vibhakti", "")), str(entry.get("vachan", ""))
        where = ""
        if vib.isdigit() and vac.isdigit() and 1 <= int(vib) <= 8 and 1 <= int(vac) <= 3:
            where = f" ({VIBHAKTI[int(vib) - 1]}, {VACHANA[int(vac) - 1]})"
        steps = []
        for step in entry.get("steps") or []:
            sutras = ", ".join(f"[[{s}]]" for s in step.get("sutras") or [])
            steps.append(f"{step.get('step', '')}" + (f" — {sutras}" if sutras else ""))
        lines.append(f"{entry.get('form', '')}{where}:\n" + "\n".join(steps))
    return "\n\n".join(lines)


def _shabdaSection():
    def letters():
        groups = {}
        for urlid, item in shabdaIndex().items():
            groups.setdefault(_firstLetter(item.get("word", "")), []).append((urlid, item))
        return [folder(letter, f"{show(letter)} ({num(len(words))})", lambda w=words, l=letter: [
            leaf(u, shabdaLabel(i), detail=lambda i=i: _shabdaDetail(i), kind="shabda")
            for u, i in w]) for letter, words in groups.items()]
    return folder("shabda", section("शब्दरूपाणि", "Noun forms"), letters)


# ----- texts that are simple lists -----

def _simpleList(key, title, path, label, fields, kind="", groupBy=None, groupTitle=None):
    """A folder of the records of one file. label(record) is the line, fields(record) the detail fields.
    groupBy(record) puts the records in sub-folders."""
    def make(items):
        return [leaf(str(index), label(item), detail=lambda i=item: detailOf(fields(i)), kind=kind)
                for index, item in items]

    def children():
        numbered = list(enumerate(records(path), start=1))
        if not groupBy:
            return make(numbered)
        groups = {}
        for index, item in numbered:
            groups.setdefault(str(groupBy(item)), []).append((index, item))
        return [folder(g, groupTitle(g) if groupTitle else num(g), lambda items=items: make(items))
                for g, items in groups.items()]

    return folder(key, title, children)


def _ganapath():
    return _simpleList("ganapath", section("गणपाठः", "Lists of words"), "ganapath/data.txt",
                       lambda i: show(f"{i.get('name', '')} ({i.get('sutra', '')})"),
                       lambda i: [("", i.get("name")), (section("सूत्रम्", "Sutra"), i.get("sutra")),
                                  (section("वार्तिकम्", "Vartika"), i.get("vartika")),
                                  (section("प्रकारः", "Kind"), i.get("type")),
                                  (section("शब्दाः", "Words"), i.get("words"))])


def _unaadi():
    return _simpleList("unaadi", section("उणादिसूत्राणि", "Unadi sutras"), "unaadi/data.txt",
                       lambda i: show(f"{num(_unaadiNumber(i))} {i.get('sutra', '')}"),
                       lambda i: [("", i.get("sutra")), (section("सङ्ख्या", "Number"), _unaadiNumber(i)),
                                  (section("प्रत्ययः", "Suffix"), i.get("pratyay")),
                                  (section("सिद्धान्तकौमुदी", "Siddhanta Kaumudi"), i.get("sk"))],
                       groupBy=lambda i: str(i.get("i", ""))[:-3] or "0",
                       groupTitle=lambda g: f"{_('Pada')} {num(g)}")


def _unaadiNumber(item):
    value = str(item.get("i", ""))
    return f"{value[:-3]}.{int(value[-3:])}" if len(value) > 3 and value.isdigit() else value


def _fit():
    return _simpleList("fit", section("फिट्सूत्राणि", "Phit sutras"), "fit/data.txt",
                       lambda i: show(f"{num(str(i.get('p', '')) + '.' + str(i.get('n', '')))} {i.get('s', '')}"),
                       lambda i: [("", i.get("s")), (section("सिद्धान्तकौमुदी", "Siddhanta Kaumudi"), i.get("sk"))],
                       groupBy=lambda i: i.get("p", ""), groupTitle=lambda g: f"{_('Pada')} {num(g)}")


def _linganushasanam():
    return _simpleList("linganushasanam", section("लिङ्गानुशासनम्", "Gender rules"), "linganushasanam/data.txt",
                       lambda i: show(f"{num(i.get('id', ''))} {i.get('sutra', '')}"),
                       lambda i: [("", i.get("sutra")), (section("अधिकारः", "Heading"), i.get("adhikaar")),
                                  (section("सिद्धान्तकौमुदी", "Siddhanta Kaumudi"), i.get("sk"))])


def _krut():
    def groups():
        return [leaf(str(index), show(f"{i.get('name', '')} — {i.get('list', '')}"),
                     detail=lambda i=i: detailOf([("", i.get("name")), (section("प्रत्ययाः", "Suffixes"), i.get("list")),
                                                           (section("विषयः", "Use"), i.get("subject"))]))
                for index, i in enumerate(records("krut/groups.txt"), start=1)]

    def pratyayas():
        prakruti = records("krut/prakruti.txt")
        result = []
        for index, item in enumerate(records("krut/pratyay.txt"), start=1):
            name = item.get("pratyay", "")
            bases = [f"{p.get('dhatu', '')} ({sidToDotted(p.get('sutra', ''))})" for p in prakruti if p.get("pratyay") == name]
            its = ", ".join(x for x in (item.get("it1"), item.get("it2"), item.get("it3")) if x)
            result.append(leaf(str(index), show(f"{name} — {item.get('drushyaroopam', '')}"),
                               detail=lambda n=name, i=item, b=bases, t=its: detailOf(
                                   [("", n), (section("दृश्यरूपम्", "Visible form"), i.get("drushyaroopam")),
                                    (section("इत्संज्ञकाः", "Marker letters"), t),
                                    (section("प्रकृतयः", "Used after"), "\n".join(b))])))
        return result

    return folder("krut", section("कृत्प्रत्ययाः", "Krit suffixes"), lambda: [
        folder("groups", section("वर्गाः", "Groups"), groups),
        folder("pratyay", section("प्रत्ययाः", "Suffixes"), pratyayas)])


def _shiksha():
    def verses(key, path, title):
        return _simpleList(key, title, path,
                           lambda i: show(f"{num(_verseNumber(i))} {oneLine(i.get('text', ''), 100)}"),
                           lambda i: [("", i.get("text")), (section("पदच्छेदः", "Words"), i.get("pc")),
                                      (section("अन्वयः", "Prose order"), i.get("anvaya")),
                                      (section("अर्थः", "Meaning"), i.get("artha")),
                                      (section("तात्पर्यम्", "Purport"), i.get("tatparya")),
                                      (section("अर्थः", "English"), i.get("ai_english")),
                                      (section("अर्थः", "Hindi"), i.get("ai_hindi"))])

    def parts():
        result = []
        for key, path, sanskrit, english in (("paniniya", "shiksha/data.txt", "पाणिनीयशिक्षा", "Paniniya Shiksha"),
                                             ("laghu", "shiksha/laghu_patha.txt", "लघुपाठः", "Shorter text"),
                                             ("vriddha", "shiksha/vriddha_patha.txt", "वृद्धपाठः", "Longer text"),
                                             ("aapishali", "shiksha/aapishali_sutra_patha.txt", "आपिशलिशिक्षा", "Apishali Shiksha")):
            if store().has(path):
                result.append(verses(key, path, section(sanskrit, english)))
        return result

    return folder("shiksha", section("शिक्षा", "Phonetics"), parts)


def _verseNumber(item):
    if "a" in item and "n" in item:
        return f"{item.get('a')}.{item.get('n')}"
    return str(item.get("id", ""))


def _mahabhashyam():
    def ahnikas():
        result = []
        files = [p for p in store().paths() if p.startswith("mahabhashyam/") and p.endswith(".txt")]
        stem = lambda p: p.rsplit("/", 1)[-1][:-4]
        for path in sorted(files, key=lambda p: (not stem(p).isdigit(), int(stem(p)) if stem(p).isdigit() else 0, p)):
            name = stem(path)            # 1.txt, 2.txt and any ahnika the website adds later
            value = store().tryLoad(path, {}) or {}
            title = f"{num(value.get('ahnika', name))} {show(value.get('ahnika_name', ''))}"
            result.append(folder(name, title, lambda p=path, n=name: [
                leaf(str(index), show(f"{num(i.get('chunk_id', index))} {i.get('adhikarana_name', '')}"),
                     detail=lambda i=i: detailOf(
                         [("", i.get("adhikarana_name")), (section("भाष्यम्", "Bhashya"), i.get("bhashya")),
                          (section("प्रदीपः", "Pradipa"), i.get("pradeep")),
                          (section("उद्द्योतः", "Uddyota"), i.get("uddyot"))]))
                for index, i in enumerate(records(p), start=1)]))
        return result
    return folder("mahabhashyam", section("महाभाष्यम्", "Mahabhashya"), ahnikas)


def _paribhasha():
    return _simpleList("paribhashendushekhar", section("परिभाषेन्दुशेखरः", "Paribhashendushekhara"),
                       "paribhashendushekhar/data.txt",
                       lambda i: show(f"{num(i.get('num', ''))} {i.get('paribhasha', '')}"),
                       lambda i: [(section("अवतरणम्", "Introduction"), i.get("prelude")), ("", i.get("paribhasha")),
                                  (section("व्याख्या", "Explanation"), i.get("text"))])


def _bhushanasara():
    return _simpleList("bhushanasara", section("वैयाकरणभूषणसारः", "Vaiyakarana Bhushanasara"), "bhushanasara/data.txt",
                       lambda i: show(f"{num(i.get('num', ''))} {i.get('section', '')}: {oneLine(i.get('kaarika', ''), 90)}"),
                       lambda i: [(section("प्रकरणम्", "Chapter"), i.get("section")),
                                  (section("अवतरणम्", "Introduction"), i.get("prelude")),
                                  (section("कारिका", "Karika"), i.get("kaarika")),
                                  (section("व्याख्या", "Explanation"), i.get("vyakhyaa"))])


def _manjoosha():
    return _simpleList("paramalaghumanjoosha", section("परमलघुमञ्जूषा", "Paramalaghumanjusha"),
                       "paramalaghumanjoosha/data.txt",
                       lambda i: show(f"{num(i.get('chapter', ''))} {i.get('name', '')}"),
                       lambda i: [("", i.get("name")), ("", i.get("text"))])


def _tarkasangraha():
    return _simpleList("tarkasangraha", section("तर्कसङ्ग्रहः", "Tarkasangraha"), "tarkasangraha/data.txt",
                       lambda i: show(f"{num(i.get('id', ''))} {i.get('topic', '')}"),
                       lambda i: [(section("विभागः", "Part"), i.get("category")), ("", i.get("topic")),
                                  ("", i.get("text")), (section("टीका", "Commentary"), i.get("teeka"))])


def _vakyaCommentary(path, item, place):
    data = mapping(path)
    kanda, ident = str(item.get("kanda", "")), str(item.get("id", ""))
    for key in (f"{kanda}.{item.get('samuddesh')}.{place}", f"{kanda}.{item.get('samuddesh')}.{ident}", f"{kanda}.{ident}"):
        if key in data:
            return data[key]
    return ""


def _vakyapadeeyam():
    def kandas():
        verses = records("vakyapadeeyam/data.txt")
        places, counter = [], {}
        for item in verses:
            group = (item.get("kanda"), item.get("samuddesh"))
            counter[group] = counter.get(group, 0) + 1
            places.append(counter[group])
        groups = {}
        for index, (item, place) in enumerate(zip(verses, places), start=1):
            groups.setdefault(str(item.get("kanda", "")), []).append((index, item, place))
        return [folder(k, f"{_('Kanda')} {num(k)}", lambda items=items, k=k: [
            leaf(str(index), show(f"{num(item.get('id', ''))} {oneLine(item.get('text', ''), 100)}"),
                 detail=lambda i=item, pl=place: detailOf(
                     [("", i.get("text")), (section("अर्थः", "Meaning"), i.get("artha")),
                      (section("स्वोपज्ञवृत्तिः", "Author's commentary"), _vakyaCommentary("vakyapadeeyam/swopajna.txt", i, pl)),
                      (section("अम्बाकर्त्री", "Ambakartri"), _vakyaCommentary("vakyapadeeyam/ambakartri.txt", i, pl))]))
            for index, item, place in items]) for k, items in groups.items()]
    return folder("vakyapadeeyam", section("वाक्यपदीयम्", "Vakyapadiya"), kandas)


def _ska():
    return _simpleList("ska", section("सरस्वतीकण्ठाभरणम्", "Sarasvatikanthabharana"), "ska/data.txt",
                       lambda i: show(f"{num(str(i.get('p', '')) + '.' + str(i.get('n', '')))} {i.get('s', '')}"),
                       lambda i: [("", i.get("s")), (section("सङ्ख्या", "Number"),
                                                     f"{i.get('a', '')}.{i.get('p', '')}.{i.get('n', '')}")],
                       groupBy=lambda i: i.get("a", ""), groupTitle=lambda g: f"{_('Adhyaya')} {num(g)}")


# ----- dictionaries that are read like books -----

def _verseKosha(key, title, path):
    def wordsOf(item):
        lines = []
        for word in item.get("words") or []:
            if isinstance(word, dict):
                from .lookup import lingaName
                linga = lingaName(word.get("linga"))
                meaning = str(word.get("artha") or "").replace("_", " ")
                line = f"{word.get('word', '')}{f' ({linga})' if linga else ''} {meaning}".strip()
                synonyms = ", ".join(word.get("synonyms") or [])
                lines.append(f"{line}: {synonyms}" if synonyms else line)
        return "\n".join(lines)

    return _simpleList(key, title, path,
                       lambda i: show(f"{num(i.get('num', ''))} {oneLine(i.get('text', ''), 100)}"),
                       lambda i: [("", i.get("text")), (section("शब्दाः", "Words"), wordsOf(i))],
                       groupBy=lambda i: str(i.get("num", "")).split(".")[0],
                       groupTitle=lambda g: f"{_('Kanda')} {num(g)}")


def _akhyata():
    def kandas():
        value = store().tryLoad("kosha/akhyata_chandrika.json", {}) or {}
        result = []
        for kanda in value.get("data", []):
            kid = str(kanda.get("kanda_id", ""))
            result.append(folder(kid, show(kanda.get("kanda_name", kid)), lambda k=kanda, kid=kid: [
                folder(str(v.get("varga_id", "")), show(v.get("varga_name", "")), lambda v=v, kid=kid: [
                    leaf(str(s.get("num", "")), show(f"{num(s.get('num', ''))} {oneLine(s.get('text', ''), 100)}"),
                         detail=lambda s=s: detailOf([("", s.get("text")), (section("धातवः", "Verbs"), _akhyataVerbs(s))]))
                    for s in v.get("shlokas", [])])
                for v in k.get("vargas", [])]))
        return result
    return folder("akhyata", section("आख्यातचन्द्रिका", "Akhyata Chandrika"), kandas)


def _akhyataVerbs(shloka):
    lines = []
    for verb in shloka.get("verbs") or []:
        forms = ", ".join(e.get("form", "") for e in verb.get("entries", []) if isinstance(e, dict))
        lines.append(f"{verb.get('artha', '')}: {forms}")
    return "\n".join(lines)


def _upasarga():
    def items():
        value = store().tryLoad("kosha/upasargartha_chandrika.json", {}) or {}
        return [folder(str(u.get("num", "")), show(u.get("name", "")), lambda u=u: [
            leaf(str(index), show(f"{d.get('dhatu', '')} — {d.get('artha', '')}"),
                 detail=lambda d=d, u=u: detailOf(
                     [("", f"{u.get('name', '')} + {d.get('dhatu', '')}"), (section("अर्थः", "Meaning"), d.get("artha")),
                      (section("उदाहरणानि", "Examples"), "\n\n".join(d.get("examples") or []))]))
            for index, d in enumerate(u.get("data", []), start=1)]) for u in value.get("data", [])]
    return folder("upasarga", section("उपसर्गार्थचन्द्रिका", "Upasargartha Chandrika"), items)


def _kosha():
    def books():
        result = []
        if store().has("kosha/amara.json"):
            result.append(_verseKosha("amara", section("अमरकोशः", "Amarakosha"), "kosha/amara.json"))
        if store().has("kosha/halayudha.json"):
            result.append(_verseKosha("halayudha", section("हलायुधकोशः", "Halayudha kosha"), "kosha/halayudha.json"))
        if store().has("kosha/yaadavakosha.json"):
            result.append(_verseKosha("vaijayanti", section("वैजयन्ती", "Vaijayanti of Yadavaprakasha"),
                                      "kosha/yaadavakosha.json"))
        from .lookup import bookFiles         # a book of verses the website adds later
        for name, path, title in bookFiles():
            result.append(_verseKosha(name, show(title), path))
        if store().has("kosha/akhyata_chandrika.json"):
            result.append(_akhyata())
        if store().has("kosha/upasargartha_chandrika.json"):
            result.append(_upasarga())
        return result
    return folder("kosha", section("कोशाः", "Dictionaries"), books,
                  detail=lambda: section("कोशाः", "Dictionaries") + "\n" +
                  _("To look up a word in all the dictionaries, press Ctrl+K."))


# ----- your bookmarks, notes and search results -----

def _bookmarks():
    def items():
        return [Node(str(index), b.get("title", b.get("path", "")), target=b.get("path"), kind="bookmark",
                     detail=lambda b=b: f"{b.get('title', '')}\n{_('Added')}: {b.get('added', '')}")
                for index, b in enumerate(appstate.userdata.bookmarks(), start=1)]
    return Node("bookmarks", section("स्मृतिचिह्नानि", "Bookmarks"), children=items,
                detail=lambda: _("Your bookmarks. Ctrl+B adds or removes one."))


def _notes():
    def items():
        return [Node(str(index), f"{n.get('title', '')}: {oneLine(n.get('text', ''), 80)}", target=n.get("path"),
                     kind="note", detail=lambda n=n: f"{n.get('title', '')}\n{n.get('changed', '')}\n\n{n.get('text', '')}")
                for index, n in enumerate(appstate.userdata.notes(), start=1)]
    return Node("notes", section("टिप्पण्यः", "Notes"), children=items,
                detail=lambda: _("Your study notes. Ctrl+N writes a note on the selected item."))


def _results():
    return Node("results", lambda: section("अन्वेषणफलानि", "Search results") + (f": {resultsTitle}" if resultsTitle else ""),
                children=lambda: [Node(str(index), title, target=path, kind="result")
                                  for index, (title, path) in enumerate(results, start=1)],
                detail=lambda: _("{n} found.").format(n=len(results)))


def _sutraBooks(name):
    def make():
        from . import sutrabooks          # here, not at the top: sutrabooks reads this module
        return getattr(sutrabooks, name)()
    return make


# Home, in the order of the menu of ashtadhyayi.com: Paniniya texts, dictionaries, commentaries,
# tools, then the other books. (data file that must be there, maker of the folder)
SECTIONS = (
    ("shivasutra/data.txt", _shivasutra), ("pratyahara/data.txt", _pratyahara),
    ("sutraani/data.txt", _sutraSection), ("dhatu/data.txt", _dhatuSection), ("shabda/data2.txt", _shabdaSection),
    ("ganapath/data.txt", _ganapath), ("unaadi/data.txt", _unaadi),
    ("linganushasanam/data.txt", _linganushasanam), ("shiksha/data.txt", _shiksha), ("fit/data.txt", _fit),
    ("kosha/amara.json", _kosha),
    ("sutraani/data.txt", _sutraBooks("commentaryBooks")), ("mahabhashyam/1.txt", _mahabhashyam),
    ("sutraani/data.txt", _sutraBooks("sutraKinds")), ("sutraani/data.txt", _sutraBooks("wordIndex")),
    ("sutraani/data.txt", _sutraBooks("sutraOrders")),
    ("krut/pratyay.txt", _krut),
    ("vakyapadeeyam/data.txt", _vakyapadeeyam), ("bhushanasara/data.txt", _bhushanasara),
    ("paramalaghumanjoosha/data.txt", _manjoosha), ("paribhashendushekhar/data.txt", _paribhasha),
    ("ska/data.txt", _ska), ("tarkasangraha/data.txt", _tarkasangraha),
)


def build():
    """The top of the tree (Home)."""
    from . import lookup, newdata
    discoverCommentaries()
    lookup.refresh()

    def top():
        result = [make() for path, make in SECTIONS if store().has(path)]
        more = newdata.section_()             # texts the website added after this version
        if more is not None:
            result.append(more)
        result += [_bookmarks(), _notes()]
        if results:
            result.append(_results())
        return result
    root = Node("", _("Home"), children=top, url=SITE,
                detail=lambda: _("Ashtadhyayi Explorer: the texts of ashtadhyayi.com. Enter opens, Backspace goes up, "
                                 "F1 lists the keys."))
    return root


# ----- moving among the nodes -----

PLACES = ({key for key, *_rest in COMMENTARIES} | {"vartika", "prayoga"}
          | {key for key, *_rest in VOICES} | {key for key, *_rest in PRAKRIYAS if key} | {"summary", "oldkrut"}
          | {formKey(prefix, key) for prefix, _name in PADA_OF_FORMS for key, _lakara in LAKARA})


def neighbour(node, direction):
    """The next (+1) or previous (-1) node in reading order, inside the same section.

    An item (a sutra, a verse, a dhatu) goes to the next item at the same depth, across folders: after
    1.1.75 comes 1.2.1. A place inside an item (a commentary such as Kashika, or the lat forms of a
    dhatu) goes to the same place in the next item that has it, so a commentary can be read sutra after
    sutra."""
    if node is None or node.parent is None:
        return None
    if node.parent.parent is None:                      # a section: the next section
        siblings = node.parent.children()
        index = siblings.index(node) + direction if node in siblings else -1
        return siblings[index] if 0 <= index < len(siblings) else None
    if node.key in PLACES or node.kind == "krutform":     # a krdanta goes to the same suffix of the next dhatu
        holder = node.parent
        for _step in range(5000):
            holder = neighbour(holder, direction)
            if holder is None:
                return None
            match = holder.child(node.key) if holder.isFolder else None
            if match is not None:
                return match
        return None
    depth = len(node.ancestors())
    current = node
    while True:
        siblings = current.parent.children()
        index = next((i for i, c in enumerate(siblings) if c is current), -1) + direction
        if not 0 <= index < len(siblings):
            current = current.parent
            if current.parent is None or current.parent.parent is None:
                return None                             # never leave the section
            continue
        current = siblings[index]
        while len(current.ancestors()) < depth and current.isFolder:
            kids = current.children()
            if not kids:
                break
            current = kids[0] if direction > 0 else kids[-1]
        if len(current.ancestors()) == depth:
            return current
