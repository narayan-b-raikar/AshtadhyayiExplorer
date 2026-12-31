# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The website's text markup turned into plain text for reading, plus the sutra references in it.

Markup used in the data: <<sutra text>> [[1.1.51]] for a sutra reference (the number is sometimes in
Devanagari digits), <!vartika!>, <{SK138}> (a Siddhanta Kaumudi number), `quote`, and tags such as
<title>, <b>, <i>, <qt>, <w>, <pr>, <list>, <li>, <hl>, <v>, <x>, <y>, <lightnl>, <karika>, <br>.
"""

import html
import re

_DEV_DIGITS = {0x0966 + i: str(i) for i in range(10)}
_NUM = r"[\d०-९]+\.[\d०-९]+\.[\d०-९]+"
_REF = re.compile(r"<<(.*?)>>\s*\[\[(" + _NUM + r")\]\]", re.S)
_REF_AFTER = re.compile(r"\[\[(" + _NUM + r")\]\]\s*<<(.*?)>>", re.S)
_ID = re.compile(r"\[\[(" + _NUM + r")\]\]")
_QUOTE = re.compile(r"<<(.*?)>>", re.S)
_VARTIKA = re.compile(r"<!(.*?)!>", re.S)
_SK = re.compile(r"<\{(?:SK)?(\d+)\}>")
_TITLE = re.compile(r"<(title|lightnl)>(.*?)</\1>", re.S)
_LINE_TAGS = re.compile(r"</?(pr|list|listsp|p|div|ex|nex|note|karika|v)>", re.I)
_ITEM = re.compile(r"<li>", re.I)
_TAG = re.compile(r"</?[a-zA-Z][^<>]{0,300}>")
_BLANKS = re.compile(r"\n[ \t]*\n(\s*\n)+")


def _western(number):
    return number.translate(_DEV_DIGITS)


def sidToDotted(sid):
    """11001 -> 1.1.1 (adhyaya, pada, three-digit sutra number)."""
    sid = str(sid).strip()
    if "." in sid:
        return sid
    if len(sid) < 5 or not sid.isdigit():
        return sid
    return f"{int(sid[0])}.{int(sid[1])}.{int(sid[2:])}"


def dottedToSid(dotted):
    """1.1.1 -> 11001, or None when it is not a sutra number."""
    parts = re.split(r"[.\s/,-]+", _western(str(dotted).strip()))
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return None
    a, p, n = (int(x) for x in parts)
    if not (1 <= a <= 8 and 1 <= p <= 4 and 1 <= n <= 999):
        return None
    return f"{a}{p}{n:03d}"


def refs(text):
    """The sutras referred to in a text, in order, each once: [(label, dotted number)]."""
    seen, result = set(), []
    if not text or not isinstance(text, str):
        return result
    found = []
    for match in _REF.finditer(text):
        found.append((match.start(), plain(match.group(1)).strip(), _western(match.group(2))))
    for match in _ID.finditer(text):
        found.append((match.start(), "", _western(match.group(1))))
    for _pos, label, number in sorted(found, key=lambda f: (f[0], f[1] == "")):
        if number not in seen and dottedToSid(number):
            seen.add(number)
            result.append((label, number))
    return result


def plain(text):
    """Readable plain text: references become "text (1.2.3)", headings get their own line."""
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)
    text = text.replace("\\n", "\n").replace("\r\n", "\n")
    text = _REF.sub(lambda m: f"{m.group(1).strip()} ({_western(m.group(2))})", text)
    text = _ID.sub(lambda m: f"({_western(m.group(1))})", text)
    text = _QUOTE.sub(lambda m: m.group(1).strip(), text)
    text = _VARTIKA.sub(lambda m: "“" + m.group(1).strip() + "”", text)
    text = _SK.sub(lambda m: f"(SK {m.group(1)})", text)
    text = _TITLE.sub(lambda m: "\n\n" + m.group(2).strip() + "\n", text)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = _ITEM.sub("\n- ", text)
    text = _LINE_TAGS.sub("\n", text)
    text = _TAG.sub("", text)
    text = text.replace("`", "'").replace("{{", "").replace("}}", "")
    text = html.unescape(text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = _BLANKS.sub("\n\n", text)
    return "\n".join(line.strip() for line in text.strip().split("\n"))


def fieldText(value):
    """The value of a field as plain text; "" for one that says nothing."""
    if isinstance(value, (list, tuple)):
        value = ", ".join(str(v) for v in value if v)
    value = plain(value) if isinstance(value, str) else ("" if value is None else str(value))
    return "" if value in ("-", "0") else value


def joinFields(pairs):
    """'label: value' lines for the fields that have a value; long values get their own paragraph."""
    lines = []
    for label, value in pairs:
        value = fieldText(value)
        if not value:
            continue
        if not label:
            lines.append(value)
        elif "\n" in value or len(value) > 120:
            lines.append(f"{label}:\n{value}")
        else:
            lines.append(f"{label}: {value}")
    return "\n\n".join(lines)


def oneLine(text, limit=150):
    """The first part of a text on one line, for list entries."""
    text = " ".join(plain(text).split())
    return text if len(text) <= limit else text[:limit].rstrip() + "…"
