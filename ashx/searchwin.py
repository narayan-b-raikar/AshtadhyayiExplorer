# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The Dhatu search tab (Ctrl+D) and the Dictionaries tab (Ctrl+K) of the main window.

They are tabs beside the Explorer list, not windows of their own: F6 goes between the list and the tab,
Ctrl+Tab to the next tab, Ctrl+W closes the tab. Both are laid out the same way, in the order Tab goes
through them:
1. the results (each result in one line; arrows move, the details follow),
2. the details of the selected result (a read-only text to read line by line),
3. the search box (Enter searches; the words searched before are in its list, Alt+Down opens it), so
   after reading a result the next Tab is the box for the next search,
4. the Search button and the buttons of the tab.
Alt+S, Alt+R and Alt+D go to the search box, the results and the details from anywhere in the tab.
Alt+Down and Alt+Up (in the results or the details) and Ctrl+PageDown and Ctrl+PageUp (anywhere in the
tab) show the next or previous result in the details and speak it with the start of its text.
After a search the results get the focus and the number of results and the first one are spoken.
Escape goes back to the place the tab was opened from and keeps the results; Ctrl+D or Ctrl+K comes back.
The Applications key, Shift+F10 or a right click opens a menu of what can be done with the result.

The verb forms and the dictionaries are read into indexes once, in the background. While that runs the
window says so with how far it is, searches what it can at once, and searches again when it is ready.
"""

import ui
import wx

from . import appstate, ctxmenu, koshaindex, lookup, sections, verbforms
from .common import copyAndSay, runAsync
from .search import findDhatus
from .textwin import wordOf

ALT_KEYS = {ord("S"): "box", ord("R"): "results", ord("D"): "details"}


class SearchPanel(wx.Panel):
    """The results of a search, the details of the selected result and the search box: a tab of the main
    window. It is kept when its tab closes, so Ctrl+D or Ctrl+K brings it back with its results."""

    historyKey = ""
    checkEvery = 1000           # milliseconds between looks at a background index that is not ready
    keep = True                 # closing the tab keeps the results

    def __init__(self, parent, main):
        self.title, self.prompt = self.names()
        super().__init__(parent)
        self.main = main
        self.host = main
        self.items = []              # [(line in the list, value)]
        self.query = ""
        self._waiting = False        # a search waits for the index to be ready
        self.returnTo = None         # the control that gets the focus back on Escape (None: the Explorer list)
        self._lastFocus = None
        # Created in the order Tab goes through them: results, details, search box, buttons.
        resultsLabel = wx.StaticText(self, label=_("&Results"))
        self.results = wx.ListBox(self, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        detailsLabel = wx.StaticText(self, label=_("&Details"))
        self.details = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        boxLabel = wx.StaticText(self, label=self.prompt)
        self.box = wx.ComboBox(self, choices=self.history(), style=wx.CB_DROPDOWN | wx.TE_PROCESS_ENTER)
        self.searchButton = wx.Button(self, label=_("Search"))
        self.state = wx.StaticText(self, label="")
        font = self.details.GetFont()
        font.SetPointSize(max(8, int(appstate.settings.option("fontSize") or font.GetPointSize())))
        for control in (self.results, self.details, self.box):
            control.SetFont(font)

        left = wx.BoxSizer(wx.VERTICAL)
        left.Add(resultsLabel, 0, wx.BOTTOM, 4)
        left.Add(self.results, 1, wx.EXPAND)
        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(detailsLabel, 0, wx.BOTTOM, 4)
        right.Add(self.details, 1, wx.EXPAND)
        middle = wx.BoxSizer(wx.HORIZONTAL)
        middle.Add(left, 2, wx.EXPAND | wx.RIGHT, 8)
        middle.Add(right, 3, wx.EXPAND)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.box, 1, wx.EXPAND | wx.RIGHT, 6)
        bottom.Add(self.searchButton, 0)
        self.buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._mnemonics = {}         # Alt+letter of a button: done here, before the menu bar takes the letter
        for label, handler in self.actions():
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, lambda e, h=handler: h())
            self.buttons.Add(button, 0, wx.RIGHT, 6)
            if "&" in label:
                self._mnemonics[ord(label[label.index("&") + 1].upper())] = handler
        close = wx.Button(self, wx.ID_CLOSE, label=_("Close the tab"))
        self.buttons.Add(close, 0)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(middle, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(boxLabel, 0, wx.LEFT | wx.RIGHT, 8)
        sizer.Add(bottom, 0, wx.EXPAND | wx.ALL, 8)
        sizer.Add(self.state, 0, wx.LEFT | wx.RIGHT, 8)
        sizer.Add(self.buttons, 0, wx.ALL, 8)
        self.SetSizer(sizer)

        self.box.Bind(wx.EVT_TEXT_ENTER, lambda e: self.search())
        self.searchButton.Bind(wx.EVT_BUTTON, lambda e: self.search())
        self.results.Bind(wx.EVT_LISTBOX, lambda e: self.showDetail())
        self.results.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.activate())
        close.Bind(wx.EVT_BUTTON, lambda e: self.close())
        ctxmenu.bind(self.results, self.resultMenu, onSelect=self.showDetail, run=self.main._run)
        ctxmenu.bind(self.details, self.detailMenu, run=self.main._run)
        self.Bind(wx.EVT_CHAR_HOOK, self._onKey)
        self.Bind(wx.EVT_CHILD_FOCUS, self._onChildFocus)
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda e: self._check(), self.timer)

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

    def openLabel(self):
        """What Enter does on the selected result, for its menu."""
        return _("&Open\tEnter")

    # ----- the menus of the Applications key -----

    def resultMenu(self):
        """The menu of the list of results: what the buttons and keys of the tab do with the selected one."""
        chosen = self.selectedValue() is not None
        index = self.results.GetSelection()
        return ([(self.openLabel(), self.activate, chosen), None]
                + [(label, handler, bool(self.items)) for label, handler in self.actions()]
                + [None, (_("&Copy this line\tCtrl+C"), lambda: copyAndSay(self.results.GetStringSelection()), chosen),
                   (_("Copy the details\tCtrl+Shift+C"), self.copyAll, bool(self.details.GetValue())), None,
                   (_("&Next result\tAlt+Down"), lambda: self.stepResult(1), 0 <= index < len(self.items) - 1),
                   (_("&Previous result\tAlt+Up"), lambda: self.stepResult(-1), index > 0)]
                + self._tabMenu())

    def detailMenu(self):
        """The menu of the details of a result."""
        index = self.results.GetSelection()
        selected = self.details.GetStringSelection()
        return [(_("&Copy the selected text\tCtrl+C"), lambda: copyAndSay(selected), bool(selected)),
                (_("Select &all\tCtrl+A"), self.details.SelectAll, bool(self.details.GetValue())),
                (_("Copy the details\tCtrl+Shift+C"), self.copyAll, bool(self.details.GetValue())), None,
                (_("Look up the word in the dictionaries\tCtrl+K"),
                 lambda: self.main.lookUp(word=wordOf(self.details), parent=self.details),
                 bool(wordOf(self.details))), None,
                (_("&Next result\tAlt+Down"), lambda: self.stepResult(1), 0 <= index < len(self.items) - 1),
                (_("&Previous result\tAlt+Up"), lambda: self.stepResult(-1), index > 0)] + self._tabMenu()

    def _tabMenu(self):
        return [None, (_("New &search\tAlt+S"), self._toBox), (_("&Close the tab\tCtrl+W"), self.close)]

    def _toBox(self):
        self.box.SetFocus()
        self.box.SelectAll()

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
        """Show the tab. With text, search it; without, the search box gets the focus (or the results
        of the last search, when there are some). Escape then goes back to returnTo (a control)."""
        self.returnTo = returnTo
        self.main.showTab(self, self.title)
        self._showState()
        if text:
            self.box.SetValue(text)
            self.search()
            return
        if self.items:
            self.results.SetFocus()
            wx.CallAfter(ui.message, f"{self.title}. {self.results.GetStringSelection()}")
        else:
            self.box.SetFocus()
            self.box.SelectAll()

    # ----- for the main window -----

    def restoreFocus(self):
        """F6 and Ctrl+Tab: the control that had the focus last, or the results, or the search box."""
        target = self._lastFocus
        if target is None or not target.IsShown():
            target = self.results if self.items else self.box
        target.SetFocus()

    def contains(self, window):
        while window is not None:
            if window is self:
                return True
            window = window.GetParent()
        return False

    def _onChildFocus(self, event):
        window = event.GetWindow()
        if window is not None and window is not self:
            self._lastFocus = window
        event.Skip()

    def close(self):
        self.host.closeTab(self)

    def leave(self):
        """Escape: back to where the tab was opened from (the reading tab, the Explorer list); the tab stays."""
        self.host.focusWindow(self.returnTo)

    def copySelection(self):
        focus = self.FindFocus()
        if focus is self.results:
            line = self.results.GetStringSelection()
            if line:
                copyAndSay(line)
            return
        if isinstance(focus, (wx.TextCtrl, wx.ComboBox)) and focus.GetStringSelection():
            copyAndSay(focus.GetStringSelection())
            return
        ui.message(_("Nothing selected."))

    def copyAll(self):
        copyAndSay(self.details.GetValue())

    def stepResult(self, direction):
        """The next (+1) or previous (-1) result, from the results or the details (Alt+Down, Alt+Up) or
        from anywhere in the tab (Ctrl+PageDown, Ctrl+PageUp). The details get the focus at their start,
        and the result and the start of its text are spoken at once, so one key press reads the next
        dictionary without going through the list."""
        if not self.items:
            ui.message(_("No results."))
            return
        index = self.results.GetSelection() + direction
        if not 0 <= index < len(self.items):
            ui.message(_("This is the last result.") if direction > 0 else _("This is the first result."))
            return
        self.results.SetSelection(index)
        self.showDetail()
        self.details.SetFocus()
        self.details.SetInsertionPoint(0)
        self.details.ShowPosition(0)
        line = self.results.GetStringSelection()
        first = next((l.strip() for l in self.details.GetValue().split("\n") if l.strip()), "")
        if len(first) > 160:
            first = first[:159] + "…"
        ui.message(f"{line}. {first}" if first and first != line else line)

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
        ctrl = event.ControlDown() and not event.AltDown()
        alt = event.AltDown() and not event.ControlDown()
        focus = self.FindFocus()
        if key == wx.WXK_ESCAPE and not event.HasAnyModifiers():
            if focus is self.box and _dropped(self.box):
                event.Skip()                 # Escape closes the open list of the box first
                return
            self.leave()
            return
        if ctrl and not event.ShiftDown() and key == ord("W"):
            self.close()
            return
        if alt and not event.ShiftDown() and key in ALT_KEYS:
            target = {"box": self.box, "results": self.results, "details": self.details}[ALT_KEYS[key]]
            target.SetFocus()
            if target is self.box:
                self.box.SelectAll()
            return
        if alt and not event.ShiftDown() and key in self._mnemonics:
            self._mnemonics[key]()
            return
        if alt and not event.ShiftDown() and key in (wx.WXK_DOWN, wx.WXK_UP) and focus in (self.details, self.results):
            self.stepResult(1 if key == wx.WXK_DOWN else -1)
            return
        if ctrl and not event.ShiftDown() and key in (wx.WXK_PAGEDOWN, wx.WXK_PAGEUP):
            self.stepResult(1 if key == wx.WXK_PAGEDOWN else -1)
            return
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and focus is self.results:
            self.activate()
            return
        event.Skip()


def _dropped(combo):
    try:
        return bool(combo.IsPopupShown())
    except (AttributeError, NotImplementedError):
        return False


class DhatuSearchPanel(SearchPanel):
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

    def openLabel(self):
        return _("Open the &main forms") + "\tEnter"

    def resultMenu(self):
        """Open the main forms is the first line already; the table and the prakriya need a form."""
        value = self.selectedValue()
        form = value is not None and value[0] == "form"
        entries = [entry for entry in super().resultMenu() if entry is None or entry[1] != self.openMain]
        return [entry if entry is None or entry[1] not in (self.openTable, self.prakriya)
                else (entry[0], entry[1], form) for entry in entries]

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
                               parent=self.main)

    def _leave(self, path, analysis, spoken):
        if analysis is not None:
            self.main.lastForm = (verbforms.path(analysis), analysis["cell"], self.query)
        self.main.goTo(path, speak=False)
        self.main.list.SetFocus()
        ui.message(spoken)

    def _onKey(self, event):
        if event.ControlDown() and not event.AltDown() and event.GetKeyCode() == ord("P"):
            self.prakriya()
            return
        super()._onKey(event)


class DictionaryPanel(SearchPanel):
    """Look a word up in all the dictionaries: a line for each dictionary that has it, its entries in the
    details. Sanskrit dictionaries come first, then Kannada, Hindi and English."""

    historyKey = "lookupHistory"

    def names(self):
        return _("Dictionaries"), _("&Search for a word (in Devanagari, Kannada or another script):")

    def actions(self):
        return [(_("Read all in the reading &tab"), self.readAll),
                (_("C&hoose the dictionaries..."), self.choose)]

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

    def openLabel(self):
        value = self.selectedValue()
        if value is not None and value[0] == "word":
            return _("&Look this word up") + "\tEnter"
        return _("&Go to its entries") + "\tEnter"

    def resultMenu(self):
        """Read all needs entries; the choice of the dictionaries is always possible."""
        found = bool(self.items) and self.items[0][1][0] == "dict"
        return [entry if entry is None or entry[1] not in (self.readAll, self.choose)
                else (entry[0], entry[1], found or entry[1] == self.choose) for entry in super().resultMenu()]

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
        self.main.showText(f"{self.query} - {_('Dictionaries')}", text, marks=marks, key="dictionaries-all",
                           returnTo=self.details)

    def choose(self):
        """Choose the dictionaries used in a look-up; the results are made again with them."""
        if self.main.chooseDictionaries() and self.query:
            self.box.SetValue(self.query)
            self.search()
