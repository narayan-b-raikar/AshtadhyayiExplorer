# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Texts of ashtadhyayi.com that the program has no special folder for.

When the website adds a new text (a new folder or file in github.com/ashtadhyayi-com/data), File,
Check for data updates downloads it like any other, and it is shown here at once: a list becomes
items, a table of keys becomes items by key, and every field of an item is shown in its details.
A new commentary on the sutras (a file in sutraani that is keyed by sutra numbers) is not shown here
but joins the commentaries of every sutra.
"""

from . import appstate
from .markup import joinFields, oneLine, plain
from .nodes import folder, leaf
from .sections import num, section, show

# the files the program has its own folders for; everything else in the data is shown here
USED = {
    "shivasutra/data.txt", "pratyahara/data.txt", "dhatu/data.txt", "dhatu/dhatuprayogas.txt",
    "dhatu/dhatuforms_krut.txt", "shabda/data2.txt", "shabda/shabda_meanings.txt", "shabda/shabdaprakriya.txt",
    "krut/groups.txt",
    "krut/prakruti.txt", "krut/pratyay.txt", "ganapath/data.txt", "unaadi/data.txt", "fit/data.txt",
    "linganushasanam/data.txt", "shiksha/data.txt", "shiksha/laghu_patha.txt", "shiksha/vriddha_patha.txt",
    "shiksha/aapishali_sutra_patha.txt", "paribhashendushekhar/data.txt", "bhushanasara/data.txt",
    "paramalaghumanjoosha/data.txt", "tarkasangraha/data.txt", "vakyapadeeyam/data.txt",
    "vakyapadeeyam/swopajna.txt", "vakyapadeeyam/ambakartri.txt", "ska/data.txt",
}
USED_PREFIXES = ("sutraani/", "kosha/", "mahabhashyam/", "dhatu/dhatuforms_", "dhatu/vidyut/")

# names of the fields, for the details (others are shown with the name they have in the data)
FIELD_NAMES = {
    "text": ("पाठः", "Text"), "artha": ("अर्थः", "Meaning"), "name": ("नाम", "Name"), "sutra": ("सूत्रम्", "Sutra"),
    "s": ("सूत्रम्", "Sutra"), "sk": ("सिद्धान्तकौमुदी", "Siddhanta Kaumudi"), "num": ("सङ्ख्या", "Number"),
    "id": ("सङ्ख्या", "Number"), "word": ("शब्दः", "Word"), "words": ("शब्दाः", "Words"),
    "vyakhya": ("व्याख्या", "Explanation"), "vyakhyaa": ("व्याख्या", "Explanation"), "teeka": ("टीका", "Commentary"),
    "kaarika": ("कारिका", "Karika"), "prelude": ("अवतरणम्", "Introduction"), "pc": ("पदच्छेदः", "Words"),
    "anvaya": ("अन्वयः", "Prose order"), "title": ("शीर्षकम्", "Title"), "form": ("रूपम्", "Form"),
}
_TITLE_FIELDS = ("name", "title", "sutra", "s", "word", "form", "paribhasha", "kaarika", "topic", "text")
_NUMBER_FIELDS = ("num", "id", "i", "ind", "n", "chunk_id")
_PAGE = 500


def unused():
    """The data files on this computer that no other folder shows: {folder: [path]}."""
    groups = {}
    for path in appstate.store.paths():
        if not path.endswith((".txt", ".json")) or path in USED or path.startswith(USED_PREFIXES):
            continue
        groups.setdefault(path.split("/", 1)[0], []).append(path)
    return groups


def _fieldName(key):
    names = FIELD_NAMES.get(key)
    return section(*names) if names else key


def _detail(value):
    if isinstance(value, dict):
        pairs = []
        for key, field in value.items():
            if isinstance(field, (dict, list)):
                field = "\n".join(_line(x) for x in (field.values() if isinstance(field, dict) else field))
            pairs.append((_fieldName(key), field))
        return show(joinFields(pairs))
    if isinstance(value, list):
        return show("\n".join(_line(x) for x in value))
    return show(plain(value))


def _line(value):
    if isinstance(value, dict):
        return " — ".join(oneLine(v, 120) for v in value.values() if isinstance(v, (str, int)) and str(v).strip())
    return oneLine(value, 300)


def _title(index, value):
    if isinstance(value, dict):
        number = next((str(value[k]) for k in _NUMBER_FIELDS if value.get(k) not in (None, "")), "")
        words = next((oneLine(value[k], 100) for k in _TITLE_FIELDS if isinstance(value.get(k), str) and value[k].strip()), "")
        if not words:
            words = next((oneLine(v, 100) for v in value.values() if isinstance(v, str) and v.strip()), "")
        return show(f"{num(number or index)} {words}".strip())
    return show(f"{num(index)} {oneLine(value, 100)}")


def _hasInside(value):
    """A record with lists of records inside (chapters with verses) is a folder."""
    return isinstance(value, dict) and any(isinstance(v, list) and v and isinstance(v[0], dict) for v in value.values())


def _node(key, title, value):
    if isinstance(value, list) and value and isinstance(value[0], (dict, list)) or _hasInside(value) \
            or isinstance(value, dict) and len(value) > 40:
        return folder(key, title, lambda v=value: _items(v), detail=lambda v=value: _summary(v))
    return leaf(key, title, detail=lambda v=value: _detail(v))


def _summary(value):
    if isinstance(value, dict):
        return _detail({k: v for k, v in value.items() if not isinstance(v, (list, dict))})
    return _("{n} items").format(n=num(len(value)))


def _items(value):
    if isinstance(value, dict) and _hasInside(value):
        result = [leaf("about", section("विवरणम्", "About"), detail=lambda v=value: _summary(v))]
        for key, field in value.items():
            if isinstance(field, list):
                result.append(folder(str(key), f"{_fieldName(key)} ({num(len(field))})", lambda f=field: _items(f)))
        return result
    if isinstance(value, dict):
        pairs = list(value.items())
        make = lambda part: [_node(str(k), show(f"{k}: {oneLine(v, 100) if isinstance(v, str) else ''}".rstrip(": ")), v)
                             for k, v in part]
    else:
        pairs = list(enumerate(value, start=1))
        make = lambda part: [_node(str(k), _title(k, v), v) for k, v in part]
    if len(pairs) <= _PAGE:
        return make(pairs)
    return [folder(f"p{start}", f"{num(start + 1)} - {num(min(start + _PAGE, len(pairs)))}",
                   lambda part=pairs[start:start + _PAGE]: make(part))
            for start in range(0, len(pairs), _PAGE)]


def _fileNode(path):
    def children():
        value = appstate.store.tryLoad(path, None)
        if isinstance(value, dict) and "data" in value:
            about = {k: v for k, v in value.items() if k != "data"}
            items = _items(value["data"]) if isinstance(value["data"], (list, dict)) else []
            return ([leaf("about", section("विवरणम्", "About"), detail=lambda a=about: _detail(a))] if about else []) + items
        return _items(value) if isinstance(value, (list, dict)) else [leaf("text", path, detail=lambda: _detail(value))]
    name = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    value = appstate.store.tryLoad(path, None)
    title = value.get("name") if isinstance(value, dict) and isinstance(value.get("name"), str) else ""
    return folder(name, show(f"{title} ({path})" if title else path), children,
                  detail=lambda: _("A text of ashtadhyayi.com that this version of the program has no special "
                                   "folder for ({path}). Enter opens it.").format(path=path))


def section_():
    """The folder of these texts, or None when every text has its own folder."""
    groups = unused()
    if not groups:
        return None

    def folders():
        result = []
        for name, paths in sorted(groups.items()):
            if len(paths) == 1:
                node = _fileNode(paths[0])
                node.key = name
                result.append(node)
            else:
                result.append(folder(name, name.replace("_", " "), lambda p=paths: [_fileNode(x) for x in sorted(p)]))
        return result
    return folder("newdata", section("अन्ये दत्तांशाः", "More texts of the website"), folders,
                  detail=lambda: _("Texts of ashtadhyayi.com that came with a data update and have no folder of "
                                   "their own in this version of the program yet: {names}.").format(
                                       names=", ".join(sorted(groups))))
