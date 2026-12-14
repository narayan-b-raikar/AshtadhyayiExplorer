# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The Explorer window: a list of items on the left, the details of the selected item on the right.

It works like Windows Explorer: Enter opens a folder (or an item in the reading window), Backspace goes
up, Alt+Left and Alt+Right go back and forward. Every command is in the menus with its key, and every
change of place is spoken through the screen reader.
"""

import os
import sys

import ui
import wx

from . import (NAME, VERSION, appstate, getdata, i18n, koshaindex, prakriya, search, searchwin, sections,
               verbforms)
from .common import copyAndSay, logError, openInBrowser, runAsync
from .forms import FormDialog, StepsDialog, askText, pickOne, showError, showInfo
from .nodes import resolve
from .textwin import TextFrame, wordOf
from .translit import SCRIPTS, toDevanagari

KEYS_HELP = """Keys of Ashtadhyayi Explorer

In the list
Enter: open a folder, go to a bookmark or search result, or read an item in the reading window
Backspace: up one level
Alt+Left, Alt+Right: back and forward
Alt+Home: the Home folder
Ctrl+PageDown, Ctrl+PageUp: the next or previous item in the same place. On a commentary such as
Kashika this goes to the same commentary on the next sutra; on a sutra, to the next sutra, also
across padas; on a table of verb forms or a krdanta, to the same one of the next dhatu.
Tab: between the list and the details box
Letters: jump to the items that start with the letter
Ctrl+I: where am I: the place, and the number of the item in the list
Ctrl+1 to Ctrl+6: the sutras, the dhatus, the noun forms, the krit suffixes, the ganapatha, the dictionaries

Going places
Ctrl+G: go to a sutra by number (1.1.1) or by its first words
Ctrl+D: the Dhatu search window. Type a dhatu (भू, or 01.0001, or a meaning such as "to go") or a verb
form (करोति, पठ्यते, पाठयति, पिपठिषति, पापठ्यते, भूतः) and press Enter. In Tab order the window has the
search box, the results, one per line, and the details of the selected result. The number of results and
the first one are said, and the details give the मुख्यरूपाणि (main forms) of the dhatu first, then the
table the form is in. Enter opens the main forms of the dhatu in the Explorer, from where the tables are
one step away; Alt+T opens the table of the form, Ctrl+P its prakriya. Alt+S, Alt+R and Alt+D go to the
search box, the results and the details. Escape hides the window, and Ctrl+D brings back its results.
Ctrl+P: the prakriya of a form, step by step. Select a table of verb forms or a krdanta (or find it
with Ctrl+D), press Ctrl+P and choose the form. Each line of the list is one step: the form as it stands,
then the number and the words of the sutra that made the change. Enter goes to that sutra (Alt+Left comes
back), Alt+C copies the whole prakriya, Escape closes. The prakriya is made on this computer by Vidyut,
the grammar engine of ashtadhyayi.com.
Ctrl+R: the sutras that the selected text refers to

Finding
Ctrl+E: search everywhere (sutras, dhatus, words, pratyaharas, ganas and more)
Ctrl+Shift+E: search the commentaries on the sutras
Ctrl+K: the Dictionaries window: look a word up in all the dictionaries. The search box, then a line for
each dictionary that has the word (Sanskrit first, then Kannada, Hindi and English), then the entries of the
selected dictionary. Enter on a dictionary goes to its entries; Alt+W shows all of them in the reading
window, where Alt+Down and Alt+Up go to the next or previous dictionary. A word that is not found gives
the words that start like it; Enter looks one up. In the details box and the reading window, Ctrl+K looks
up the word at the cursor (or the selected text). The words looked up before are in the list of the box.
Ctrl+F: show only the items of this list that have a text; Ctrl+Shift+F shows all again

Your own
Ctrl+B: add or remove a bookmark; Ctrl+Shift+B: show the bookmarks
Ctrl+N: write a study note on the selected item; Ctrl+Shift+N: show the notes

Reading
F4: the reading window. There Alt+Down and Alt+Up (or Ctrl+PageDown and Ctrl+PageUp) show the next
or previous item, Ctrl+F finds, F3 finds again, Ctrl+L goes to a line, Ctrl+K looks up the word at the
cursor, Ctrl+S saves, Escape closes.
Ctrl+C: copy the name of the item (in the details box: the selected text)
Ctrl+Shift+C: copy the whole text

Settings
Ctrl+Comma: settings (language of the menus, script of the texts, digits, font size)
View, Script: show the texts in Kannada, Telugu, Tamil, IAST and other scripts
File, Check for data updates: download new or changed texts of ashtadhyayi.com
"""

# Ctrl+1 to Ctrl+6: the sections used most
QUICK_SECTIONS = ("sutraani", "dhatu", "shabda", "krut", "ganapath", "kosha")


class MainFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title=NAME, size=(1100, 760))
        self.root = sections.build()
        self.current = self.root          # the folder shown in the list
        self.items = []                   # the nodes in the list (after the filter)
        self.filterText = ""
        self.back = []                    # [(folder path, selected key)]
        self.forward = []
        self.reader = None                # the reading window
        self.readerNode = None
        self._loading = False
        self._pending = None

        panel = wx.Panel(self)
        self.place = wx.StaticText(panel, label="")
        listLabel = wx.StaticText(panel, label=_("Items"))
        self.list = wx.ListBox(panel, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        detailLabel = wx.StaticText(panel, label=_("Details"))
        self.details = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.applyFont()

        left = wx.BoxSizer(wx.VERTICAL)
        left.Add(listLabel, 0, wx.LEFT | wx.TOP, 6)
        left.Add(self.list, 1, wx.EXPAND | wx.ALL, 6)
        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(detailLabel, 0, wx.LEFT | wx.TOP, 6)
        right.Add(self.details, 1, wx.EXPAND | wx.ALL, 6)
        columns = wx.BoxSizer(wx.HORIZONTAL)
        columns.Add(left, 2, wx.EXPAND)
        columns.Add(right, 3, wx.EXPAND)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.place, 0, wx.ALL, 6)
        sizer.Add(columns, 1, wx.EXPAND)
        panel.SetSizer(sizer)

        self.CreateStatusBar()
        ui.sink = self._status
        self.SetMenuBar(self.makeMenus())
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self.showDetail())
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.openSelected())
        self.Bind(wx.EVT_CLOSE, self.onClose)
        # Coming back from another program (Alt+Tab) puts the focus where it was: the list or the details.
        self._lastFocus = self.list
        for ctrl in (self.list, self.details):
            ctrl.Bind(wx.EVT_SET_FOCUS, lambda e, c=ctrl: (setattr(self, "_lastFocus", c), e.Skip()))
        self.Bind(wx.EVT_ACTIVATE, self._onActivate)

        self.Centre()
        self.Show()
        start = appstate.settings.option("lastPath") if appstate.settings.option("rememberPlace") else ""
        if start:
            self.goTo(start, record=False)
        else:
            self.openFolder(self.root, record=False, speak=False)
        self.list.SetFocus()
        if getdata.missing():
            wx.CallAfter(lambda: getdata.check(self, self._dataDownloaded, firstRun=True))
        else:
            verbforms.prepare()         # the index of verb forms, in the background
            koshaindex.prepare()        # then the index of the dictionaries
            self._updateTimer = wx.CallLater(4000, self._checkAtStart)

    def _onActivate(self, event):
        event.Skip()
        if event.GetActive() and self.IsEnabled():
            wx.CallAfter(self._restoreFocus)

    def _restoreFocus(self):
        try:
            if self.IsActive() and wx.Window.FindFocus() not in (self.list, self.details):
                (self._lastFocus or self.list).SetFocus()
        except RuntimeError:
            pass

    def _checkAtStart(self):
        """Once a day, when the program starts: look for new or changed texts of ashtadhyayi.com without
        a word, and ask only when there are some (Settings, Check for new texts when the program starts)."""
        import datetime
        settings = appstate.settings
        today = datetime.date.today().isoformat()
        if not settings.option("checkUpdatesAtStart") or settings.option("lastUpdateCheck") == today:
            return
        settings.set("lastUpdateCheck", today)
        getdata.check(self, self._dataDownloaded, quiet=True)

    # ----- menus -----

    def makeMenus(self):
        bar = wx.MenuBar()
        self._add(bar, _("&File"), [
            (_("Check for &data updates..."), self.checkUpdates),
            (_("Open the &data folder"), self.openDataFolder), None,
            (_("E&xit\tAlt+F4"), self.Close)])
        self._add(bar, _("&Go"), [
            (_("&Open\tEnter"), self.openSelected),
            (_("&Up one level\tBackspace"), self.up),
            (_("&Back\tAlt+Left"), self.goBack), (_("&Forward\tAlt+Right"), self.goForward),
            (_("&Home\tAlt+Home"), self.goHome), None,
            (_("&Next in the same place\tCtrl+PgDn"), lambda: self.step(1)),
            (_("&Previous in the same place\tCtrl+PgUp"), lambda: self.step(-1)), None,
            (_("Go to &sutra...\tCtrl+G"), self.goToSutra), (_("&Dhatu search...\tCtrl+D"), self.goToDhatu),
            (_("Pra&kriya of a form...\tCtrl+P"), self.showPrakriya),
            (_("&References in the text...\tCtrl+R"), self.showReferences), None,
            (_("&Where am I\tCtrl+I"), self.whereAmI)])
        sectionsMenu = self._add(bar, _("&Sections"), [])
        for number, key in enumerate(QUICK_SECTIONS, start=1):
            item = sectionsMenu.Append(wx.ID_ANY, f"{self._sectionTitle(key)}\tCtrl+{number}")
            self.Bind(wx.EVT_MENU, lambda e, k=key: self._run(lambda: self.goSection(k)), item)
        self._add(bar, _("F&ind"), [
            (_("&Search everywhere...\tCtrl+E"), self.searchEverywhere),
            (_("Search the &commentaries...\tCtrl+Shift+E"), self.searchCommentaries),
            (_("&Dictionaries...\tCtrl+K"), self.lookUp), None,
            (_("&Filter this list...\tCtrl+F"), self.filterList),
            (_("&Clear the filter\tCtrl+Shift+F"), self.clearFilter)])
        self._add(bar, _("&Bookmarks"), [
            (_("&Add or remove bookmark\tCtrl+B"), self.toggleBookmark),
            (_("&Show bookmarks\tCtrl+Shift+B"), lambda: self.goTo("bookmarks", inside=True))])
        self._add(bar, _("&Notes"), [
            (_("&Write a note...\tCtrl+N"), self.writeNote),
            (_("&Show notes\tCtrl+Shift+N"), lambda: self.goTo("notes", inside=True))])
        view = self._add(bar, _("&View"), [
            (_("&Reading window\tF4"), self.openReader),
            (_("&Copy the text\tCtrl+Shift+C"), self.copyText),
            (_("Copy the &name\tCtrl+C"), self.copyName),
            (_("Open on the &website"), self.openWebsite), None])
        scripts = wx.Menu()
        current = appstate.settings.option("script")
        for code, name in SCRIPTS:
            item = scripts.AppendRadioItem(wx.ID_ANY, name)
            item.Check(code == current)
            self.Bind(wx.EVT_MENU, lambda e, c=code: self.setScript(c), item)
        view.AppendSubMenu(scripts, _("&Script"))
        digits = view.AppendCheckItem(wx.ID_ANY, _("&Western digits (0-9)"))
        digits.Check(bool(appstate.settings.option("westernDigits")))
        self.Bind(wx.EVT_MENU, lambda e: self.setDigits(e.IsChecked()), digits)
        view.AppendSeparator()
        item = view.Append(wx.ID_ANY, _("&Settings...\tCtrl+,"))
        self.Bind(wx.EVT_MENU, lambda e: self.openSettings(), item)
        self._add(bar, _("&Tools"), [(_("Open the &error log"), self.openErrorLog)])
        self._add(bar, _("&Help"), [(_("&Keys\tF1"), self.showKeys), (_("&About"), self.showAbout)])
        return bar

    def _add(self, bar, title, entries):
        menu = wx.Menu()
        for entry in entries:
            if entry is None:
                menu.AppendSeparator()
                continue
            item = menu.Append(wx.ID_ANY, entry[0])
            self.Bind(wx.EVT_MENU, lambda e, h=entry[1]: self._run(h), item)
        bar.Append(menu, title)
        return menu

    def _run(self, handler):
        try:
            handler()
        except Exception as error:      # keep the program alive; show and log the problem
            logError(f"{type(error).__name__}: {error}", withTrace=True)
            showError(self, _("Unexpected error: {err}").format(err=error))

    def _status(self, text):
        try:
            self.SetStatusText(text.split("\n", 1)[0])
        except RuntimeError:
            pass

    def applyFont(self):
        size = max(8, min(40, int(appstate.settings.option("fontSize") or 12)))
        for ctrl in (self.list, self.details):
            font = ctrl.GetFont()
            font.SetPointSize(size)
            ctrl.SetFont(font)

    # ----- the list -----

    def selected(self):
        index = self.list.GetSelection()
        if 0 <= index < len(self.items):
            return self.items[index]
        return None

    def sayEmpty(self):
        """A command on an empty list says why nothing happened."""
        if self.filterText:
            ui.message(_("No item has {text}. Ctrl+Shift+F shows all.").format(text=self.filterText))
        else:
            ui.message(_("This list is empty."))

    def openFolder(self, node, select=None, record=True, speak=True):
        """Show the children of node in the list; select is the key of the child to select.

        A folder that is not made yet is made in the background (a big text can take a moment). A
        request made meanwhile waits and is done after it, so no key press is lost."""
        if self._loading:
            self._pending = (node, select, record, speak)
            return
        if not node.isLoaded():
            self._loading = True
            self._pending = None
            self.SetStatusText(_("Loading..."))
            ui.message(_("Loading..."))

            def done(result, error):
                self._loading = False
                pending, self._pending = self._pending, None
                if error:
                    showError(self, error)
                elif pending is None:
                    self._show(node, select, record, speak)
                if pending is not None:
                    self.openFolder(*pending)
            runAsync(self, node.children, done)
            return
        self._show(node, select, record, speak)

    def _show(self, node, select, record, speak):
        if record and node is not self.current:
            here = self.selected()
            self.back.append((self.current.path, here.key if here else None))
            self.forward.clear()
        self.current = node
        self.filterText = ""
        self.fillList(select)
        if speak and appstate.settings.option("speakOnOpen"):
            here = self.selected()
            spoken = f"{node.title}, {self.countText(len(self.items))}"
            ui.message(f"{spoken}. {here.title}" if here else f"{spoken}.")

    def countText(self, count):
        if count == 0:
            return _("Empty")
        return _("1 item") if count == 1 else _("{n} items").format(n=count)

    def fillList(self, select=None):
        children = self.current.children()
        if self.filterText:
            needles = {self.filterText.lower(), toDevanagari(self.filterText).lower()}
            children = [c for c in children if any(n in c.title.lower() for n in needles)]
        self.items = children
        self.list.Set([c.title for c in children] or [])
        index = 0
        if select is not None:
            index = next((i for i, c in enumerate(children) if c.key == str(select)), 0)
        if children:
            self.list.SetSelection(index)
        place = " / ".join(n.title for n in self.current.ancestors()[1:] + [self.current]) or _("Home")
        self.place.SetLabel(place)
        self.SetTitle(f"{self.current.title or _('Home')} - {NAME}")
        self.showDetail()

    def showDetail(self):
        node = self.selected()
        if node is None:
            self.details.SetValue(self.current.detail() if self.current.parent else "")
            self.SetStatusText(self.countText(0))
            return
        try:
            text = self.detailText(node)
        except Exception as error:
            logError(f"Detail of {node.path}: {error}", withTrace=True)
            text = _("Unexpected error: {err}").format(err=error)
        self.details.SetValue(text)
        self.details.SetInsertionPoint(0)
        index = self.list.GetSelection() + 1
        self.SetStatusText(f"{index} / {len(self.items)}")

    def detailText(self, node):
        """The detail of a node, with the study note on it; a bookmark or result shows its place."""
        target = node
        if node.target:
            found, exact = resolve(self.root, node.target)
            if exact:
                target = found
        text = target.detail()
        note = appstate.userdata.note(target.path)
        if note:
            text += f"\n\n{_('Your note')}:\n{note}"
        return text

    def fullTitle(self, node):
        """The title with the item it belongs to, for a place such as a commentary: '1.1.1 ... — Kashika'."""
        if node.key in sections.PLACES and node.parent is not None:
            names = [node.title]
            parent = node.parent
            while parent.key in sections.PLACES and parent.parent is not None:
                names.insert(0, parent.title)       # dhatu — णिजन्तम् — कर्तरि प्रयोगः — लट् परस्मैपदम्
                parent = parent.parent
            return " — ".join([parent.title] + names)
        return node.title

    # ----- moving -----

    def openSelected(self):
        node = self.selected()
        if node is None:
            self.sayEmpty()
            return
        if node.target:
            self.goTo(node.target)
        elif node.isFolder:
            self.openFolder(node)
        else:
            self.openReader()

    def up(self):
        if self.current.parent is None:
            ui.message(_("Top level."))
            return
        self.openFolder(self.current.parent, select=self.current.key)

    def goHome(self):
        self.openFolder(self.root)

    def goBack(self):
        self._history(self.back, self.forward)

    def goForward(self):
        self._history(self.forward, self.back)

    def _history(self, source, other):
        if not source:
            ui.message(_("No more history."))
            return
        path, key = source.pop()
        here = self.selected()
        other.append((self.current.path, here.key if here else None))
        node, _exact = resolve(self.root, path)
        self.openFolder(node, select=key, record=False)

    def goTo(self, path, record=True, inside=False, speak=True):
        """Show the place of path: its folder, with it selected (inside: open it as a folder)."""
        node, exact = resolve(self.root, path)
        if not exact:
            ui.message(_("Not found."))
        if node.parent is None or (inside and node.isFolder):
            self.openFolder(node, record=record, speak=speak)
        else:
            self.openFolder(node.parent, select=node.key, record=record, speak=speak)

    def step(self, direction):
        node = self.selected() or self.current
        found = sections.neighbour(node, direction)
        if found is None:
            ui.message(_("No more items."))
            return
        self.goTo(found.path, record=False, speak=False)
        ui.message(self.fullTitle(found))

    # ----- going places -----

    def goToSutra(self):
        text = askText(self, _("Sutra number (for example 1.1.1)"), _("Go to sutra"))
        if not text:
            return
        found = search.findSutras(text)
        if not found:
            ui.message(_("Not found."))
            showInfo(self, _("No sutra matches {text}.").format(text=text))
            return
        if len(found) > 1:
            choice = pickOne(self, _("{n} sutras match. Choose one:").format(n=len(found)),
                             [sections.sutraLabel(s) for s in found])
            if choice is None:
                return
            found = [found[choice]]
        path = sections.sutraPath(found[0])
        here = self.selected()
        if here is not None and here.key in sections.PLACES and search.sidOf(here.path):
            place, exact = resolve(self.root, f"{path}/{here.key}")
            if exact:                     # reading a commentary: stay in the same commentary
                path = place.path
        self.goTo(path)

    def goToDhatu(self):
        """The Dhatu search window: find a dhatu by its root, number or meaning, or by one of its forms
        (पठति is पठ्, लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्). Enter opens its main forms here."""
        self._searchWindow("dhatuWindow", searchwin.DhatuSearchFrame).open(returnTo=self)

    def _searchWindow(self, name, kind):
        window = getattr(self, name, None)
        if window is None:
            window = kind(self)
            setattr(self, name, window)
        return window

    def showPrakriya(self, path=None, preselect=None, parent=None, afterGo=None):
        """The prakriya of one form of the selected table or krdanta, step by step with the sutras.
        path: the table instead of the selected item; preselect: (cell, form) to start the list at;
        parent: the window the dialogs belong to; afterGo: called before going to the sutra of a step."""
        parent = parent or self
        if path is None:
            node = self.selected()
            path = (node.target or node.path) if node is not None else ""
            last = getattr(self, "lastForm", None)
            if prakriya.placeOf(path) is None and last and path.endswith("/summary") \
                    and last[0].startswith(path[:-len("summary")]):
                path = last[0]           # on the main forms of a dhatu found with Ctrl+D: the form found
        if preselect is None:
            last = getattr(self, "lastForm", None)
            preselect = (last[1], last[2]) if last and last[0] == path else None
        if prakriya.placeOf(path) is None:
            ui.message(_("No form selected."))
            showInfo(parent, _("Select a table of verb forms (such as लट् परस्मैपदम्) or a krdanta (such as क्त) of a "
                               "dhatu, then press Ctrl+P. Ctrl+D finds the place of a form such as पठति."))
            return
        reason = prakriya.available()
        if reason:
            showError(parent, reason)
            return
        forms = prakriya.formsOf(path)
        if not forms:
            ui.message(_("No forms here."))
            return
        # a krdanta starts at its first word (भूतः), not at the stem
        selection = next((i for i, (_label, _form, cell) in enumerate(forms) if cell in (1, 4)), 0)
        if preselect:
            wantedCell, text = preselect
            wanted = verbforms.normal(text)
            cells = [i for i, (_label, form, cell) in enumerate(forms) if cell == wantedCell or wantedCell == 15]
            selection = next((i for i in cells if verbforms.normal(forms[i][1]) == wanted), cells[0] if cells else 0)
        if len(forms) > 1:
            choice = pickOne(parent, _("Prakriya of which form?"), [appstate.show(label) for label, _f, _c in forms],
                             selection=selection, title=_("Prakriya"))
            if choice is None:
                return
            selection = choice
        label, form, cell = forms[selection]
        def work():
            try:
                return prakriya.derive(path, form, cell)
            except prakriya.PrakriyaError as problem:      # a reason for the user, not a fault
                return problem

        runAsync(self, work,
                 lambda result, error: self._prakriyaMade(label, form, result, error, parent, afterGo))

    def _prakriyaMade(self, label, form, result, error, parent=None, afterGo=None):
        parent = parent or self
        if error:
            showError(parent, error)
            return
        if isinstance(result, prakriya.PrakriyaError):
            showError(parent, str(result))
            return
        lines = prakriya.lines(result)
        steps = sum(len(item[1]) for item in result)
        found = any(prakriya.clean(text) == prakriya.clean(form) for text, _steps in result)
        intro = _("{label}: {n} steps. Enter goes to the sutra of the step, Escape closes.").format(
            label=appstate.show(label), n=appstate.num(steps))
        if not found:
            intro = _("The grammar engine gives {forms}, not {form}.").format(
                forms=", ".join(appstate.show(text) for text, _s in result), form=appstate.show(form)) + " " + intro
        dlg = StepsDialog(parent, f"{_('Prakriya')}: {appstate.show(form)}", intro, lines)
        try:
            dlg.ShowModal()
            target = dlg.target
        finally:
            dlg.Destroy()
        if target:
            if afterGo:
                afterGo()
            self.Raise()
            self.goTo(target)
            self.list.SetFocus()

    def showReferences(self):
        node = self.selected()
        if node is None:
            self.sayEmpty()
            return
        refs = search.references(self.detailText(node))
        if not refs:
            ui.message(_("This text refers to no sutra."))
            return
        choice = pickOne(self, _("{n} sutras are named in this text. Go to:").format(n=len(refs)),
                         [label for label, _path in refs], title=_("References"))
        if choice is not None:
            self.goTo(refs[choice][1])

    # ----- finding -----

    def _showResults(self, title, results):
        sections.results = results
        sections.resultsTitle = title
        self.root.reset()
        if not results:
            ui.message(_("Not found."))
            showInfo(self, _("Nothing was found for {text}.").format(text=title))
            return
        self.goTo("results", inside=True)
        ui.message(_("{n} found.").format(n=len(results)) + " " + self.items[0].title if self.items else "")

    def searchEverywhere(self):
        text = askText(self, _("Search for (a sutra, dhatu, word or meaning)"), _("Search everywhere"))
        if not text:
            return
        ui.message(_("Searching..."))
        runAsync(self, lambda: search.everywhere(text), lambda result, error:
                 showError(self, error) if error else self._showResults(text, result))

    def searchCommentaries(self):
        names = [_("All the commentaries")] + [sections.section(s, e) for _k, _p, s, e in sections.COMMENTARIES]
        with FormDialog(self, _("Search the commentaries"),
                        [("text", "text", _("Search for"), ""), ("which", "choice", _("In"), 0, names)],
                        okLabel=_("Search")) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            values = dlg.values()
        text, which = values["text"].strip(), values["which"]
        if not text:
            return
        keys = None if which <= 0 else {sections.COMMENTARIES[which - 1][0]}
        ui.message(_("Searching..."))
        runAsync(self, lambda: search.commentaries(text, keys), lambda result, error:
                 showError(self, error) if error else self._showResults(text, result))

    def lookUp(self, word=None, default=None, parent=None):
        """The Dictionaries window. word (or default, from the details box or the reading window) is looked
        up at once; without one the window shows the word at the cursor of the details box in its search box,
        or its last results. Escape goes back to the window it was opened from (parent)."""
        window = self._searchWindow("dictionaryWindow", searchwin.DictionaryFrame)
        word = (word or default or "").strip() or None
        if word is None and self.FindFocus() is self.details:
            word = wordOf(self.details).strip() or None
        if word is None:
            node = self.selected()
            if node is not None and node.kind == "shabda" and not window.items:
                window.box.SetValue(sections.shabdaIndex().get(node.key, {}).get("word", ""))
        window.open(word, returnTo=parent or self)

    def filterList(self):
        text = askText(self, _("Show only the items that have this text"), _("Filter"), default=self.filterText)
        if text is None:
            return
        self.filterText = text.strip()
        self.fillList()
        ui.message(_("{n} of {total}").format(n=len(self.items), total=len(self.current.children())))

    def clearFilter(self):
        here = self.selected()
        self.filterText = ""
        self.fillList(here.key if here else None)
        ui.message(self.countText(len(self.items)))

    # ----- where am I, and the main sections -----

    def whereAmI(self):
        """Say the place (the folders from Home) and the number of the selected item in the list."""
        place = " / ".join(n.title for n in self.current.ancestors()[1:] + [self.current]) or _("Home")
        node = self.selected()
        if node is None:
            ui.message(f"{place}. {self.countText(0)}")
            return
        number = _("{i} of {n}").format(i=self.list.GetSelection() + 1, n=len(self.items))
        filtered = _("Filter: {text}.").format(text=self.filterText) if self.filterText else ""
        ui.message(f"{place}. {self.fullTitle(node)}, {number}. {filtered}".strip())

    def _sectionTitle(self, key):
        node = self.root.child(key) if self.root.isLoaded() else None
        if node is not None:
            return node.title
        return {"sutraani": _("Sutras"), "dhatu": _("Dhatus"), "shabda": _("Noun forms"),
                "krut": _("Krit suffixes"), "ganapath": _("Ganapatha"), "kosha": _("Dictionaries")}.get(key, key)

    def goSection(self, key):
        if self.root.child(key) is None:
            ui.message(_("This section is not on this computer. Use File, Check for data updates."))
            return
        self.goTo(key, inside=True)

    # ----- bookmarks and notes -----

    def toggleBookmark(self):
        node = self.selected() or self.current
        path, title = node.path, None
        if node.target:              # a link (a bookmark, a note, a sutra in a list): its own place
            found, exact = resolve(self.root, node.target)
            path = node.target
            title = self.fullTitle(found) if exact else node.title
        if node.parent is None or not path:
            ui.message(_("This item cannot be bookmarked."))
            return
        if appstate.userdata.isBookmarked(path):
            appstate.userdata.removeBookmark(path)
            ui.message(_("Bookmark removed."))
        else:
            appstate.userdata.addBookmark(path, title or self.fullTitle(node))
            ui.message(_("Bookmark added."))
        self._resetOwn("bookmarks")

    def writeNote(self):
        node = self.selected() or self.current
        if node.target:
            found, exact = resolve(self.root, node.target)
            if exact:
                node = found
        if node.parent is None:
            return
        text = askText(self, _("Note on {item} (Ctrl+Enter saves)").format(item=self.fullTitle(node)),
                       _("Write a note"), default=appstate.userdata.note(node.path), multiline=True)
        if text is None:
            return
        appstate.userdata.setNote(node.path, self.fullTitle(node), text)
        ui.message(_("Saved."))
        self._resetOwn("notes")
        self.showDetail()

    def _resetOwn(self, key):
        folder = self.root.child(key)
        if folder is not None:
            folder.reset()
        if self.current.key == key and self.current.parent is self.root:
            here = self.selected()
            self.fillList(here.key if here else None)

    # ----- reading and copying -----

    def showText(self, title, text, marks=None):
        holder = []
        frame = TextFrame(self, title, text, fontSize=appstate.settings.option("fontSize"), marks=marks,
                          lookUp=lambda word: self.lookUp(default=word, parent=holder[0] if holder else self))
        holder.append(frame)
        return frame

    def openReader(self):
        node = self.selected()
        if node is None:
            self.sayEmpty()
            return
        if node.target:
            found, exact = resolve(self.root, node.target)
            node = found if exact else node
        self.readerNode = node
        title, text = self.fullTitle(node), self.detailText(node)
        if self.reader:
            try:
                self.reader.show(title, text)
                self.reader.Raise()
                return
            except RuntimeError:
                self.reader = None
        self.reader = TextFrame(self, title, text, step=self._readStep, fontSize=appstate.settings.option("fontSize"),
                                lookUp=lambda word: self.lookUp(default=word, parent=self.reader))
        self.reader.Bind(wx.EVT_CLOSE, self._readerClosed)

    def _readStep(self, direction):
        found = sections.neighbour(self.readerNode, direction)
        if found is None:
            return None
        self.readerNode = found
        self.goTo(found.path, record=False, speak=False)      # the Explorer follows, so closing the window lands there
        return self.fullTitle(found), self.detailText(found)

    def _readerClosed(self, event):
        self.reader = None
        event.Skip()
        wx.CallAfter(self._focusList)

    def _focusList(self):
        try:
            self.Raise()
            self.list.SetFocus()
        except RuntimeError:
            pass

    def copyText(self):
        node = self.selected()
        if node is None:
            self.sayEmpty()
        else:
            copyAndSay(self.detailText(node))

    def copyName(self):
        if self.FindFocus() is self.details and self.details.GetStringSelection():
            copyAndSay(self.details.GetStringSelection())
            return
        node = self.selected()
        if node is not None:
            copyAndSay(self.fullTitle(node))

    def openWebsite(self):
        node = self.selected() or self.current
        while node is not None and not node.url and node.parent is not None:
            node = node.parent
        openInBrowser(node.url if node is not None else None)

    # ----- settings -----

    def rebuild(self, menus=False):
        """Make the tree again (after a change of script or a data update) and stay in the same place."""
        here = self.selected()
        path = here.path if here else self.current.path
        self.root = sections.build()
        self.back.clear()
        self.forward.clear()
        if menus:
            self.SetMenuBar(self.makeMenus())
        self.applyFont()
        self.goTo(path, record=False, speak=False)

    def setScript(self, code):
        appstate.settings.set("script", code)
        self.rebuild()
        ui.message(dict(SCRIPTS).get(code, code))

    def setDigits(self, western):
        appstate.settings.set("westernDigits", bool(western))
        self.rebuild()

    def openSettings(self):
        settings = appstate.settings
        languages = [name for _code, name in i18n.LANGUAGES]
        languageIndex = next((i for i, (c, _n) in enumerate(i18n.LANGUAGES) if c == settings.option("language")), 0)
        scriptIndex = next((i for i, (c, _n) in enumerate(SCRIPTS) if c == settings.option("script")), 0)
        from . import lookup
        dictionaries = lookup.available()

        def validate(values):
            size = str(values["fontSize"]).strip()
            if not size.isdigit() or not 8 <= int(size) <= 40:
                return _("The font size is a number from 8 to 40.")
            return None

        fields = [("language", "choice", _("Language of menus"), languageIndex, languages),
                  ("script", "choice", _("Script of the texts"), scriptIndex, [n for _c, n in SCRIPTS]),
                  ("westernDigits", "check", _("Write numbers in Western digits (0-9)"), settings.option("westernDigits")),
                  ("rememberPlace", "check", _("Open where I left off"), settings.option("rememberPlace")),
                  ("speakOnOpen", "check", _("Speak the name of a folder when it opens"), settings.option("speakOnOpen")),
                  ("checkUpdatesAtStart", "check", _("Check for new texts of ashtadhyayi.com when the program starts "
                                                     "(once a day)"), settings.option("checkUpdatesAtStart")),
                  ("fontSize", "text", _("Font size"), str(settings.option("fontSize"))),
                  ("dictionaries", "checklist", _("Dictionaries to search with Ctrl+K (Space turns one on or off)"),
                   [i for i, d in enumerate(dictionaries) if d[4]],
                   [f"{appstate.show(lookup.L(d[2], d[3]) if d[3] else d[2])}, {lookup.languageName(d[1])}"
                    for d in dictionaries])]
        with FormDialog(self, _("Settings"), fields, validate=validate) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            values = dlg.values()
        language = i18n.LANGUAGES[values["language"]][0]
        changedLanguage = language != settings.option("language")
        settings["language"] = language
        settings["script"] = SCRIPTS[values["script"]][0]
        for key in ("westernDigits", "rememberPlace", "speakOnOpen", "checkUpdatesAtStart"):
            settings[key] = bool(values[key])
        settings["fontSize"] = int(str(values["fontSize"]).strip())
        checked = set(values["dictionaries"])
        before = [d[0] for d in dictionaries if d[4]]
        settings["dictionaries"] = {d[0]: i in checked for i, d in enumerate(dictionaries)}
        settings.save()
        lookup.refresh()
        if [d[0] for i, d in enumerate(dictionaries) if i in checked] != before:
            koshaindex.forget()         # the index of the dictionaries is made again, in the background
            koshaindex.prepare()
        if changedLanguage:
            i18n.install(language)
        self.rebuild(menus=True)
        ui.message(_("Saved."))

    # ----- files and folders -----

    def openDataFolder(self):
        _openPath(appstate.dataDir)

    def openErrorLog(self):
        path = appstate.dataDir / "errors.log"
        if not path.exists():
            showInfo(self, _("No errors have been logged."))
            return
        _openPath(path)

    def checkUpdates(self):
        getdata.check(self, self._dataDownloaded)

    def _dataDownloaded(self, changed):
        if changed:
            verbforms.prepare()
            koshaindex.prepare()
            self.rebuild()
            ui.message(self.current.title or _("Home"))

    # ----- help -----

    def showKeys(self):
        self.showText(_("Keys"), _(KEYS_HELP))

    def showAbout(self):
        showInfo(self, _("{name} {version}\n\nAn accessible explorer for the texts of ashtadhyayi.com: the sutras of "
                         "Panini with their commentaries, the dhatus, word forms, dictionaries and more.\n\n"
                         "The texts are from ashtadhyayi.com (github.com/ashtadhyayi-com/data).\n"
                         "License: GNU General Public License v3.").format(name=NAME, version=VERSION),
                 title=_("About"))

    def onClose(self, event):
        try:
            here = self.selected()
            appstate.settings.set("lastPath", here.path if here else self.current.path)
        except Exception:
            logError("Could not save the place", withTrace=True)
        ui.sink = None
        self.closing = True
        timer = getattr(self, "_updateTimer", None)
        if timer is not None and timer.IsRunning():
            timer.Stop()
        for name in ("dhatuWindow", "dictionaryWindow"):
            window = getattr(self, name, None)
            if window is not None:
                try:
                    window.Destroy()
                except RuntimeError:
                    pass
        if self.reader:
            try:
                self.reader.Destroy()
            except RuntimeError:
                pass
        event.Skip()


def _openPath(path):
    path = str(path)
    if sys.platform == "win32":
        os.startfile(path)
    else:
        wx.LaunchDefaultApplication(path)
