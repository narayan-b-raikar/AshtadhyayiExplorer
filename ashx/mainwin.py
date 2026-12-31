# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The main window: the Explorer (a list of items and the details of the selected item) and, beside it,
the tabs: the reading tab, the Dhatu search, the Dictionaries and others.

Everything is in this one window, so Alt+Tab lists Ashtadhyayi Explorer once, as in Notebook Library:
F6 moves between the Explorer list and the open tab, Ctrl+Tab and Ctrl+Shift+Tab go to the next and
previous tab, Ctrl+W (or Escape in a reading tab) closes the tab.
The Explorer works like Windows Explorer: Enter opens a folder (or an item in the reading tab), Backspace
goes up, Alt+Left and Alt+Right go back and forward. Every command is in the menus with its key, the
Applications key opens a menu of what can be done with the selected item, and every change of place is
spoken through the screen reader.
"""

import datetime
import os
import sys

import ui
import wx

from . import (NAME, VERSION, appstate, backup, ctxmenu, exportwin, firststart, getdata, i18n, koshaindex, lookup, portable,
               prakriya, search, searchwin, sections, verbforms)
from .common import copyAndSay, logError, openInBrowser, runAsync
from .forms import ChecksDialog, FormDialog, StepsDialog, askText, confirm, pickOne, showError, showInfo
from .nodes import resolve
from .textwin import TextPanel, wordOf
from .i18n import L
from .translit import SCRIPTS, toDevanagari

KEYS_HELP = """Keys of Ashtadhyayi Explorer

One window
Everything opens in this window: the Explorer list on the left, and the reading tab, the Dhatu search, the
Dictionaries and the other tabs beside it.
F6: between the Explorer list and the open tab
Ctrl+Tab, Ctrl+Shift+Tab: the next or previous tab
Ctrl+W: close the tab (Escape closes a reading tab too). The Dhatu search and the Dictionaries keep their
results when their tab is closed: Ctrl+D or Ctrl+K brings them back.
Applications key, Shift+F10 or a right click: a menu of what can be done here. It opens in the list, the
details box, the reading tab, the results and the details of the Dhatu search and the Dictionaries, and in
the list of the steps of a prakriya.

In the list
Enter: open a folder, go to a bookmark or search result, or read an item in the reading tab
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
Ctrl+D: the Dhatu search tab. Type a dhatu (भू, or 01.0001, or a meaning such as "to go") or a verb
form (करोति, पठ्यते, पाठयति, पिपठिषति, पापठ्यते, भूतः) and press Enter. In Tab order the tab has the
results, one per line, the details of the selected result, then the search box for the next search. The
number of results and the first one are said, and the details give the मुख्यरूपाणि (main forms) of the
dhatu first, then the table the form is in. Enter opens the main forms of the dhatu in the Explorer, from
where the tables are one step away; Alt+T opens the table of the form, Ctrl+P its prakriya. Alt+S, Alt+R
and Alt+D go to the search box, the results and the details. Escape goes back to the Explorer list and
keeps the results; Ctrl+D or F6 comes back to them.
Ctrl+P: the prakriya of a form, step by step. Select a table of verb forms or a krdanta (or find it
with Ctrl+D), press Ctrl+P and choose the form. Each line of the list is one step: the form as it stands,
then the number and the words of the sutra that made the change. Enter goes to that sutra (Alt+Left comes
back), Alt+C copies the whole prakriya, Escape closes. The prakriya is made on this computer by Vidyut,
the grammar engine of ashtadhyayi.com.
Ctrl+R: the sutras that the selected text refers to

Finding
Ctrl+E: search everywhere (sutras, dhatus, words, pratyaharas, ganas and more)
Ctrl+Shift+E: search the commentaries on the sutras
Ctrl+K: the Dictionaries tab: look a word up in the dictionaries, the Amarakosha, Halayudha and Vaijayanti
among them. A line for each dictionary that has the word (Sanskrit first, then Kannada, Hindi and English),
the entries of the selected dictionary, then the search box: after reading the entries, Tab goes to the box
for the next word (Alt+S goes there from anywhere in the tab). Enter on a dictionary goes to its entries.
Alt+Down and Alt+Up (in the list or the entries), or Ctrl+PageDown and Ctrl+PageUp (anywhere in the tab),
go to the next or previous dictionary: its entries get the focus and its name and first line are spoken.
Alt+T shows all of them in a reading tab.
A word in the Amarakosha is shown with its gender, meaning, synonyms and verse. A word that is not found
gives the words that start like it; Enter looks one up. In the details box and the reading tab, Ctrl+K
looks up the word at the cursor (or the selected text). The words looked up before are in the list of the
box. Alt+H (or View, Dictionaries to use) chooses the dictionaries: the German, French and Latin ones are
not used until they are chosen.
Ctrl+F: show only the items of this list that have a text; Ctrl+Shift+F shows all again

Your own
Ctrl+B: add or remove a bookmark; Ctrl+Shift+B: show the bookmarks
Ctrl+N: write a study note on the selected item; Ctrl+Shift+N: show the notes

Reading
F4: the reading tab. There Alt+Down and Alt+Up (or Ctrl+PageDown and Ctrl+PageUp) show the next
or previous item, Ctrl+F finds, F3 finds again, Ctrl+L goes to a line, Ctrl+K looks up the word at the
cursor, Ctrl+S saves, Escape or Ctrl+W closes the tab.
Ctrl+C: copy the name of the item (in the details box: the selected text)
Ctrl+Shift+C: copy the whole text

Word and PDF
Ctrl+Shift+S: export texts. Tick the texts, then the text itself and the commentaries you want, then choose a Word document
(for screen readers: the texts, chapters, sutras and commentaries are headings) or a PDF (for reading with the eyes and for
printing). Inside a text you can also choose only the adhyaya, pada, sutra or chapter you are in. The Siddhanta Kaumudi and
the Laghu Siddhanta Kaumudi are in the list in their own order too, with their commentaries. The file is in the script
chosen in View, Script. A PDF needs Microsoft Edge, which comes with Windows.

Settings
Ctrl+Comma: settings (language of the menus, script of the texts, digits, font size)
View, Script: show the texts in Kannada, Telugu, Tamil, IAST and other scripts
View, Dictionaries to use: choose the dictionaries of a look-up
File, Check for data updates: download new or changed texts of ashtadhyayi.com

Portable
Everything of yours is in the folder data, next to the program: notes, bookmarks, settings and the downloaded texts. A
portable copy can be moved to any folder or USB drive; move or copy its whole folder while it is closed. File, Bring
notes and settings from another copy: choose the folder of the other copy. Help, About says where your files are.

Backup
File, Save a backup: one file with your notes, bookmarks and settings. File, Bring back a backup: on another computer,
or after a loss. A copy of the notes and bookmarks is also kept every day by itself, in the folder data, backups.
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
        self.reader = None                # the reading tab
        self.readerNode = None
        self.textTabs = {}                # other text tabs by name (the keys, all the dictionaries of a look-up)
        self.closing = False
        self._loading = False
        self._pending = None

        panel = wx.Panel(self)
        self.panel = panel
        self.place = wx.StaticText(panel, label="")
        listLabel = wx.StaticText(panel, label=_("Items"))
        self.list = wx.ListBox(panel, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        detailLabel = wx.StaticText(panel, label=_("Details"))
        self.details = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        # the open tabs, beside the Explorer; shown when the first one opens
        self.tabs = wx.Notebook(panel)
        self.tabs.Hide()
        for control in (self.list, self.details):     # long lines must not push the tabs out of a small screen
            control.SetMinSize((160, 80))
        self.applyFont()

        left = wx.BoxSizer(wx.VERTICAL)
        left.Add(listLabel, 0, wx.LEFT | wx.TOP, 6)
        left.Add(self.list, 1, wx.EXPAND | wx.ALL, 6)
        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(detailLabel, 0, wx.LEFT | wx.TOP, 6)
        right.Add(self.details, 1, wx.EXPAND | wx.ALL, 6)
        # the list and the details side by side, or one above the other while tabs are open
        self.columns = wx.BoxSizer(wx.HORIZONTAL)
        self.columns.Add(left, 2, wx.EXPAND)
        self.columns.Add(right, 3, wx.EXPAND)
        explorer = wx.BoxSizer(wx.VERTICAL)
        explorer.Add(self.place, 0, wx.ALL, 6)
        explorer.Add(self.columns, 1, wx.EXPAND)
        outer = wx.BoxSizer(wx.HORIZONTAL)
        outer.Add(explorer, 2, wx.EXPAND)
        outer.Add(self.tabs, 3, wx.EXPAND | wx.ALL, 6)
        panel.SetSizer(outer)

        self.CreateStatusBar()
        ui.sink = self._status
        self.SetMenuBar(self.makeMenus())
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self.showDetail())
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.openSelected())
        ctxmenu.bind(self.list, self.itemMenu, onSelect=self.showDetail, run=self._run)
        ctxmenu.bind(self.details, self.detailMenu, run=self._run)
        ctxmenu.bind(self.tabs, self.tabMenu, run=self._run)
        self.Bind(wx.EVT_CHAR_HOOK, self._onKey)
        self.Bind(wx.EVT_CLOSE, self.onClose)
        # Coming back from another program (Alt+Tab) puts the focus where it was: the list, the details
        # or a place in a tab.
        self._lastFocus = self.list
        self.Bind(wx.EVT_CHILD_FOCUS, self._onChildFocus)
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

    def _onChildFocus(self, event):
        event.Skip()
        window = event.GetWindow()
        if window is not None and window is not self:
            self._lastFocus = window

    def _restoreFocus(self):
        """Only when the focus is nowhere in this window (Windows can leave it on the frame itself)."""
        try:
            if not self.IsActive():
                return
            focus = wx.Window.FindFocus()
            if focus is not None and focus is not self and focus.GetTopLevelParent() is self:
                return
            target = self._lastFocus
            if target is None or not target or target.GetTopLevelParent() is not self or not target.IsShownOnScreen():
                target = self.list
            target.SetFocus()
        except RuntimeError:
            pass

    def _checkAtStart(self):
        """Once a day, when the program starts: look for new or changed texts of ashtadhyayi.com without
        a word, and ask only when there are some (Settings, Check for new texts when the program starts)."""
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
            (_("Check for &data updates..."), self.checkUpdates), None,
            (_("&Export to Word or PDF...\tCtrl+Shift+S"), self.exportTexts), None,
            (_("&Save a backup..."), self.saveBackup),
            (_("&Bring back a backup..."), self.restoreBackup),
            (_("Bring notes and settings from another &copy..."), self.bringFromCopy),
            (_("Open the &data folder"), self.openDataFolder), None,
            (_("E&xit\tAlt+F4"), self.Close)])
        self._add(bar, _("&Go"), [
            (_("&Open (Enter)"), self.openSelected),
            (_("&Up one level (Backspace)"), self.up),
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
            (_("&Reading tab\tF4"), self.openReader),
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
        item = view.Append(wx.ID_ANY, _("&Dictionaries to use..."))
        self.Bind(wx.EVT_MENU, lambda e: self._run(self.chooseDictionaries), item)
        item = view.Append(wx.ID_ANY, _("&Settings...\tCtrl+,"))
        self.Bind(wx.EVT_MENU, lambda e: self._run(self.openSettings), item)
        self._add(bar, _("T&abs"), [
            (_("Between the list and the tab (F6)"), self.switchPane),
            (_("Next tab (Ctrl+Tab)"), lambda: self.cycleTab(1)),
            (_("Previous tab (Ctrl+Shift+Tab)"), lambda: self.cycleTab(-1)),
            (_("&Close the tab\tCtrl+W"), self.closeCurrentTab)])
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

    # ----- the menus of the Applications key -----

    def itemMenu(self):
        """The menu of the Explorer list: what fits the selected item. An empty list has the moves."""
        node = self.selected()
        moves = [(_("&Up one level (Backspace)"), self.up, self.current.parent is not None),
                 (_("&Back\tAlt+Left"), self.goBack, bool(self.back)), None,
                 (_("&Filter this list...\tCtrl+F"), self.filterList),
                 (_("&Clear the filter\tCtrl+Shift+F"), self.clearFilter, bool(self.filterText))]
        if node is None:
            return moves
        opens = node.isFolder or bool(node.target)
        return [(_("&Open (Enter)"), self.openSelected) if opens else None,
                (_("&Reading tab\tF4"), self.openReader),
                (_("Open on the &website"), self.openWebsite, self._hasPage(node)), None] + self._aboutItem(node) + [
                None, (_("Copy the &name\tCtrl+C"), lambda: copyAndSay(self.fullTitle(node))),
                (_("&Copy the text\tCtrl+Shift+C"), lambda: copyAndSay(self.detailText(node))),
                (_("&Export to Word or PDF...\tCtrl+Shift+S"), self.exportTexts), None] + moves

    def detailMenu(self):
        """The menu of the details box: its text, the word at the cursor, and the item it is about."""
        node = self.selected()
        selected = self.details.GetStringSelection()
        word = wordOf(self.details)
        entries = [(_("&Copy the selected text\tCtrl+C"), lambda: copyAndSay(selected), bool(selected)),
                   (_("Select &all\tCtrl+A"), self.details.SelectAll, bool(self.details.GetValue())),
                   (_("&Copy the text\tCtrl+Shift+C"), lambda: copyAndSay(self.details.GetValue()),
                    bool(self.details.GetValue())), None,
                   (_("Look up the word in the dictionaries\tCtrl+K"),
                    lambda: self.lookUp(word=word, parent=self.details), bool(word))]
        if node is not None:
            entries += [None, (_("&Reading tab\tF4"), self.openReader)] + self._aboutItem(node)
        return entries

    def tabMenu(self):
        """The menu on the names of the tabs, and on the buttons of a tab."""
        several = self.tabs.GetPageCount() > 1
        return [(_("Next tab (Ctrl+Tab)"), lambda: self.cycleTab(1), several),
                (_("Previous tab (Ctrl+Shift+Tab)"), lambda: self.cycleTab(-1), several),
                (_("&Close the tab\tCtrl+W"), self.closeCurrentTab), None,
                (_("Between the list and the tab (F6)"), self.switchPane)]

    def _aboutItem(self, node):
        """References, prakriya, bookmark and note of the selected item."""
        path = node.target or node.path
        marked = appstate.userdata.isBookmarked(path)
        entries = [(_("&References in the text...\tCtrl+R"), self.showReferences)]
        if prakriya.placeOf(path) is not None:
            entries.append((_("Pra&kriya of a form...\tCtrl+P"), self.showPrakriya))
        return entries + [None, (_("Remove the &bookmark\tCtrl+B") if marked else _("Add a &bookmark\tCtrl+B"),
                                 self.toggleBookmark),
                          (_("&Write a note...\tCtrl+N"), self.writeNote)]

    def _hasPage(self, node):
        while node is not None:
            if node.url:
                return True
            node = node.parent
        return False

    def _status(self, text):
        try:
            self.SetStatusText(text.split("\n", 1)[0])
        except RuntimeError:
            pass

    def applyFont(self):
        size = max(8, min(40, int(appstate.settings.option("fontSize") or 12)))
        controls = [self.list, self.details]
        for page in self.tabPages() + [getattr(self, n, None) for n in ("dhatuWindow", "dictionaryWindow")]:
            if isinstance(page, TextPanel):
                controls.append(page._text)
            elif isinstance(page, searchwin.SearchPanel):
                controls += [page.results, page.details, page.box]
        for ctrl in controls:
            font = ctrl.GetFont()
            font.SetPointSize(size)
            ctrl.SetFont(font)

    # ----- the tabs beside the Explorer -----

    def showTab(self, page, title):
        """Open page as a tab (or select it when it is open) and show the tabs."""
        index = self.tabs.FindPage(page)
        if index == wx.NOT_FOUND:
            page.Show()
            self.tabs.AddPage(page, _tabTitle(title), select=True)
        else:
            self.tabs.SetPageText(index, _tabTitle(title))
            if self.tabs.GetSelection() != index:
                self.tabs.SetSelection(index)
        self._showTabs(True)

    def setTabTitle(self, page, title):
        index = self.tabs.FindPage(page)
        if index != wx.NOT_FOUND:
            self.tabs.SetPageText(index, _tabTitle(title))

    def _showTabs(self, show):
        if show == self.tabs.IsShown():
            return
        self.tabs.Show(show)
        # with tabs open the list and the details are one above the other, to leave room for the tab
        self.columns.SetOrientation(wx.VERTICAL if show else wx.HORIZONTAL)
        if show and not self.IsMaximized():
            width, height = self.GetSize()
            if width < 1200:
                try:
                    area = wx.Display(max(0, wx.Display.GetFromWindow(self))).GetClientArea()
                    width = min(1300, area.width)
                except Exception:
                    width = 1200
                self.SetSize(width, max(height, 700))
        self.panel.Layout()

    def tabPages(self):
        return [self.tabs.GetPage(i) for i in range(self.tabs.GetPageCount())]

    def currentTab(self):
        if not self.tabs.IsShown() or self.tabs.GetPageCount() == 0:
            return None
        return self.tabs.GetCurrentPage()

    def paneOf(self, window):
        """The tab that window is in, or None (the Explorer, a dialog)."""
        pages = self.tabPages()
        while window is not None:
            if window in pages:
                return window
            window = window.GetParent()
        return None

    def focusedPane(self):
        return self.paneOf(self.FindFocus())

    def focusTab(self, page=None):
        page = page or self.currentTab()
        if page is None:
            ui.message(_("No tab is open."))
            return False
        self.showTab(page, getattr(page, "title", ""))
        page.restoreFocus()
        wx.CallAfter(ui.message, self.tabs.GetPageText(self.tabs.GetSelection()))
        return True

    def focusExplorer(self):
        self.Raise()
        self.list.SetFocus()

    def focusWindow(self, window):
        """Give the focus back to window (a control in a tab, or in the Explorer), or to the Explorer list
        when it is gone."""
        try:
            if window is None or window.IsBeingDeleted():
                raise RuntimeError
            page = self.paneOf(window)
            if page is not None:
                self.showTab(page, getattr(page, "title", ""))
            elif self.paneOf(window) is None and wx.GetTopLevelParent(window) is not self:
                raise RuntimeError
            window.SetFocus()
        except RuntimeError:
            self.focusExplorer()

    def switchPane(self):
        """F6: from the Explorer to the open tab, from a tab to the Explorer list."""
        if self.focusedPane() is not None:
            self.focusExplorer()
        else:
            self.focusTab()

    def cycleTab(self, step):
        """Ctrl+Tab and Ctrl+Shift+Tab: the next or previous tab (from the Explorer: the open tab)."""
        count = self.tabs.GetPageCount() if self.tabs.IsShown() else 0
        if count == 0:
            ui.message(_("No tab is open."))
            return
        if self.focusedPane() is None:
            self.focusTab()
            return
        if count == 1:
            ui.message(_("Only one tab is open."))
            self.focusTab()
            return
        index = (max(0, self.tabs.GetSelection()) + step) % count
        self.tabs.SetSelection(index)
        self.focusTab(self.tabs.GetPage(index))

    def closeTab(self, page):
        """Close a tab; the Explorer list gets the focus. A search tab is kept with its results for the next
        Ctrl+D or Ctrl+K; a reading tab goes."""
        index = self.tabs.FindPage(page)
        if index == wx.NOT_FOUND:
            return
        self.focusExplorer()
        if page is self.reader:
            self.reader = None
        for name, tab in list(self.textTabs.items()):
            if tab is page:
                del self.textTabs[name]
        wx.CallAfter(self._removeTab, page)      # not inside the key press of the tab itself

    def _removeTab(self, page):
        try:
            index = self.tabs.FindPage(page)
            if index != wx.NOT_FOUND:
                if getattr(page, "keep", False):
                    self.tabs.RemovePage(index)
                    page.Hide()
                else:
                    self.tabs.DeletePage(index)
            if self.tabs.GetPageCount() == 0:
                self._showTabs(False)
            # Windows gives the focus to the tab that is shown next; the list keeps it
            if not self.closing and self.focusedPane() is not None:
                self.focusExplorer()
        except RuntimeError:
            pass                                # the window closed meanwhile

    def closeCurrentTab(self):
        page = self.focusedPane() or self.currentTab()
        if page is None:
            ui.message(_("No tab is open."))
            return
        self.closeTab(page)

    def _onKey(self, event):
        """Keys of the whole window (a tab handles its own keys first)."""
        key = event.GetKeyCode()
        ctrl = event.ControlDown() and not event.AltDown()
        plain = not event.HasAnyModifiers()
        if key == wx.WXK_F6 and not event.ControlDown() and not event.AltDown():
            self.switchPane()
            return
        if ctrl and key == wx.WXK_TAB:
            self.cycleTab(-1 if event.ShiftDown() else 1)
            return
        if self.FindFocus() is self.list:
            if plain and key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
                self._run(self.openSelected)
                return
            if plain and key == wx.WXK_BACK:
                self._run(self.up)
                return
        event.Skip()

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
        pane = self.focusedPane()
        if isinstance(pane, TextPanel):
            pane.nextPlace(direction)
            return
        if isinstance(pane, searchwin.SearchPanel):
            pane.stepResult(direction)
            return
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
        pane = self.focusedPane()
        back = self.FindFocus() if pane is not None and pane is not getattr(self, "dhatuWindow", None) else None
        self._searchWindow("dhatuWindow", searchwin.DhatuSearchPanel).open(returnTo=back)

    def _searchWindow(self, name, kind):
        window = getattr(self, name, None)
        if window is None:
            window = kind(self.tabs, self)
            window.Hide()
            setattr(self, name, window)
        return window

    def showPrakriya(self, path=None, preselect=None, parent=None, afterGo=None):
        pane = self.focusedPane()
        if path is None and isinstance(pane, searchwin.DhatuSearchPanel):
            pane.prakriya()                  # Ctrl+P in the Dhatu search: the form selected there
            return
        self._showPrakriya(path, preselect, parent, afterGo)

    def _showPrakriya(self, path=None, preselect=None, parent=None, afterGo=None):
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
            self.goTo(target)
            self.focusExplorer()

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
        window = self._searchWindow("dictionaryWindow", searchwin.DictionaryPanel)
        word = (word or default or "").strip() or None
        focus = self.FindFocus()
        if parent is None and focus is not None and self.paneOf(focus) is not window:
            parent = focus                   # Escape in the Dictionaries comes back here
        if word is None and isinstance(focus, wx.TextCtrl) and self.paneOf(focus) is not window:
            word = wordOf(focus).strip() or None      # the word at the cursor of the details or a reading tab
        if word is None:
            node = self.selected()
            if node is not None and node.kind == "shabda" and not window.items:
                window.box.SetValue(sections.shabdaIndex().get(node.key, {}).get("word", ""))
        window.open(word, returnTo=None if parent in (None, self) else parent)

    def filterList(self):
        pane = self.focusedPane()
        if isinstance(pane, TextPanel):
            pane.findText()                  # Ctrl+F in a reading tab finds in its text
            return
        if isinstance(pane, searchwin.SearchPanel):
            pane.box.SetFocus()              # in a search tab: the search box
            pane.box.SelectAll()
            return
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
        """Say the place (the folders from Home) and the number of the selected item in the list; in a tab,
        the name of the tab and the number of tabs."""
        pane = self.focusedPane()
        if pane is not None:
            index = self.tabs.FindPage(pane)
            ui.message(_("Tab {i} of {n}: {name}. F6: the Explorer list.").format(
                i=index + 1, n=self.tabs.GetPageCount(), name=self.tabs.GetPageText(index)))
            return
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

    def showText(self, title, text, marks=None, key=None, returnTo=None):
        """A text in a tab of its own (the keys, all the dictionaries of a look-up). key: the name of the tab,
        so the same kind of text opens in the same tab again."""
        page = self.textTabs.get(key) if key else None
        if page is not None and self.tabs.FindPage(page) != wx.NOT_FOUND:
            page.show(title, text, marks=marks)
        else:
            page = TextPanel(self.tabs, self, title, text, fontSize=appstate.settings.option("fontSize"), marks=marks,
                             lookUp=lambda word: self.lookUp(default=word))
            if key:
                self.textTabs[key] = page
        self.showTab(page, title)
        page.restoreFocus()
        return page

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
        if self.reader is not None and self.tabs.FindPage(self.reader) != wx.NOT_FOUND:
            self.reader.show(title, text)
        else:
            self.reader = TextPanel(self.tabs, self, title, text, step=self._readStep,
                                    fontSize=appstate.settings.option("fontSize"),
                                    lookUp=lambda word: self.lookUp(default=word))
        self.showTab(self.reader, title)
        self.reader.restoreFocus()

    def _readStep(self, direction):
        found = sections.neighbour(self.readerNode, direction)
        if found is None:
            return None
        self.readerNode = found
        self.goTo(found.path, record=False, speak=False)      # the Explorer follows, so closing the tab lands there
        return self.fullTitle(found), self.detailText(found)

    def copyText(self):
        pane = self.focusedPane()
        if pane is not None:
            pane.copyAll()                   # in a tab: its whole text
            return
        node = self.selected()
        if node is None:
            self.sayEmpty()
        else:
            copyAndSay(self.detailText(node))

    def copyName(self):
        focus = self.FindFocus()
        if isinstance(focus, (wx.TextCtrl, wx.ComboBox)) and focus.GetStringSelection():
            copyAndSay(focus.GetStringSelection())     # Ctrl+C in a text: the selected text
            return
        pane = self.focusedPane()
        if pane is not None:
            pane.copySelection()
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
                  ("fontSize", "text", _("Font size"), str(settings.option("fontSize")))]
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
        settings.save()
        if changedLanguage:
            i18n.install(language)
        self.rebuild(menus=True)
        ui.message(_("Saved."))

    def chooseDictionaries(self):
        """View, Dictionaries to use: tick the dictionaries a look-up reads. True when the choice changed."""
        off = lookup.offNames()
        entries = [(name, f"{lookup.languageName(language)}: {L(sanskrit, english)}")
                   for name, language, sanskrit, english in lookup.ordered()]
        with ChecksDialog(self, _("Dictionaries to use"),
                          _("The dictionaries of a look-up (Space ticks or clears one):"),
                          [label for _name, label in entries], [name not in off for name, _label in entries]) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return False
            ticked = dlg.ticked()
        newOff = {name for (name, _label), on in zip(entries, ticked) if not on}
        if newOff == off:
            return False
        if len(newOff) == len(entries):
            showInfo(self, _("At least one dictionary is needed. The choice was not changed."))
            return False
        lookup.setOff(newOff)
        koshaindex.forget()
        koshaindex.prepare()                 # the fast index is made again with the chosen dictionaries
        ui.message(_("Saved. {n} dictionaries are used.").format(n=len(entries) - len(newOff)))
        return True

    # ----- files and folders -----

    def openDataFolder(self):
        _openPath(appstate.dataDir)

    def openErrorLog(self):
        path = appstate.dataDir / "errors.log"
        if not path.exists():
            showInfo(self, _("No errors have been logged."))
            return
        _openPath(path)

    # ----- backup -----

    def exportTexts(self):
        """The texts and commentaries that the person chooses, as a Word document or a PDF."""
        if getdata.missing():
            showInfo(self, _("The texts are not on this computer yet."))
            return
        exportwin.run(self)

    def saveBackup(self):
        name = f"Ashtadhyayi Explorer {datetime.date.today().isoformat()}.zip"
        with wx.FileDialog(self, _("Save a backup"), defaultFile=name, wildcard=_("Backups (*.zip)|*.zip"),
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()

        def done(_result, error):
            if error:
                showError(self, _("The backup was not saved: {err}").format(err=error))
                return
            said = _("The backup is saved: your notes, bookmarks and settings.")
            ui.message(said)
            showInfo(self, said)
        runAsync(self, lambda: backup.save(path), done)

    def restoreBackup(self):
        with wx.FileDialog(self, _("Bring back a backup"), wildcard=_("Backups (*.zip)|*.zip"),
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()
        if not confirm(self, _("Bring back the notes, bookmarks and settings of this backup? What is here now stays too.")):
            return
        self._restoreBackup(path)

    def bringFromCopy(self):
        """The notes, bookmarks and settings of another copy of the program, from its folder."""
        with wx.DirDialog(self, _("Choose the folder of the other copy of the program"),
                          style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            chosen = dlg.GetPath()
        folder = portable.dataIn(chosen)
        if folder is None or folder.resolve() == appstate.dataDir.resolve():
            showInfo(self, _("There are no notes or settings of another copy of {name} in this folder:\n{folder}").format(
                name=NAME, folder=chosen))
            return
        if confirm(self, _("There are {what} in it. Bring them and its settings here? What is here now stays too, and the "
                           "other copy stays as it is.").format(what=firststart.describe(folder))):
            self._restoreBackup(folder, backup.fromCopy)

    def _restoreBackup(self, path, bring=backup.restore):
        try:
            notes, marks = bring(path)
        except (ValueError, OSError) as error:
            showError(self, _("Nothing was brought: {err}.").format(err=error))
            return
        i18n.install(appstate.settings.option("language"))
        lookup.refresh()
        koshaindex.forget()                  # other dictionaries can be chosen in the settings that came
        koshaindex.prepare()
        self.rebuild(menus=True)
        said = _("Done: {notes} notes and {marks} bookmarks came.").format(notes=notes, marks=marks)
        ui.message(said)
        showInfo(self, said)

    def checkUpdates(self):
        getdata.check(self, self._dataDownloaded)

    def _dataDownloaded(self, changed):
        if changed:
            lookup.refresh()            # a dictionary the website added is searched and indexed too
            verbforms.prepare()
            koshaindex.prepare()
            self.rebuild()
            ui.message(self.current.title or _("Home"))

    # ----- help -----

    def showKeys(self):
        self.showText(_("Keys"), _(KEYS_HELP), key="keys")

    def showAbout(self):
        showInfo(self, _("{name} {version}\n\nAn accessible explorer for the texts of ashtadhyayi.com: the sutras of "
                         "Panini with their commentaries, the dhatus, word forms, dictionaries and more.\n\n"
                         "The texts are from ashtadhyayi.com (github.com/ashtadhyayi-com/data).\n"
                         "License: GNU General Public License v3.\n\n{kind} Your notes, bookmarks, settings and the texts "
                         "are in {folder}").format(name=NAME, version=VERSION, folder=appstate.dataDir,
                                                   kind=_("This is a portable copy.") if portable.isPortable() else ""),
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
                window.timer.Stop()
        event.Skip()                         # the tabs are part of this window and close with it


def _tabTitle(title):
    title = " ".join(str(title or "").split())
    return title if len(title) <= 40 else title[:39] + "…"


def _openPath(path):
    path = str(path)
    if sys.platform == "win32":
        os.startfile(path)
    else:
        wx.LaunchDefaultApplication(path)
