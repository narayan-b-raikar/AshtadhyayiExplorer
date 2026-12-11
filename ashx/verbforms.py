# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Which dhatu a verb form comes from: पठति is पठँ, कर्तरि, लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्.

The forms are the ones ashtadhyayi.com lists for every dhatu (made with Vidyut), read backwards: for the
dhatu itself and for its causative (णिजन्त, पाठयति), desiderative (सन्नन्त, पिपठिषति) and intensive (यङन्त,
पापठ्यते, and यङ्लुगन्त, पापठीति) stems, each in the active voice (कर्तरि), the passive and impersonal
voice (कर्मणि / भावे, पठ्यते) in the ten lakaras, and as krdantas (पठितः, पठित्वा, पठितुम्). That is about
four million forms.

A form with an upasarga is tried again without it: when the two simply join (अनुभवति = अनु + भवति,
आगच्छति = आ + गच्छति), with the common sandhi of an upasarga before a vowel (उपागच्छत् = उप + अगच्छत्,
उपैति = उप + एति, अभ्यगच्छत् = अभि + अगच्छत्, अध्येति = अधि + एति, अन्वभवत् = अनु + अभवत्) and with सम्, निस्, दुस्
written सं, सङ्, निष्, दुश् and so on. Other sandhi (सन्दधाति, उच्चरति) is not undone. The forms with ल्यप्
(प्रभूय) are in the data with प्र.

The index of four million forms would not fit in memory as words, so it keeps a 37-bit hash of each
form with where it is (file, dhatu, table, cell) in one sorted array of 64-bit numbers, about 30 MB.
It is made once from the data files (about half a minute) and kept in verbindex.bin in the data folder
until the data changes.
"""

import hashlib
import json
import threading
from array import array
from bisect import bisect_left

from . import appstate, sections
from .search import needleOf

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
_index = None           # the loaded _Index
_building = None        # the thread that makes it
INDEX_FILE = "verbindex.bin"
INDEX_VERSION = 2
SUMMARY_KRUT = ("क्त", "क्तवतु", "शतृ", "शानच्", "क्त्वा", "ल्यप्", "तुमुन्")


def files():
    """[(path, prakriya, voice)] of the form files on this computer."""
    found = []
    for prakriya, *_rest in sections.PRAKRIYAS:
        for voice, *_more in sections.VOICES:
            path = sections.formsFile(prakriya, voice)
            if sections.store().has(path):
                found.append((path, prakriya, voice))
    if sections.store().has(sections.OLD_KRUT_FILE):
        found.append((sections.OLD_KRUT_FILE, "", "oldkrut"))
    return found


def normal(text):
    """The form as the data writes it: in Devanagari, with an anusvara before a stop as a nasal."""
    text = needleOf(text).replace(" ", "")
    result = []
    for index, letter in enumerate(text):
        following = text[index + 1] if index + 1 < len(text) else ""
        result.append(_NASAL[following] if letter == "ं" and following in _NASAL else letter)
    return "".join(result)


def _hash(form):
    """37 bits of the form's hash, the same in every run."""
    return int.from_bytes(hashlib.blake2b(form.encode("utf-8"), digest_size=8).digest(), "little") >> 27


# where a form is, packed in 27 bits: file 4, dhatu 12, table or suffix 7, cell 4
def _pack(fileIndex, base, key, cell):
    return (((fileIndex << 12 | base) << 7 | key) << 4) | cell


def _unpack(ref):
    return ref >> 23 & 0xF, ref >> 11 & 0xFFF, ref >> 4 & 0x7F, ref & 0xF


class _Index:
    def __init__(self, signature, fileList, bases, keys, presence, entries, summary=None):
        self.summary = summary or {}    # {baseindex: {"prakriya|voice": "भवति"}}
        self.signature = signature
        self.files = fileList           # [[path, prakriya, voice]]
        self.bases = bases              # [baseindex]
        self.keys = keys                # for each file, [key]
        self.presence = presence        # {path: set of baseindex}
        self.entries = entries          # array("Q") of hash << 27 | where, sorted

    def find(self, form):
        """[(baseindex, prakriya, voice, key, cell)] for a normal form."""
        low = _hash(form) << 27
        found = []
        at = bisect_left(self.entries, low)
        while at < len(self.entries) and self.entries[at] < low + (1 << 27):
            fileIndex, base, key, cell = _unpack(self.entries[at] & ((1 << 27) - 1))
            path, prakriya, voice = self.files[fileIndex]
            found.append((self.bases[base], prakriya, voice, self.keys[fileIndex][key], cell))
            at += 1
        return found

    # ----- the file kept in the data folder -----

    def save(self, target):
        header = {"version": INDEX_VERSION, "signature": self.signature, "files": self.files, "bases": self.bases,
                  "keys": self.keys, "presence": {path: sorted(bases) for path, bases in self.presence.items()},
                  "summary": self.summary}
        temporary = target.with_name(target.name + ".tmp")
        with open(temporary, "wb") as out:
            out.write(json.dumps(header, ensure_ascii=False).encode("utf-8") + b"\n")
            self.entries.tofile(out)
        temporary.replace(target)

    @classmethod
    def load(cls, source, signature):
        """The saved index, or None when it is missing, damaged or made from other data."""
        try:
            with open(source, "rb") as handle:
                header = json.loads(handle.readline().decode("utf-8"))
                if header.get("version") != INDEX_VERSION or header.get("signature") != signature:
                    return None
                entries = array("Q")
                entries.frombytes(handle.read())
        except (OSError, ValueError):
            return None
        presence = {path: set(bases) for path, bases in header.get("presence", {}).items()}
        return cls(signature, header["files"], header["bases"], header["keys"], presence, entries,
                   header.get("summary"))


def _signature(fileList):
    store = sections.store()
    return [[path, store.blob(path), store.size(path)] for path, _prakriya, _voice in fileList]


_progress = [0, 0]           # files read, files to read, while the index is being made


def progress():
    """How far the making of the index is, from 0 to 1; None when it is not being made."""
    done, total = _progress
    return done / total if total and _index is None else None


def _build(fileList, signature):
    bases, baseNumbers = [], {}
    keys, presence = [], {}
    values = []
    summary = {}
    store = sections.store()
    _progress[:] = [0, len(fileList)]
    for fileIndex, (path, prakriya, voice) in enumerate(fileList):
        _progress[0] = fileIndex
        data = store.loadUncached(path)
        if isinstance(data, dict) and isinstance(data.get("data"), dict) and "name" in data:
            data = data["data"]
        fileKeys, keyNumbers = [], {}
        present = set()
        for base, tables in (data.items() if isinstance(data, dict) else []):
            if not isinstance(tables, dict) or not tables:
                continue
            if base not in baseNumbers:
                baseNumbers[base] = len(bases)
                bases.append(base)
            baseNumber = baseNumbers[base]
            present.add(base)
            line = _summaryLine(voice, tables)
            if line:
                summary.setdefault(base, {})[f"{prakriya}|{voice}"] = line
            for key, value in tables.items():
                if key not in keyNumbers:
                    keyNumbers[key] = len(fileKeys)
                    fileKeys.append(key)
                if keyNumbers[key] > 0x7F or baseNumber > 0xFFF:
                    continue                    # more than the packing holds; not in today's data
                old = path == sections.OLD_KRUT_FILE
                groups = [str(value or "")] if old else str(value or "").split(";")
                for groupIndex, group in enumerate(groups):
                    cells = group.split(",") if voice == "krut" and not old else [group]
                    if voice == "krut" and not old and not any(sections.alternatives(c) for c in cells[1:]):
                        cells = [""] * 4 + cells[:1]    # only the first: an indeclinable (भूत्वा), cell 4
                    for cellIndex, cell in enumerate(cells):
                        # tin: the cell of the table (0 to 8); krut: stem, masculine, feminine, neuter,
                        # indeclinable; the old krut file lists the words only (15: not said)
                        number = 0xF if old else cellIndex if voice == "krut" else groupIndex
                        where = _pack(fileIndex, baseNumber, keyNumbers[key], min(number, 0xF))
                        for form in sections.alternatives(cell):
                            values.append(_hash(normal(form)) << 27 | where)
        keys.append(fileKeys)
        presence[path] = present
        del data
    _progress[0] = len(fileList)
    values.sort()
    entries = array("Q", values)
    del values
    return _Index(signature, [list(f) for f in fileList], bases, keys, presence, entries, summary)


def _summaryLine(voice, tables):
    """The main forms of one file for one dhatu: the first forms of लट् (both padas), or some krdantas."""
    if voice in ("tin", "karmani"):
        firsts = []
        for prefix, _pada in sections.PADA_OF_FORMS:
            value = tables.get(sections.formKey(prefix, "lat"))
            if value:
                firsts += sections.alternatives(str(value).split(";")[0])
        return ", ".join(dict.fromkeys(firsts))
    if voice == "krut":
        words = []
        for name in SUMMARY_KRUT:
            cells = str(tables.get(name) or "").split(";")[0].split(",")
            word = (sections.alternatives(cells[1]) if len(cells) > 1 else []) or sections.alternatives(cells[0])
            if word:
                words.append(f"{name} {word[0]}")
        return ", ".join(words)
    return ""


def summary(baseindex):
    """The main forms of a dhatu, a line for each kind; None when the index is not ready."""
    current = _index
    if current is None:
        return None
    lines = current.summary.get(baseindex) or {}
    result = [_("The first form of लट् (प्रथमपुरुषः, एकवचनम्), and some krdantas.")]
    for prakriya, _part, sanskrit, _english in sections.PRAKRIYAS:
        name = "धातुः" if not prakriya else sanskrit
        for voice, _vpart, vsanskrit, _venglish in sections.VOICES:
            line = lines.get(f"{prakriya}|{voice}")
            if line:
                result.append(f"{name}, {vsanskrit}: {line}")
    if len(result) == 1:
        result.append(_("No forms of this dhatu are in the data."))
    return "\n".join(result)


def _make():
    """Load the saved index or make it, and keep it."""
    global _index
    fileList = files()
    signature = _signature(fileList)
    target = appstate.dataDir / INDEX_FILE if appstate.dataDir else None
    made = _Index.load(target, signature) if target else None
    if made is None:
        made = _build(fileList, signature)
        if target:
            try:
                made.save(target)
            except OSError:
                pass                            # kept in memory only
    with _lock:
        _index = made
    return made


def prepare():
    """Start making the index in the background (at start and after a data update)."""
    global _building
    with _lock:
        if _index is not None or (_building is not None and _building.is_alive()):
            return
        if not files():
            return
        _building = threading.Thread(target=_safeMake, name="verb forms", daemon=True)
        _building.start()


def _safeMake():
    try:
        _make()
    except Exception:                           # the index is only a help; Ctrl+D tries again
        pass


def ready():
    return _index is not None


def index():
    """The index, made now if it is not ready (waiting for the background thread when it runs)."""
    with _lock:
        if _index is not None:
            return _index
        thread = _building
    if thread is not None and thread.is_alive():
        thread.join()
        if _index is not None:
            return _index
    return _make()


def forget():
    """After a data update: make the index again."""
    global _index
    with _lock:
        _index = None


def hasForms(path, baseindex):
    """Whether a form file has forms of the dhatu; None when the index is not ready to say."""
    current = _index
    if current is None or path not in current.presence:
        return None
    return baseindex in current.presence[path]


def analyse(text):
    """The analyses of a verb form: [{"base", "prakriya", "voice", "key", "cell", "upasarga", "form"}],
    the forms without an upasarga first. Empty when the form is not in the data."""
    form = normal(text)
    if len(form) < 2:
        return []
    found = index()
    results = []

    def add(upasarga, rest, hits):
        for base, prakriya, voice, key, cell in hits:
            entry = {"base": base, "prakriya": prakriya, "voice": voice, "key": key, "cell": cell,
                     "upasarga": upasarga, "form": rest}
            if entry not in results:
                results.append(entry)

    add("", form, found.find(form))
    if not results:
        for upasarga, rest in withoutUpasarga(form):
            add(upasarga, rest, found.find(rest))
    # the older krdanta list repeats most of Vidyut's: keep only the words that only it has
    vidyut = {(r["base"], r["upasarga"], r["key"]) for r in results if r["voice"] == "krut" and not r["prakriya"]}
    results = [r for r in results if r["voice"] != "oldkrut"
               or (r["base"], r["upasarga"], r["key"].replace("ँ", "")) not in vidyut]
    order = {key: index for index, (key, *_rest) in enumerate(sections.PRAKRIYAS)}
    voices = {key: index for index, (key, *_rest) in enumerate(sections.VOICES)}
    results.sort(key=lambda r: (bool(r["upasarga"]), order.get(r["prakriya"], 9), voices.get(r["voice"], 9)))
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


def describe(analysis):
    """What the form is, in words: 'णिजन्तम्, कर्तरि प्रयोगः, लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्' or
    'कृत् क्त, पुंलिङ्गम्'."""
    parts = [next((sa for key, _p, sa, _en in sections.PRAKRIYAS if key == analysis["prakriya"]), "")
             if analysis["prakriya"] else ""]
    cell = analysis["cell"]
    if analysis["voice"] == "oldkrut":
        parts.append(f"कृत् {analysis['key']} (पूर्वसङ्ग्रहः)")
    elif analysis["voice"] == "krut":
        parts.append(f"कृत् {analysis['key']}")
        if 0 <= cell < len(sections.KRUT_CELLS):
            parts.append(sections.KRUT_CELLS[cell])
    else:
        parts.append(next((sa for key, _p, sa, _en in sections.VOICES if key == analysis["voice"]), ""))
        pada, lakara = sections.splitFormKey(analysis["key"]) or ("", analysis["key"])
        parts += [lakara, pada]
        if 0 <= cell < 9:
            parts += [sections.PURUSHA[cell // 3], sections.VACHANA[cell % 3]]
    text = ", ".join(p for p in parts if p)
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
    """The place of the forms in the Explorer: the table of that lakara, or the krdanta of that suffix."""
    parts = [sections.dhatuPath(analysis["base"])]
    if analysis["prakriya"]:
        parts.append(analysis["prakriya"])
    parts += [analysis["voice"], analysis["key"]]
    return "/".join(parts)


def formsText(analysis):
    """The table of forms (or the krdanta) that the form of an analysis is in, with its heading."""
    base, prakriya, voice, key = analysis["base"], analysis["prakriya"], analysis["voice"], analysis["key"]
    if voice == "oldkrut":
        value = sections.mapping(sections.OLD_KRUT_FILE).get(base)
        value = value.get(key) if isinstance(value, dict) else None
        heading = "कृदन्तरूपाणि, पूर्वसङ्ग्रहः"
        return f"{heading}\n{key}: {', '.join(sections.alternatives(value))}" if value else ""
    value = sections._formsOf(prakriya, voice, base).get(key)
    if not value:
        return ""
    names = [next((sa for k, _p, sa, _en in sections.PRAKRIYAS if k == prakriya), "")] if prakriya else []
    names.append(next((sa for k, _p, sa, _en in sections.VOICES if k == voice), ""))
    if voice == "krut":
        return ", ".join(names) + "\n" + sections._krutDetail(key, value)
    pada, lakara = sections.splitFormKey(key) or ("", key)
    names.append(f"{lakara} {pada}")
    return ", ".join(n for n in names if n) + "\n" + sections._formsTable(value, sections.PURUSHA)
