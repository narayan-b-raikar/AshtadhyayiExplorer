# License: GNU General Public License v3 (GPL-3.0)

"""File, Export to Word or PDF: the questions and the progress. This module is the same in Ashtadhyayi Explorer and
Tarkakosha Explorer; exporting.py knows the texts.

Three short dialogs: the texts (the one the person is in is ticked), their parts (the text itself is ticked, the
commentaries of the last time too), and Word or PDF. Then the name of the file. The work goes on in the background with a
progress window; every tenth of the way is spoken, and Escape stops it.
"""

import os
import re
import threading
from pathlib import Path

import ui
import wx

from . import appstate, export, exporting
from .common import logError, runAsync
from .forms import ChecksDialog, FormDialog, confirm, showError, showInfo


def run(frame):
    here, chapters = exporting.here(frame)
    texts = exporting.choices()
    if not texts:
        showInfo(frame, _("The texts are not on this computer yet."))
        return
    kept = appstate.settings.option("exportTexts")
    ticked = _tick(frame, _("Export, 1 of 3: the texts"), _("Tick the texts to export (Space ticks or clears one):"),
                   [title for _key, title in texts],
                   [key == here if here else key in kept for key, _title in texts])
    if ticked is None:
        return
    keys = [key for (key, _title), on in zip(texts, ticked) if on]
    names = [export.shortTitle(title) for (_key, title), on in zip(texts, ticked) if on]
    ui.message(_("Reading the texts..."))

    def read(result, error):
        if error:
            showError(frame, error)
        else:
            _chooseParts(frame, keys, names, result, chapters if keys == [here] else [])
    runAsync(frame, lambda: exporting.parts(keys), read)


def _tick(frame, title, prompt, labels, checked):
    """True or False for each label, or None when it was cancelled. At least one is needed."""
    while True:
        with ChecksDialog(frame, title, prompt, labels, checked, okLabel=_("&Next")) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return None
            checked = dialog.ticked()
        if any(checked):
            return checked
        showInfo(frame, _("Tick at least one."))


def _chooseParts(frame, keys, names, parts, chapters):
    chosen = [key for key, _label, _usual in parts]
    if len(parts) > len(keys):
        kept = {tuple(k) for k in appstate.settings.option("exportParts") if isinstance(k, list)}
        known = {key[0] for key, _label, _usual in parts if key in kept}
        ticked = _tick(frame, _("Export, 2 of 3: the text and its commentaries"),
                       _("Tick what to export (Space ticks or clears one):"), [label for _key, label, _usual in parts],
                       [key in kept if key[0] in known else usual for key, _label, usual in parts])
        if ticked is None:
            return
        chosen = [key for (key, _label, _usual), on in zip(parts, ticked) if on]
        others = [k for k in kept if k[0] not in {key[0] for key, _label, _usual in parts}]
        appstate.settings["exportParts"] = [list(k) for k in others + chosen]
    scopes = [(_("The whole text"), ())] + chapters
    fields = [("format", "choice", _("Make"), 1 if appstate.settings.option("exportFormat") == "pdf" else 0,
               [_("A Word document (for screen readers, with headings)"), _("A PDF (for reading with the eyes and printing)")])]
    if len(scopes) > 1:
        fields.append(("scope", "choice", _("How much of it"), 0, [name for name, _chapter in scopes]))
    if exporting.hasNotes:
        fields.append(("notes", "check", _("With the footnotes and other readings"), appstate.settings.option("exportNotes")))
    with FormDialog(frame, _("Export, 3 of 3: Word or PDF"), fields, okLabel=_("&Next")) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return
        values = dialog.values()
    pdf = values["format"] == 1
    chapter = scopes[values.get("scope", 0)][1]
    notes = bool(values.get("notes", True))
    appstate.settings["exportFormat"] = "pdf" if pdf else "docx"
    appstate.settings["exportNotes"] = notes
    appstate.settings.set("exportTexts", keys)
    title = ", ".join(names) if len(names) <= 3 else _("{first} and {n} more texts").format(first=names[0], n=len(names) - 1)
    suggested = title + (f" - {scopes[values['scope']][0]}" if chapter else "")
    with wx.FileDialog(frame, _("Save the exported texts"), defaultFile=fileName(suggested) + (".pdf" if pdf else ".docx"),
                       wildcard=_("PDF (*.pdf)|*.pdf") if pdf else _("Word document (*.docx)|*.docx"),
                       style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return
        path = dialog.GetPath()
    ending = ".pdf" if pdf else ".docx"
    if not path.lower().endswith(ending):
        path += ending
    make(frame, path, title, keys, set(chosen), chapter, notes, pdf)


def fileName(title):
    """A name that Windows takes for a file."""
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", title).strip(" .-")[:100] or "texts"


def write(path, title, keys, chosen, chapter=(), notes=True, pdf=False, progress=None, cancelled=None, printing=None):
    """Write the file (without a window)."""
    blocks = exporting.blocks(keys, chosen, chapter, notes, progress)
    language = export.LANGUAGES.get(appstate.settings.option("script"), "sa-IN")
    if pdf:
        export.writePdf(path, title, blocks, appstate.dataDir / "cache", language=language, cancelled=cancelled, printing=printing)
    else:
        export.writeWord(path, title, blocks, language=language, cancelled=cancelled)


class WorkDialog(wx.Dialog):
    """What is being made, how far it is, and a button to stop it (Escape too). It stays until the work has ended."""

    def __init__(self, parent, title, text, stop):
        super().__init__(parent, title=title, size=(520, 220))
        self._stop = stop
        self.text = wx.StaticText(self, label=text, size=(480, 60))
        self.gauge = wx.Gauge(self, range=1000)
        self.button = wx.Button(self, wx.ID_CANCEL, label=_("&Stop"))
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.text, 1, wx.EXPAND | wx.ALL, 12)
        sizer.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        sizer.Add(self.button, 0, wx.ALIGN_CENTRE | wx.ALL, 12)
        self.SetSizer(sizer)
        self.SetEscapeId(wx.ID_CANCEL)
        self.button.Bind(wx.EVT_BUTTON, self._onStop)
        self.Bind(wx.EVT_CLOSE, self._onStop)
        self.button.SetFocus()
        self.CentreOnParent()

    def _onStop(self, _event):
        if not self._stop.is_set():
            self._stop.set()
            self.text.SetLabel(_("Stopping..."))
            ui.message(_("Stopping..."))


def make(frame, path, title, keys, chosen, chapter, notes, pdf):
    """Write it in the background, with a progress window."""
    writing = _("Writing {name}. Escape stops it.").format(name=os.path.basename(path))
    pages = _("Making the pages of the PDF. A long text can take some minutes.")
    stop = threading.Event()
    state = {"done": 0, "total": 0, "printing": False, "spoken": 0, "error": None}

    def progress(done):
        state["done"] = done

    def printing():
        state["printing"] = True

    def work():
        state["total"] = exporting.count(keys, chapter)
        write(path, title, keys, chosen, chapter, notes, pdf, progress, stop.is_set, printing)

    with WorkDialog(frame, _("Export"), writing, stop) as dialog:
        def show(_event):
            if stop.is_set():
                return
            if state["printing"]:
                if state["spoken"] < 100:
                    state["spoken"] = 100
                    dialog.text.SetLabel(pages)
                    ui.message(pages)
                dialog.gauge.Pulse()
                return
            share = state["done"] / state["total"] if state["total"] else 0
            dialog.gauge.SetValue(min(1000, int(share * 1000)))
            tenth = min(90, int(share * 10) * 10)
            if tenth > state["spoken"]:
                state["spoken"] = tenth
                ui.message(f"{tenth}%")

        def finished(_result, error):
            state["error"] = error
            dialog.EndModal(wx.ID_OK)

        timer = wx.Timer()
        timer.Bind(wx.EVT_TIMER, show)
        timer.Start(300)
        ui.message(writing)
        wx.CallAfter(runAsync, frame, lambda: _quietly(work, stop, state), finished)
        dialog.ShowModal()
        timer.Stop()
    if state.get("stopped"):
        ui.message(_("The export was stopped. No file was made."))
    elif state["error"]:
        showError(frame, _("The export did not work: {err}").format(err=state["error"]))
    else:
        ui.message(_("The file is ready."))
        if confirm(frame, _("The file is ready:\n{path}\n\nOpen it now?").format(path=path)):
            _open(path)


def _quietly(work, stop, state):
    try:
        work()
    except export.Cancelled:
        state["stopped"] = True


def _open(path):
    try:
        if hasattr(os, "startfile"):
            os.startfile(path)
        else:
            wx.LaunchDefaultApplication(str(path))
    except OSError as error:
        logError(f"Opening {Path(path).name}: {error}")
        ui.message(_("No program on this computer opens this file."))
