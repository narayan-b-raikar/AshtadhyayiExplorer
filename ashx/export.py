# License: GNU General Public License v3 (GPL-3.0)

"""Writing texts into a Word document or a PDF. This module is the same in Ashtadhyayi Explorer and Tarkakosha Explorer.

Word (.docx) is for screen readers: the texts, chapters, passages and commentaries are real headings (H in NVDA, and the
navigation pane of Word), and nothing is marked as a spelling mistake. It is written here, without Word on the computer.

PDF is for reading with the eyes and for printing: a list of contents with links, page numbers, and headings that stay with
their text. The letters of the Indian scripts are shaped and joined by Microsoft Edge (or Chrome), which is a part of
Windows: it works without a window, with a profile of its own in the data folder that is removed at the end.

What comes in is a list of blocks, made by exporting.py from the texts of the program:
    ("text", title, [lines])                a text begins: its name, and what to say about it
    ("chapter", level, title)               a chapter; level 1 is directly under the text
    ("item", level, title, label, parts)    a passage: title is its line in the list, label its name or number alone;
                                            parts: [(name, text, main)], main is the text itself, not a commentary
"""

import datetime
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SHORT = 160                  # a part of one line up to this length stands beside its name, without a heading
LANGUAGES = {"devanagari": "sa-IN", "kannada": "kn-IN", "telugu": "te-IN", "malayalam": "ml-IN", "tamil": "ta-IN",
             "gujarati": "gu-IN", "bengali": "bn-IN", "gurmukhi": "pa-IN", "oriya": "or-IN", "iast": "sa-Latn"}
_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


class Cancelled(Exception):
    """The person stopped it."""


class NoBrowser(OSError):
    """There is no Edge or Chrome to make a PDF with."""


def clean(text):
    return _BAD.sub("", str(text or "")).replace("\r\n", "\n").replace("\r", "\n").strip()


def shortTitle(title):
    """The name of a text without its English name in brackets."""
    return re.sub(r" \([\x20-\x7e]*\)$", "", title)


def _same(text):
    return re.sub(r"[\s।॥|.,…–—-]+", "", text)


def layout(blocks):
    """The blocks as pieces to write: ("title", text, lines), ("h", level, text), ("p", text), ("named", name, text)."""
    several = False
    for block in blocks:
        kind = block[0]
        if kind == "text":
            yield "title", clean(block[1]), [clean(line) for line in block[2] if clean(line)]
        elif kind == "chapter":
            yield "h", block[1] + 1, clean(block[2])
        else:
            _kind, level, title, label, parts = block
            title, label = " ".join(clean(title).split()), " ".join(clean(label).split())
            parts = [(clean(name), clean(text), main) for name, text, main in parts]
            parts = [p for p in parts if p[1]]
            if not parts:
                continue
            several = several or len({name for name, _text, _main in parts}) > 1
            mains = [p for p in parts if p[2]]
            others = [p for p in parts if not p[2]]
            whole = mains and all(_same(p[1]) in _same(title) for p in mains)
            if whole and not others:                # a list of sutras: a line for each
                yield "p", title
                continue
            yield "h", level + 1, title if whole or not mains else label
            if not whole:
                for _name, text, _main in mains:
                    yield "p", text
            for name, text, _main in others:
                if not name or not several and not mains:
                    yield "p", text                 # one commentary alone: its name is said at the beginning
                elif "\n" not in text and len(text) <= SHORT:
                    yield "named", name, text
                else:
                    yield "h", level + 2, name
                    yield "p", text


def paragraphs(text):
    return [p.strip("\n") for p in re.split(r"\n\s*\n", text) if p.strip()]


# ----- Word -----

_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def _styles(language, font, size):
    half = int(size * 2)
    made = [_HEAD, f'<w:styles {_W}><w:docDefaults><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="{font}"/><w:noProof/>'
            f'<w:sz w:val="{half}"/><w:szCs w:val="{half}"/><w:lang w:val="en-IN" w:eastAsia="en-IN" w:bidi="{language}"/>'
            '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr>'
            '</w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/>'
            f'<w:next w:val="Normal"/><w:qFormat/><w:rPr><w:b/><w:bCs/><w:sz w:val="{half + 20}"/>'
            f'<w:szCs w:val="{half + 20}"/></w:rPr></w:style>']
    for level in range(1, 10):
        bigger = half + max(0, 12 - 3 * level)
        made.append(f'<w:style w:type="paragraph" w:styleId="Heading{level}"><w:name w:val="heading {level}"/>'
                    '<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/>'
                    f'<w:spacing w:before="{max(120, 360 - 60 * level)}" w:after="80"/><w:outlineLvl w:val="{level - 1}"/></w:pPr>'
                    f'<w:rPr><w:b/><w:bCs/><w:sz w:val="{bigger}"/><w:szCs w:val="{bigger}"/></w:rPr></w:style>')
    made.append('</w:styles>')
    return "".join(made)


def _run(text, bold=False):
    look = "<w:rPr><w:b/><w:bCs/></w:rPr>" if bold else ""
    lines = [f'<w:t xml:space="preserve">{escape(line)}</w:t>' for line in text.split("\n")]
    return f"<w:r>{look}{'<w:br/>'.join(lines)}</w:r>"


def _paragraph(runs, style="", more=""):
    look = (f'<w:pStyle w:val="{style}"/>' if style else "") + more
    return f"<w:p>{f'<w:pPr>{look}</w:pPr>' if look else ''}{runs}</w:p>"


def writeWord(target, title, blocks, language="sa-IN", font="Nirmala UI", size=14, cancelled=None):
    """Write the blocks into a Word document. An older file of this name stays until the new one is whole."""
    target = Path(target)
    temp = target.with_name(target.name + ".tmp")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rels = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package = "http://schemas.openxmlformats.org/package/2006"
    office = "application/vnd.openxmlformats-officedocument.wordprocessingml"
    try:
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as book:
            book.writestr("[Content_Types].xml", _HEAD + f'<Types xmlns="{package}/content-types">'
                          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                          '<Default Extension="xml" ContentType="application/xml"/>'
                          f'<Override PartName="/word/document.xml" ContentType="{office}.document.main+xml"/>'
                          f'<Override PartName="/word/styles.xml" ContentType="{office}.styles+xml"/>'
                          f'<Override PartName="/word/settings.xml" ContentType="{office}.settings+xml"/>'
                          f'<Override PartName="/word/footer1.xml" ContentType="{office}.footer+xml"/>'
                          '<Override PartName="/docProps/core.xml" '
                          'ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
            book.writestr("_rels/.rels", _HEAD + f'<Relationships xmlns="{package}/relationships">'
                          f'<Relationship Id="rId1" Type="{rels}/officeDocument" Target="word/document.xml"/>'
                          f'<Relationship Id="rId2" Type="{package}/relationships/metadata/core-properties" '
                          'Target="docProps/core.xml"/></Relationships>')
            book.writestr("docProps/core.xml", _HEAD + f'<cp:coreProperties xmlns:cp="{package}/metadata/core-properties" '
                          'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
                          'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                          f'<dc:title>{escape(clean(title))}</dc:title><dc:language>{language}</dc:language>'
                          f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created></cp:coreProperties>')
            book.writestr("word/_rels/document.xml.rels", _HEAD + f'<Relationships xmlns="{package}/relationships">'
                          f'<Relationship Id="rId1" Type="{rels}/styles" Target="styles.xml"/>'
                          f'<Relationship Id="rId2" Type="{rels}/settings" Target="settings.xml"/>'
                          f'<Relationship Id="rId3" Type="{rels}/footer" Target="footer1.xml"/></Relationships>')
            book.writestr("word/styles.xml", _styles(language, font, size))
            book.writestr("word/settings.xml", _HEAD + f'<w:settings {_W}><w:hideSpellingErrors/><w:hideGrammaticalErrors/>'
                          '<w:defaultTabStop w:val="720"/><w:compat><w:compatSetting w:name="compatibilityMode" '
                          'w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
                          f'<w:themeFontLang w:val="en-IN" w:bidi="{language}"/></w:settings>')
            book.writestr("word/footer1.xml", _HEAD + f'<w:ftr {_W}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
                          '<w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>')
            with book.open("word/document.xml", "w", force_zip64=True) as stream:
                def put(text):
                    stream.write(text.encode("utf-8"))
                put(_HEAD + f'<w:document {_W} xmlns:r="{rels}"><w:body>')
                first = True
                for piece in layout(blocks):
                    if cancelled and cancelled():
                        raise Cancelled
                    if first and piece[1] != clean(title):          # several texts: the name of the document first
                        put(_paragraph(_run(clean(title)), "Title"))
                    if piece[0] == "title":
                        put(_paragraph(_run(piece[1]), "Heading1", "" if first else "<w:pageBreakBefore/>"))
                        first = False
                        for line in piece[2]:
                            put(_paragraph(_run(line)))
                    elif piece[0] == "h":
                        put(_paragraph(_run(piece[2].replace("\n", " ")), f"Heading{min(piece[1], 9)}"))
                    elif piece[0] == "named":
                        put(_paragraph(_run(piece[1] + ": ", bold=True) + _run(piece[2])))
                    else:
                        for paragraph in paragraphs(piece[1]):
                            put(_paragraph(_run(paragraph)))
                put('<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/>'
                    '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" '
                    'w:gutter="0"/></w:sectPr></w:body></w:document>')
        _replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


# ----- PDF -----

_CSS = """
@page { size: A4; margin: 20mm 18mm 20mm 18mm;
        @bottom-center { content: counter(page); font: 9pt "Nirmala UI", "Noto Serif Devanagari", serif; } }
body { font-family: "Nirmala UI", "Noto Serif Devanagari", "Noto Sans Devanagari", "Noto Serif Kannada", "Noto Sans Kannada",
       "Segoe UI", serif; font-size: SIZEpt; line-height: 1.6; color: #000; margin: 0; }
h1, h2, h3, h4, h5, h6 { break-after: avoid; line-height: 1.4; margin: 1em 0 .4em; }
h1 { font-size: 1.7em; text-align: center; } h2 { font-size: 1.4em; } h3 { font-size: 1.2em; }
h4 { font-size: 1.08em; } h5, h6 { font-size: 1em; }
.document { text-align: center; font-size: 2em; margin: 25vh 0 1em; font-weight: bold; }
.text { break-before: page; } .about { text-align: center; } nav { break-before: page; }
nav p { margin: .2em 0; } nav a { color: inherit; text-decoration: none; } nav .l2 { margin-left: 1.5em; }
nav .l3 { margin-left: 3em; } p { margin: 0 0 .6em; orphans: 2; widows: 2; overflow-wrap: anywhere; }
"""


def _html(stream, title, blocks, language, size, cancelled):
    """The page that Edge prints. The body goes to a file first, because the contents come before it."""
    contents, number = [], 0
    with tempfile.TemporaryFile("w+", encoding="utf-8", dir=str(Path(stream.name).parent)) as body:
        for piece in layout(blocks):
            if cancelled and cancelled():
                raise Cancelled
            if piece[0] in ("title", "h"):
                level, text = (1, piece[1]) if piece[0] == "title" else (min(piece[1], 6), piece[2])
                number += 1
                name = html.escape(" ".join(text.split()))
                body.write(f'<h{level} id="h{number}"{" class=text" if level == 1 else ""}>{name}</h{level}>\n')
                contents.append((level, name, number))
                if piece[0] == "title":
                    body.writelines(f"<p class=about>{html.escape(line)}</p>\n" for line in piece[2])
            elif piece[0] == "named":
                body.write(f"<p><b>{html.escape(piece[1])}:</b> {html.escape(piece[2])}</p>\n")
            else:
                for paragraph in paragraphs(piece[1]):
                    body.write("<p>" + html.escape(paragraph).replace("\n", "<br>") + "</p>\n")
        deepest = next((d for d in (3, 2) if sum(1 for c in contents if c[0] <= d) <= 400), 1)
        contents = [c for c in contents if c[0] <= deepest]
        stream.write(f'<!DOCTYPE html><html lang="{language}"><head><meta charset="utf-8"><title>{html.escape(clean(title))}'
                     f"</title><style>{_CSS.replace('SIZE', str(size))}</style></head><body>\n"
                     f"<div class=document>{html.escape(clean(title))}</div>\n")
        if len(contents) > 1:
            stream.write("<nav>" + "\n".join(f'<p class=l{level}><a href="#h{n}">{name}</a></p>' for level, name, n in contents)
                         + "</nav>\n")
        body.seek(0)
        shutil.copyfileobj(body, stream)
        stream.write("</body></html>")


def browser():
    """The path of Edge or Chrome, or None."""
    for root in (os.environ.get(n) for n in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432", "LOCALAPPDATA")):
        for inner in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
            if root and (Path(root) / inner).is_file():
                return str(Path(root) / inner)
    return next((found for name in ("msedge", "chrome", "chromium", "google-chrome") for found in [shutil.which(name)] if found), None)


def writePdf(target, title, blocks, workFolder, language="sa-IN", size=12, cancelled=None, printing=None):
    """Write the blocks into a PDF. workFolder: where the page and the profile of Edge are kept meanwhile.
    printing() is called when the texts are gathered and the pages begin to be made."""
    program = browser()
    if program is None:
        raise NoBrowser(_("A PDF is made with Microsoft Edge, and it is not on this computer. Word documents can be made "
                          "without it."))
    target = Path(target)
    Path(workFolder).mkdir(parents=True, exist_ok=True)
    place = Path(tempfile.mkdtemp(prefix="export-", dir=workFolder))
    try:
        page, made = place / "page.html", place / "made.pdf"
        with open(page, "w", encoding="utf-8") as stream:
            _html(stream, title, blocks, language, size, cancelled)
        if printing:
            printing()
        with open(place / "log.txt", "wb") as log:
            process = subprocess.Popen(
                [program, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                 "--disable-sync", "--disable-background-networking", "--disable-component-update", "--disable-crash-reporter",
                 f"--user-data-dir={place / 'profile'}", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                 f"--print-to-pdf={made}", page.as_uri()],
                stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=place,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
            while process.poll() is None:
                if cancelled and cancelled():
                    process.kill()
                    process.wait()
                    raise Cancelled
                time.sleep(0.2)
        if not _isPdf(made):
            said = (place / "log.txt").read_text("utf-8", "replace").strip().splitlines()
            raise OSError(_("Microsoft Edge did not make the PDF. {err}").format(err=said[-1] if said else process.returncode))
        moved = target.with_name(target.name + ".tmp")
        try:
            shutil.copyfile(made, moved)
            _replace(moved, target)
        finally:
            moved.unlink(missing_ok=True)
    finally:
        for _turn in range(20):                     # Edge lets go of its profile a moment after it ends
            shutil.rmtree(place, ignore_errors=True)
            if not place.exists():
                break
            time.sleep(0.25)


def _isPdf(path):
    try:
        with open(path, "rb") as stream:
            start = stream.read(5)
            stream.seek(-min(1024, path.stat().st_size), 2)
            return start == b"%PDF-" and b"%%EOF" in stream.read()
    except OSError:
        return False


def _replace(temp, target):
    try:
        for turn in range(6):
            try:
                os.replace(temp, target)
                return
            except PermissionError:
                if turn == 5:
                    raise
                time.sleep(0.1 * (turn + 1))
    except PermissionError:
        raise OSError(_("{name} is open in another program. Close it there, or choose another name.").format(
            name=target.name)) from None
