# The export to Word and PDF: every text, the chosen commentaries only, the files themselves, and the dialogs.
#     python tests/test_export.py [FOLDER FOR SAMPLES]
# The dialogs need wxPython and a desktop, the PDF needs Microsoft Edge or Chrome; without them these are left out, but not
# in the GitHub build. This file is the same in Ashtadhyayi Explorer and Tarkakosha Explorer.
import collections
import importlib
import os
import re
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
PACKAGE = next(p.parent.name for p in ROOT.glob("*/portable.py"))
appstate, i18n = (importlib.import_module(f"{PACKAGE}.{name}") for name in ("appstate", "i18n"))
i18n.install("en")
work = Path(tempfile.mkdtemp())
appstate.init(work / "data")
appstate.settings["rememberPlace"] = appstate.settings["checkUpdatesAtStart"] = False
sections, export, exporting = (importlib.import_module(f"{PACKAGE}.{name}") for name in ("sections", "export", "exporting"))
sections.build()
SAMPLES = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
BUILD = bool(os.environ.get("GITHUB_ACTIONS"))
if PACKAGE == "ashx":
    TEXT, PARTS, OTHER, CHAPTER = "sutraani", ("field0", "field6", "kashika"), "nyaas", ("1", "1")
    PLACE, STEPS = "sutraani/1/1/2/kashika", 3
    LABELS = ("सूत्रम्", "काशिका")
else:
    TEXT, PARTS, OTHER, CHAPTER = "nyayabhashyam", ("सूत्रम्", "भाष्यम्"), "न्यायवार्त्तिकम्", ("प्रथमोऽध्यायः", "प्रथमाह्निकम्")
    view = sections.mainView(TEXT)
    PLACE, STEPS = view.pathOf(view.text.passages[1], "भाष्यम्"), 3
    LABELS = ("सूत्रम्", "भाष्यम्")
CHOSEN = {(TEXT, name) for name in PARTS}
failures = []


def check(condition, what):
    print(("ok   " if condition else "FAIL ") + what, flush=True)
    if not condition:
        failures.append(what)


def words(text):
    return re.sub(r"\s+", "", text)


def readWord(path):
    """[(style, text)] of the paragraphs of a Word document; every part of it must be good XML."""
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as book:
        assert book.testzip() is None
        parts = {name: ElementTree.fromstring(book.read(name)) for name in book.namelist()}
    result = []
    for paragraph in parts["word/document.xml"].iter(f"{w}p"):
        style = paragraph.find(f"{w}pPr/{w}pStyle")
        text = "".join("\n" if x.tag == f"{w}br" else x.text or "" for x in paragraph.iter() if x.tag in (f"{w}t", f"{w}br"))
        result.append((style.get(f"{w}val") if style is not None else "", text))
    return result


def everyText():
    """Nothing is lost: each text with all its parts has every part of every item."""
    started = time.time()
    names = exporting.choices()
    check(len(names) > 20 and len({key for key, _name in names}) == len(names), f"{len(names)} texts can be exported")
    bad = []
    for textId, name in names:
        parts = exporting.parts([textId])
        usual = {key for key, _label, on in parts if on}
        if not usual or len({label for _key, label, _on in parts}) != len(parts):
            bad.append((textId, "parts", [label for _key, label, _on in parts]))
        blocks = list(exporting.blocks([textId], {key for key, _label, _on in parts}))
        items = [b for b in blocks if b[0] == "item"]
        if blocks[0][0] != "text" or not items or not name.strip():
            bad.append((textId, "blocks", len(items)))
        written = {words(piece[-1]) for piece in export.layout(blocks) if piece[0] != "title"}
        missing = [text[:60] for _k, _l, title, _label, found in items for _n, text, main in found
                   if words(export.clean(text)) not in written and not main]
        if missing:
            bad.append((textId, "missing", missing[:3]))
        if textId == TEXT:
            count = collections.Counter(n for b in items for n, _text, _main in b[4])
            print("     parts of", textId, dict(count))
    check(not bad, f"each with all its parts, whole, in {time.time() - started:.0f} s {bad[:5]}")


def word():
    target = work / "ನನ್ನ ಪುಸ್ತಕ & text.docx"
    blocks = list(exporting.blocks([TEXT], CHOSEN, CHAPTER))
    export.writeWord(target, "A <title> & more", blocks)
    paragraphs = readWord(target)
    heads = [(int(style[7:]), text) for style, text in paragraphs if style.startswith("Heading")]
    check(paragraphs[0] == ("Title", "A <title> & more") and heads[0][0] == 1, f"a document with its name, then the text {heads[:4]}")
    check(all(b - a <= 1 for (a, _t), (b, _u) in zip(heads, heads[1:])), "no level of the headings is left out")
    items = [b for b in blocks if b[0] == "item"]
    whole = words("".join(text for _style, text in paragraphs))
    check(len(items) > 20 and all(words(text) in whole for b in items for _n, text, _m in b[4]), f"the {len(items)} items are in it, whole")
    others = [b for b in exporting.blocks([TEXT], {(TEXT, OTHER)}, CHAPTER) if b[0] == "item"]
    long = [text for b in others for _n, text, _m in b[4] if len(text) > 300]
    check(long and not any(words(text)[:200] in whole for text in long), "a commentary that was not chosen is not")
    check(exporting.count([TEXT], CHAPTER) >= len(items) and exporting.count([TEXT]) > exporting.count([TEXT], CHAPTER),
          "only the chapter that was chosen")
    odd = work / "odd.docx"
    export.writeWord(odd, "x", [("text", "x", []), ("item", 1, "1 a\x00b", "1", [("", "a\x0bb \ud800 <&>\r\nsecond", True)])])
    check(readWord(odd)[-1][1] == "ab  <&>\nsecond", f"signs that a file cannot hold are left out {readWord(odd)[-1]}")

    before, calls = target.read_bytes(), iter(range(10 ** 9))
    try:
        export.writeWord(target, "x", blocks, cancelled=lambda: next(calls) > 20)
        check(False, "a stopped export says so")
    except export.Cancelled:
        check(target.read_bytes() == before and not list(work.glob("*.tmp")), "a stopped export leaves the older file and nothing else")
    if sys.platform == "win32":
        with open(target, "rb"):
            try:
                export.writeWord(target, "x", blocks[:3])
                check(False, "a file that is open elsewhere is told")
            except OSError as error:
                check("is open in another program" in str(error) and not list(work.glob("*.tmp")), f"a file that is open elsewhere is told ({error})")


def pages(path):
    data = path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page\b", data)), data


def pdf():
    program = export.browser()
    print("     browser:", program)
    if program is None:
        check(not BUILD, "Edge is here to make a PDF")
        return
    target, folder = work / "ನನ್ನ ಪುಸ್ತಕ #1 100%.pdf", work / "ಕೆಲಸ folder"
    said = []
    started = time.time()
    export.writePdf(target, "PDF", exporting.blocks([TEXT], CHOSEN, CHAPTER), folder, printing=lambda: said.append(1))
    count, data = pages(target)
    fonts = sorted(set(re.findall(rb"/FontName\s*/([\w+-]+)", data)))
    check(count > 5 and said, f"a PDF of {count} pages, {len(data) // 1024} KB, in {time.time() - started:.1f} s; fonts {fonts[:8]}")
    check(b"/Outlines" in data and b"/Link" in data, "with bookmarks and a list of contents with links")
    check(sys.platform != "win32" or any(b"Nirmala" in f for f in fonts), "in the font of Windows for Indian scripts")
    check(not list(folder.iterdir()), f"nothing is left of the work {list(folder.iterdir())}")
    started = time.time()
    export.writePdf(work / "whole.pdf", "PDF", exporting.blocks([TEXT], CHOSEN), folder)
    whole = pages(work / "whole.pdf")[0]
    check(whole > 5 * count, f"the whole text: {whole} pages in {time.time() - started:.0f} s")
    started = time.time()
    try:
        export.writePdf(work / "stopped.pdf", "PDF", exporting.blocks([TEXT], CHOSEN), folder,
                        cancelled=lambda: bool(said[1:]), printing=lambda: said.append(1))
        check(False, "a PDF can be stopped")
    except export.Cancelled:
        check(not (work / "stopped.pdf").exists() and not list(folder.iterdir()), f"a PDF can be stopped, after {time.time() - started:.1f} s")


def samples():
    """Files to look at."""
    SAMPLES.mkdir(parents=True, exist_ok=True)
    for script in ("devanagari", "kannada"):
        appstate.settings["script"] = script
        blocks = list(exporting.blocks([TEXT], CHOSEN, CHAPTER))
        export.writeWord(SAMPLES / f"{PACKAGE}-{script}.docx", blocks[0][1], blocks, language=export.LANGUAGES[script])
        if export.browser():
            export.writePdf(SAMPLES / f"{PACKAGE}-{script}.pdf", blocks[0][1], blocks, work / "w", language=export.LANGUAGES[script])
    appstate.settings["script"] = "devanagari"


# ----- the dialogs -----

def dialogs(wx):
    import ui
    exportwin, mainwin, forms = (importlib.import_module(f"{PACKAGE}.{name}") for name in ("exportwin", "mainwin", "forms"))
    for name in ("verbforms", "koshaindex"):                    # the indexes in the background are not needed
        if (ROOT / PACKAGE / f"{name}.py").exists():
            importlib.import_module(f"{PACKAGE}.{name}").prepare = lambda: None
    spoken, shown, seen = [], [], []
    speak = ui.message
    ui.message = lambda text, *a, **k: (spoken.append(str(text)), speak(text))
    exportwin.showError = exportwin.showInfo = lambda parent, message: shown.append(message)
    exportwin.confirm = lambda parent, message: seen.append(("confirm", message)) and False
    plan = {"format": 0, "scope": 0, "path": "", "stop": False}

    class Checks(forms.ChecksDialog):
        def ShowModal(self):
            seen.append((self.GetTitle(), [label for label, on in zip(self._labels, self.ticked()) if on]))
            if "2 of 3" in self.GetTitle():
                for index, label in enumerate(self._labels):
                    self._set(index, label.startswith(LABELS))
            return wx.ID_OK

    class Form(forms.FormDialog):
        def ShowModal(self):
            seen.append((self.GetTitle(), self._controls["scope"].GetStrings() if "scope" in self._controls else []))
            self._controls["format"].SetSelection(plan["format"])
            if "scope" in self._controls:
                self._controls["scope"].SetSelection(plan["scope"])
            return wx.ID_OK

    class File:
        def __init__(self, parent, title, defaultFile="", **more):
            seen.append(("file", defaultFile))

        def __enter__(self):
            return self

        def __exit__(self, *error):
            return False

        def ShowModal(self):
            return wx.ID_OK if plan["path"] else wx.ID_CANCEL

        def GetPath(self):
            return plan["path"]
    exportwin.ChecksDialog, exportwin.FormDialog, wx.FileDialog = Checks, Form, File

    def steps(frame):
        yield 1
        frame.goTo(PLACE)
        yield 3
        for number, (kind, scope, name) in enumerate(((0, STEPS, "one"), (1, STEPS - 1, "two.pdf"))):
            if kind == 1 and export.browser() is None:
                continue
            seen.clear()
            spoken.clear()
            plan.update(format=kind, scope=scope, path=str(work / name))
            frame.exportTexts()
            for _turn in range(240):
                yield 0.5
                if seen and seen[-1][0] == "confirm" or shown:
                    break
            check([s[0] for s in seen] == ["Export, 1 of 3: the texts", "Export, 2 of 3: the text and its commentaries",
                                           "Export, 3 of 3: Word or PDF", "file", "confirm"], f"the dialogs come one after another {seen}")
            check(len(seen[0][1]) == 1, f"the text the person is in is ticked {seen[0][1]}")
            check(len(seen[1][1]) == (1 if number == 0 else len(LABELS)), f"then the text itself, later what was ticked last {seen[1][1]}")
            check(len(seen[2][1]) == STEPS + 1, f"all of it, or the chapter or passage the person is in {seen[2][1]}")
            check(seen[3][1].endswith((".docx", ".pdf")[kind]) and not re.search(r'[\\/:*?"<>|]', seen[3][1]), f"a name for the file: {seen[3][1]}")
            check("The file is ready." in spoken and not shown, f"it is said {spoken[-3:]} {shown}")
            made = Path(plan["path"] if kind else plan["path"] + ".docx")
            check(made.exists(), f"{made.name} is made")
            if kind == 0 and made.exists():
                heads = [text for style, text in readWord(made) if style.startswith("Heading")]
                check(3 <= len(heads) <= 6, f"with the one passage {heads}")
        check(not list((appstate.dataDir / "cache").glob("export-*")), "nothing of the work is left in the data folder")
        plan["path"] = ""
        frame.exportTexts()
        yield 2
        check(seen[-1][0] == "file" and not shown, "Cancel leaves it")
        real = exporting.blocks                                 # a slow text, to be stopped with Escape

        def slow(*args):
            for block in real(*args):
                time.sleep(0.05)
                yield block
        exporting.blocks = slow
        spoken.clear()
        plan.update(format=0, scope=0, path=str(work / "stopped.docx"))
        wx.CallAfter(frame.exportTexts)
        yield 6
        box = next((w for w in wx.GetTopLevelWindows() if isinstance(w, exportwin.WorkDialog)), None)
        check(box is not None and wx.Window.FindFocus() is box.button, "a window with the progress has the focus")
        if sys.platform == "win32":                             # to the window itself: another one can be in front here
            import ctypes
            ctypes.windll.user32.PostMessageW(ctypes.c_void_p(box.button.GetHandle()), 0x100, 0x1B, 0)
        else:
            wx.UIActionSimulator().Char(wx.WXK_ESCAPE)
        for _turn in range(20):
            yield 0.5
            if any("was stopped" in s for s in spoken):
                break
        check(any("was stopped" in s for s in spoken) and not (work / "stopped.docx").exists(), f"Escape stops the work {spoken[-3:]}")
        exporting.blocks = real

    def run(frame, generator):
        try:
            wait = next(generator)
        except StopIteration:
            finish()
            return
        except Exception as error:
            import traceback
            traceback.print_exc()
            failures.append(f"the test stopped with an error: {error}")
            finish()
            return
        wx.CallLater(int(wait * 1000), run, frame, generator)

    app = wx.App(False)
    frame = mainwin.MainFrame()
    wx.CallLater(300, run, frame, steps(frame))
    wx.CallLater(400_000, lambda: (failures.append("timed out"), finish()))
    app.MainLoop()


def finish():
    print(f"{len(failures)} failed: {failures}" if failures else "All passed.", flush=True)
    os._exit(1 if failures else 0)


if __name__ == "__main__":
    everyText()
    word()
    pdf()
    if SAMPLES:
        samples()
    try:
        import wx
    except ImportError:
        wx = None
        check(not BUILD, "wxPython is here")
    if wx is not None:
        dialogs(wx)
    finish()
