# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The Dhatu search window (Ctrl+D) and the Dictionary window (Ctrl+K).

Both are laid out the same way, in the order Tab goes through them:
1. the search box (Enter searches; the words searched before are in its list, Alt+Down opens it),
2. the results (each result in one line; arrows move, the details follow),
3. the details of the selected result (a read-only text to read line by line),
4. the buttons of the window, then Close.
Alt+S, Alt+R and Alt+D go to the search box, the results and the details from anywhere in the window.
After a search the results get the focus and the number of results and the first one are spoken.
Escape hides the window; Ctrl+D or Ctrl+K brings it back with the same results.

The verb forms and the dictionaries are read into indexes once, in the background. While that runs the
window says so with how far it is, searches what it can at once, and searches again when it is ready.
"""

import ui
import wx

from . import appstate, koshaindex, lookup, sections, verbforms
from .common import runAsync
from .search import findDhatus

ALT_KEYS = {ord("S"): "box", ord("R"): "results", ord("D"): "details"}


class SearchFrame(wx.Frame):
    """A search box, a list of results and the details of the selected result."""

    historyKey = ""
    checkEvery = 1000           # milliseconds between looks at a background index that is not ready

    def __init__(self, main):
        self.title, self.prompt = self.names()
        super().__init__(main, title=self.title, size=(980, 700),
                         style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_FLOAT_ON_PARENT)
        self.main = main
        self.items = []              # [(line in the list, value)]
        self.query = ""
        self._waiting = False        # a search waits for the index to be ready
        self.returnTo = main         # the window that gets the focus back on Escape
        panel = wx.Panel(self)
        boxLabel = wx.StaticText(panel, label=self.prompt)
        self.box = wx.ComboBox(panel, choices=self.history(), style=wx.CB_DROPDOWN | wx.TE_PROCESS_ENTER)
        self.searchButton = wx.Button(panel, label=_("Search"))
        self.state = wx.StaticText(panel, label="")
        resultsLabel = wx.StaticText(panel, label=_("&Results"))
        self.results = wx.ListBox(panel, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        detailsLabel = wx.StaticText(panel, label=_("&Details"))
        self.details = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        font = self.details.GetFont()
        font.SetPointSize(max(8, int(appstate.settings.option("fontSize") or font.GetPointSize())))
        for control in (self.results, self.details, self.box):
            control.SetFont(font)

        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.box, 1, wx.EXPAND | wx.RIGHT, 6)
        top.Add(self.searchButton, 0)
        left = wx.BoxSizer(wx.VERTICAL)
        left.Add(resultsLabel, 0, wx.BOTTOM, 4)
        left.Add(self.results, 1, wx.EXPAND)
        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(detailsLabel, 0, wx.BOTTOM, 4)
        right.Add(self.details, 1, wx.EXPAND)
        middle = wx.BoxSizer(wx.HORIZONTAL)
        middle.Add(left, 2, wx.EXPAND | wx.RIGHT, 8)
        middle.Add(right, 3, wx.EXPAND)
        self.buttons = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in self.actions():
            button = wx.Button(panel, label=label)
            button.Bind(wx.EVT_BUTTON, lambda e, h=handler: h())
            self.buttons.Add(button, 0, wx.RIGHT, 6)
        close = wx.Button(panel, wx.ID_CLOSE, label=_("Close"))
        self.buttons.Add(close, 0)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(boxLabel, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        sizer.Add(top, 0, wx.EXPAND | wx.ALL, 8)
        sizer.Add(self.state, 0, wx.LEFT | wx.RIGHT, 8)
        sizer.Add(middle, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(self.buttons, 0, wx.ALL, 8)
        panel.SetSizer(sizer)

        self.box.Bind(wx.EVT_TEXT_ENTER, lambda e: self.search())
        self.searchButton.Bind(wx.EVT_BUTTON, lambda e: self.search())
        self.results.Bind(wx.EVT_LISTBOX, lambda e: self.showDetail())
        self.results.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.activate())
        close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        self.Bind(wx.EVT_CHAR_HOOK, self._onKey)
        self.Bind(wx.EVT_CLOSE, self._onClose)
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda e: self._check(), self.timer)
        self.CentreOnParent()

    # ----- for the kinds of window -----

    def names(self):
        """(title of the window, label of the search box)"""
        return "", ""

    def actions(self):
        """[(button label, handler)] after the details."""
        return []

    def work(self, text):
        """The results of a search, made in the background: [(line, value)]."""
        return []

    def detail(self, value):
        return ""

    def activate(self):
        """Enter on a result."""

    def notReady(self):
        """What the window says while its index is being made, or "" when it is ready."""
        return ""

    def noResults(self, text):
        return _("Nothing found for {text}.").format(text=appstate.show(text))

    def summary(self, text, count):
        return _("{n} results for {text}.").format(n=count, text=appstate.show(text))

    # ----- showing and searching -----

    def history(self):
        return list(appstate.settings.option(self.historyKey) or []) if self.historyKey else []

    def remember(self, text):
        if not self.historyKey:
            return
        history = [w for w in self.history() if w != text]
        appstate.settings.set(self.historyKey, [text] + history[:29])
        self.box.Set(self.history())
        self.box.SetValue(text)

    def open(self, text=None, returnTo=None):
        """Show the window. With text, search it; without, the search box gets the focus (or the results
        of the last search, when there are some). Escape then goes back to returnTo."""
        self.returnTo = returnTo or self.main
        self.Show()
        self.Raise()
        self._showState()
        if text:
            self.box.SetValue(text)
            self.search()
            return
        if self.items:
            self.results.SetFocus()
            ui.message(f"{self.title}. {self.results.GetStringSelection()}")
        else:
            self.box.SetFocus()
            self.box.SelectAll()

    def search(self):
        text = self.box.GetValue().strip()
        if not text:
            ui.message(_("Type what to search for."))
            self.box.SetFocus()
            return
        self.query = text
        self.remember(text)
        self.state.SetLabel(_("Searching..."))
        ui.message(_("Searching..."))
        runAsync(self, lambda: self.work(text), lambda result, error: self._found(text, result, error))

    def _found(self, text, result, error, again=False):
        if text != self.query:
            return                           # a newer search was made meanwhile
        if error:
            self.items = []
            self.results.Set([])
            self.details.SetValue(error)
            self.state.SetLabel(error)
            ui.message(error)
            return
        self.items = result or []
        self.results.Set([line for line, _value in self.items])
        waiting = self.notReady()
        self._waiting = bool(waiting)
        if self._waiting:
            self.timer.Start(self.checkEvery)
        self._showState()
        if not self.items:
            message = self.noResults(text)
            self.details.SetValue(message + ("\n\n" + waiting if waiting else ""))
            ui.message(message + (" " + waiting if waiting else ""))
            self.box.SetFocus()
            self.box.SelectAll()
            return
        self.results.SetSelection(0)
        self.showDetail()
        if not again or self.FindFocus() in (self.box, self.searchButton, None):
            self.results.SetFocus()
        spoken = f"{self.summary(text, len(self.items))} {self.items[0][0]}"
        ui.message(spoken + (" " + waiting if waiting and not again else ""))

    def selectedValue(self):
        index = self.results.GetSelection()
        return self.items[index][1] if 0 <= index < len(self.items) else None

    def showDetail(self):
        value = self.selectedValue()
        try:
            text = self.detail(value) if value is not None else ""
        except Exception as error:
            from .common import logError
            logError(f"Search detail: {error}", withTrace=True)
            text = _("Unexpected error: {err}").format(err=error)
        self.details.SetValue(text)
        self.details.SetInsertionPoint(0)

    def _showState(self):
        self.state.SetLabel(self.notReady())

    def _check(self):
        """While the index is made: show how far it is; when it is ready, search again."""
        waiting = self.notReady()
        self.state.SetLabel(waiting)
        if waiting:
            return
        self.timer.Stop()
        if self._waiting and self.query:
            self._waiting = False
            ui.message(_("Ready."))
            text = self.query
            runAsync(self, lambda: self.work(text), lambda result, error: self._found(text, result, error, again=True))

    # ----- keys -----

    def _onKey(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_ESCAPE:
            self.Close()
            return
        if event.AltDown() and not event.ControlDown() and key in ALT_KEYS:
            target = {"box": self.box, "results": self.results, "details": self.details}[ALT_KEYS[key]]
            target.SetFocus()
            if target is self.box:
                self.box.SelectAll()
            return
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and self.FindFocus() is self.results:
            self.activate()
            return
        event.Skip()

    def _onClose(self, event):
        """Escape and Close hide the window, so it comes back as it was; the Explorer gets the focus."""
        if not event.CanVeto() or getattr(self.main, "closing", False):
            self.timer.Stop()
            event.Skip()
            return
        self.Hide()
        back = self.returnTo
        try:
            if back is None or back is self.main or not back.IsShown():
                raise RuntimeError
            back.Raise()
            back.SetFocus()
        except RuntimeError:            # the window it came from is closed: back to the Explorer
            self.main.Raise()
            self.main.list.SetFocus()


class DhatuSearchFrame(SearchFrame):
    """Find a dhatu by its root, number or meaning, or by one of its forms (करोति, पाठयति, भूतः)."""

    historyKey = "dhatuHistory"

    def names(self):
        return _("Dhatu search"), _("&Search for a dhatu or a verb form (भू, करोति, 08.0010, or a meaning such as \"to do\"):")

    def actions(self):
        return [(_("Open the &main forms"), self.openMain),
                (_("Open the &table of this form"), self.openTable),
                (_("Pra&kriya of this form (Ctrl+P)"), self.prakriya)]

    def work(self, text):
        results = []
        if verbforms.ready():
            for analysis in verbforms.analyse(text):
                results.append((verbforms.label(analysis), ("form", analysis)))
        index = sections.dhatuIndex()
        for base in findDhatus(text):
            item = index.get(base, {})
            gana = sections.GANA.get(str(item.get("gana", "")), "")
            results.append((appstate.show(f"{sections.dhatuLabel(item)} ({gana}, {base})"), ("dhatu", base)))
        return results

    def notReady(self):
        if verbforms.ready():
            return ""
        verbforms.prepare()
        share = verbforms.progress()
        percent = f" {int(share * 100)}%" if share is not None else ""
        return _("Reading the verb forms{percent}. Dhatus are found by name and meaning now; verb forms such "
                 "as करोति will be found when this is done (the first time it takes about half a minute).").format(
            percent=percent)

    def noResults(self, text):
        if not verbforms.ready():
            return _("No dhatu named {text} yet; the search is made again when the verb forms are read.").format(
                text=appstate.show(text))
        return _("{text} is not a dhatu, nor one of the verb forms in the data. A form with an upasarga is found "
                 "only with the common sandhi, and the words of a compound or a sentence are not split.").format(
            text=appstate.show(text))

    def summary(self, text, count):
        if count == 1:
            return _("1 result.")
        return _("{n} results.").format(n=count)

    def detail(self, value):
        kind, data = value
        base = data["base"] if kind == "form" else data
        item = sections.dhatuIndex().get(base, {})
        parts = []
        if kind == "form":
            parts.append(verbforms.label(data))
        else:
            gana = sections.GANA.get(str(item.get("gana", "")), "")
            parts.append(appstate.show(f"{sections.dhatuLabel(item)} ({gana}, {base})"))
        main = verbforms.summary(base)
        parts.append(appstate.show("मुख्यरूपाणि") + "\n" + (appstate.show(main) if main else
                                                         _("The verb forms are being read. They come here in a moment.")))
        if kind == "form":
            table = verbforms.formsText(data)
            if table:
                parts.append(appstate.show(table))
        else:
            meaning = [m for m in (item.get("artha_english"), item.get("artha_hindi")) if m]
            if meaning:
                parts.append(appstate.show("\n".join(meaning)))
        parts.append(_("Enter: open the main forms in the Explorer. Alt+T: the table of this form. Ctrl+P: its "
                       "prakriya."))
        return "\n\n".join(parts)

    def activate(self):
        self.openMain()

    def _base(self):
        value = self.selectedValue()
        if value is None:
            ui.message(_("No result selected."))
            return None, None
        kind, data = value
        return (data["base"], data) if kind == "form" else (data, None)

    def openMain(self):
        """The Explorer at the main forms of the dhatu (मुख्यरूपाणि), the first item of the dhatu."""
        base, analysis = self._base()
        if base is None:
            return
        self._leave(f"{sections.dhatuPath(base)}/summary", analysis,
                    _("{label}. Main forms.").format(label=self.results.GetStringSelection()))

    def openTable(self):
        base, analysis = self._base()
        if base is None:
            return
        if analysis is None:
            ui.message(_("This result is a dhatu, not a form. Use Open the main forms."))
            return
        self._leave(verbforms.path(analysis), analysis, self.results.GetStringSelection())

    def prakriya(self):
        base, analysis = self._base()
        if base is None:
            return
        if analysis is None:
            ui.message(_("This result is a dhatu, not a form. The prakriya is made for a form such as करोति."))
            return
        self.main.showPrakriya(path=verbforms.path(analysis), preselect=(analysis["cell"], self.query),
                               parent=self, afterGo=self.Hide)

    def _leave(self, path, analysis, spoken):
        if analysis is not None:
            self.main.lastForm = (verbforms.path(analysis), analysis["cell"], self.query)
        self.Hide()
        self.main.Raise()
        self.main.goTo(path, speak=False)
        self.main.list.SetFocus()
        ui.message(spoken)

    def _onKey(self, event):
        if event.ControlDown() and not event.AltDown() and event.GetKeyCode() == ord("P"):
            self.prakriya()
            return
        super()._onKey(event)


class DictionaryFrame(SearchFrame):
    """Look a word up in all the dictionaries: a line for each dictionary that has it, its entries in the
    details. Sanskrit dictionaries come first, then Kannada, Hindi and English."""

    historyKey = "lookupHistory"

    def names(self):
        return _("Dictionaries"), _("&Search for a word (in Devanagari, Kannada or another script):")

    def actions(self):
        return [(_("Read all in the reading &window"), self.readAll)]

    def work(self, text):
        found = lookup.lookup(text)
        if found:
            return [(appstate.show(lookup.heading(number, name, language, count)), ("dict", (name, entries)))
                    for number, (name, language, entries, count) in enumerate(found, start=1)]
        return [(appstate.show(word), ("word", word)) for word in lookup.suggestions(text)]

    def notReady(self):
        if koshaindex.ready():
            return ""
        koshaindex.prepare()
        share = koshaindex.progress()
        percent = f" {int(share * 100)}%" if share is not None else ""
        return _("Preparing the dictionaries for fast look-up{percent}. Until then a look-up takes a few "
                 "seconds.").format(percent=percent)

    def summary(self, text, count):
        if self.items and self.items[0][1][0] == "word":
            return _("{text} was not found. {n} words start like it; Enter looks one up.").format(
                text=appstate.show(text), n=count)
        if count == 1:
            return _("{text}: in 1 dictionary.").format(text=appstate.show(text))
        return _("{text}: in {n} dictionaries.").format(text=appstate.show(text), n=count)

    def noResults(self, text):
        return _("{text} is not in the dictionaries.").format(text=appstate.show(text))

    def _found(self, text, result, error, again=False):
        if again and self.items and self.items[0][1][0] == "dict":
            return                       # the results are already there; the index only makes it faster
        super()._found(text, result, error, again)

    def detail(self, value):
        kind, data = value
        if kind == "word":
            return _("{word}: Enter looks this word up.").format(word=appstate.show(data))
        name, entries = data
        return "\n\n".join(appstate.show(e) for e in entries if e)

    def activate(self):
        value = self.selectedValue()
        if value is None:
            return
        kind, data = value
        if kind == "word":
            self.box.SetValue(data)
            self.search()
            return
        self.details.SetFocus()
        self.details.SetInsertionPoint(0)

    def readAll(self):
        if not self.items or self.items[0][1][0] != "dict":
            ui.message(_("Nothing to read."))
            return
        found = lookup.lookup(self.query)
        text, marks = lookup.asText(self.query, found)
        self.main.showText(f"{self.query} - {_('Dictionaries')}", text, marks=marks)
