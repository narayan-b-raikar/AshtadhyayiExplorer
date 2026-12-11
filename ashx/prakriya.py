# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The prakriya (derivation) of a verb form or a krdanta, step by step, with the sutra of each step.

The derivations are made on this computer by Vidyut (the vidyut Python package), the same grammar
engine that ashtadhyayi.com runs in the browser. It needs the website's list of dhatus with their
accents (dhatu/vidyut/vidyut_dhatupatha_*.tsv), which comes with the other texts.

The forms in the tables come from the same engine, so a form in a table can almost always be derived.
A few krdantas (स्य-शतृ, भावकर्म-शानच् and the like) need settings this version of the package does not
take; for those the program says so.
"""

import re
import threading

from . import appstate, sections
from .markup import dottedToSid

DHATUPATHA = re.compile(r"dhatu/vidyut/vidyut_dhatupatha_(\d+)\.tsv")

# lakara codes of the tables -> names of vidyut's Lakara
_LAKARAS = {"lat": "Lat", "lit": "Lit", "lut": "Lut", "lrut": "Lrt", "lot": "Lot", "lang": "Lan",
            "vidhiling": "VidhiLin", "ashirling": "AshirLin", "lung": "Lun", "lrung": "Lrn"}
_SANADI = {"nich": "Ric", "san": "san", "yang": "yaN", "yangluk": "yaNluk"}
_SOURCES = {"Ashtadhyayi": "", "Varttika": "वार्तिकम्", "Kashika": "काशिका", "Kaumudi": "सिद्धान्तकौमुदी",
            "Dhatupatha": "धातुपाठः", "Unadipatha": "उणादिसूत्रम्", "Linganushasana": "लिङ्गानुशासनम्",
            "Phit": "फिट्सूत्रम्"}


class PrakriyaError(Exception):
    """The prakriya cannot be made; the text says why, in words for the user."""


_lock = threading.Lock()
_engine = {}


def _vidyut():
    try:
        import vidyut.prakriya as prakriya
        from vidyut.lipi import Scheme, transliterate
    except ImportError as error:
        raise PrakriyaError(_("The step-by-step prakriya needs the vidyut package. Run run_from_source.cmd "
                              "again (it installs it), or install the latest version of the program.")) from error
    return prakriya, Scheme, transliterate


def dhatupathaPath():
    """The newest dhatu list with accents in the data, or None."""
    found = []
    for path in appstate.store.paths():
        match = DHATUPATHA.fullmatch(path)
        if match and appstate.store.has(path):
            found.append((int(match.group(1)), path))
    return max(found)[1] if found else None


def available():
    """None when prakriyas can be made, otherwise the reason in words."""
    try:
        _vidyut()
    except PrakriyaError as error:
        return str(error)
    if dhatupathaPath() is None:
        return _("The step-by-step prakriya needs the list of dhatus with their accents from ashtadhyayi.com. "
                 "Use File, Check for data updates.")
    return None


def _load():
    """(vidyut module, {baseindex: Dhatu}, Vyakarana, transliterate to Devanagari, to SLP1), made once."""
    with _lock:
        path = dhatupathaPath()
        if path is None:
            raise PrakriyaError(available() or "")
        blob = appstate.store.blob(path)
        if _engine.get("blob") == blob:
            return _engine["value"]
        prakriya, Scheme, transliterate = _vidyut()
        folder = appstate.dataDir / "vidyut"          # vidyut reads the list from a folder of its own
        folder.mkdir(parents=True, exist_ok=True)
        raw = appstate.store.raw(path)
        target = folder / "dhatupatha.tsv"
        if not target.is_file() or target.read_bytes() != raw:
            temp = folder / "dhatupatha.tsv.tmp"
            temp.write_bytes(raw)
            temp.replace(target)
        dhatus = {entry.code: entry.dhatu for entry in prakriya.Data(str(folder)).load_dhatu_entries()}
        value = (prakriya, dhatus, prakriya.Vyakarana(),
                 lambda text: transliterate(text, Scheme.Slp1, Scheme.Devanagari),
                 lambda text: transliterate(text, Scheme.Devanagari, Scheme.Slp1))
        _engine.update(blob=blob, value=value)
        return value


def forget():
    with _lock:
        _engine.clear()


# ----- the forms of a place in the Explorer -----

def placeOf(path):
    """(baseindex, prakriya, voice, key) of a table of forms or a krdanta: dhatu/1/01.0001/nich/tin/plat.
    None for any other place."""
    parts = path.split("/")
    if len(parts) < 5 or parts[0] != "dhatu":
        return None
    base, rest = parts[2], parts[3:]
    prakriya = rest[0] if rest[0] in _SANADI else ""
    if prakriya:
        rest = rest[1:]
    if len(rest) != 2 or rest[0] not in ("tin", "karmani", "krut", "oldkrut"):
        return None
    return base, prakriya, rest[0], rest[1]


def formsOf(path):
    """The forms of the place for choosing one: [(label, form, cell)]. cell is the number of the cell in the
    table (0 to 8 for a verb table: purusha by vachana; 0 to 4 for a krdanta: stem, three genders, avyaya)."""
    place = placeOf(path)
    if place is None:
        return []
    base, prakriya, voice, key = place
    if voice == "oldkrut":
        value = sections.mapping(sections.OLD_KRUT_FILE).get(base) or {}
        return [(form, form, -1) for form in sections.alternatives(value.get(key) if isinstance(value, dict) else "")]
    file = sections.formsFile(prakriya, voice)
    forms = sections.mapping(file).get(base) if appstate.store.has(file) else None
    value = forms.get(key) if isinstance(forms, dict) else None
    if not value:
        return []
    result = []
    if voice == "krut":
        for group in str(value).split(";"):
            cells = group.split(",")
            onlyStem = not any(sections.alternatives(c) for c in cells[1:])
            for cell, text in enumerate(cells):
                number = 4 if onlyStem else cell
                for form in sections.alternatives(text):
                    result.append((f"{form} ({sections.KRUT_CELLS[number]})", form, number))
        return _unique(result)
    for cell, text in enumerate(str(value).split(";")[:9]):
        purusha, vachana = sections.PURUSHA[cell // 3], sections.VACHANA[cell % 3]
        for form in sections.alternatives(text):
            result.append((f"{form} ({purusha}, {vachana})", form, cell))
    return _unique(result)


def _unique(items):
    seen, result = set(), []
    for item in items:
        if item[1:] not in seen:
            seen.add(item[1:])
            result.append(item)
    return result


# ----- deriving -----

def clean(text):
    return re.sub(r"[॒॑ँ‌‍\s]", "", text or "")


def derive(path, form, cell):
    """The prakriyas of one form: [(text, [(sutra number, source name, result)])]. The ones that give the
    form come first; when none gives it (a different spelling), all are given. Raises PrakriyaError."""
    place = placeOf(path)
    if place is None:
        raise PrakriyaError(_("Select a table of verb forms or a krdanta first."))
    base, prakriya, voice, key = place
    vidyut, dhatus, grammar, toDevanagari, toSlp1 = _load()
    dhatu = dhatus.get(base)
    if dhatu is None:
        raise PrakriyaError(_("The grammar engine does not have the dhatu {base}, so its prakriya cannot be "
                              "shown.").format(base=base))
    if prakriya:
        dhatu = dhatu.with_sanadi([getattr(vidyut.Sanadi, _SANADI[prakriya])])
    if voice in ("tin", "karmani"):
        padas = [_tinanta(vidyut, dhatu, voice, key, cell)]
    else:
        padas = _krdanta(vidyut, dhatu, key, cell, toSlp1)
    results = []
    for pada in padas:
        for item in grammar.derive(pada):
            text = toDevanagari(item.text)
            steps = []
            for step in item.history:
                line = (step.code, _sourceName(step.source),
                        " + ".join(toDevanagari(part) for part in step.result if part))
                if not steps or steps[-1] != line:      # the engine sometimes logs a rule twice in a row
                    steps.append(line)
            results.append((text, steps))
    if not results:
        raise PrakriyaError(_("The grammar engine made no prakriya for {form}.").format(form=form))
    wanted = clean(form)
    matching = [r for r in results if clean(r[0]) == wanted]
    if matching:
        return matching
    return results


def _tinanta(vidyut, dhatu, voice, key, cell):
    code, lakara = key[:1], key[1:]
    if code not in ("p", "a") or lakara not in _LAKARAS or not 0 <= cell < 9:
        raise PrakriyaError(_("This is not a table of verb forms."))
    karmani = voice == "karmani"
    return vidyut.Pada.Tinanta(
        dhatu=dhatu,
        prayoga=vidyut.Prayoga.Karmani if karmani else vidyut.Prayoga.Kartari,
        lakara=getattr(vidyut.Lakara, _LAKARAS[lakara]),
        purusha=(vidyut.Purusha.Prathama, vidyut.Purusha.Madhyama, vidyut.Purusha.Uttama)[cell // 3],
        vacana=(vidyut.Vacana.Eka, vidyut.Vacana.Dvi, vidyut.Vacana.Bahu)[cell % 3],
        dhatu_pada=None if karmani else (vidyut.DhatuPada.Parasmaipada if code == "p"
                                          else vidyut.DhatuPada.Atmanepada))


def _krdanta(vidyut, dhatu, key, cell, toSlp1):
    """The padas to derive for a krdanta: the stem, a gender (prathama ekavachana) or the avyaya. For the
    older list (cell -1) all of them, and the form picks the right one."""
    name = toSlp1(key.replace("ँ", "").strip())
    if "-" in name:
        raise PrakriyaError(_("The prakriya of {key} (with स्य, or in the passive) is not in this version of the "
                              "grammar engine. The prakriya of शतृ, शानच् and the other krdantas is.").format(key=key))
    if name == "lyap":                  # ल्यप् is क्त्वा after an upasarga; the tables show it with प्र
        dhatu, name = dhatu.with_prefixes(["pra"]), "ktvA"
    krt = getattr(vidyut.Krt, name, None) or getattr(vidyut.Krt, name + "_", None)
    if krt is None:
        raise PrakriyaError(_("The grammar engine does not know the krit suffix {key}.").format(key=key))
    stem = vidyut.Pratipadika.krdanta(dhatu, krt)
    genders = (vidyut.Linga.Pum, vidyut.Linga.Stri, vidyut.Linga.Napumsaka)

    def subanta(linga):
        return vidyut.Pada.Subanta(stem, linga, vidyut.Vibhakti.Prathama, vidyut.Vacana.Eka)

    if cell == 0:
        return [stem]
    if 1 <= cell <= 3:
        return [subanta(genders[cell - 1])]
    if cell == 4:
        return [vidyut.Pada.make_avyaya(stem)]
    return [stem] + [subanta(linga) for linga in genders] + [vidyut.Pada.make_avyaya(stem)]


def _sourceName(source):
    name = getattr(source, "name", None) or str(source).rsplit(".", 1)[-1]
    return _SOURCES.get(name, str(source))


# ----- showing -----

def sutraOf(code, source):
    """(label, path in the Explorer or None) of the rule of a step: '३.२.१२३ वर्तमाने लट्'."""
    if source:
        return f"{source} {appstate.num(code)}", None
    sid = dottedToSid(code)
    item = sections.sutraIndex().get(sid) if sid else None
    if item is None:
        return appstate.num(code), None
    return f"{appstate.num(code)} {appstate.show(item.get('s', ''))}", sections.sutraPath(sid)


def lines(results):
    """The lines of the prakriyas for the list: [(line, sutra path or None)]. Each step reads
    'भू + लँट् — ३.२.१२३ वर्तमाने लट्', so the form comes first and the rule after it."""
    result = []
    for number, (text, steps) in enumerate(results, start=1):
        if len(results) > 1:
            result.append((_("Prakriya {n} of {count}: {form}").format(
                n=appstate.num(number), count=appstate.num(len(results)), form=appstate.show(text)), None))
        for code, source, form in steps:
            label, path = sutraOf(code, source)
            result.append((f"{appstate.show(form)} — {label}", path))
        result.append((_("Final form: {form}").format(form=appstate.show(text)), None))
    return result
