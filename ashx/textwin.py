# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The reading window: a read-only text with Find (Ctrl+F, F3), Go to line (Ctrl+L), Save as (Ctrl+S).

Alt+Down and Alt+Up (or Ctrl+PageDown and Ctrl+PageUp) show the next or previous item of the
Explorer list in the same window, so a commentary can be read sutra after sutra.
A text with headings (the dictionaries of a look-up) moves among them with Alt+Down and Alt+Up.
Ctrl+K looks up the selected word, or the word at the cursor, in the dictionaries.
Escape or Ctrl+W closes it and returns to the Explorer.
"""

import unicodedata

import ui
import wx

from .common import copyAndSay
from .forms import askText


def toPosition(text, index):
    """The position of text[index] in a text control. Windows counts in UTF-16 units, so a letter
    outside the basic plane (rare here) takes two."""
    if wx.Platform != "__WXMSW__":
        return index
    return index + sum(1 for c in text[:index] if ord(c) > 0xFFFF)


def toIndex(text, position):
    """The index in text of a position in a text control (the reverse of toPosition)."""
    if wx.Platform != "__WXMSW__":
        return min(position, len(text))
    units = 0
    for index, c in enumerate(text):
        if units >= position:
            return index
        units += 2 if ord(c) > 0xFFFF else 1
    return len(text)


def _isWordChar(c):
    return unicodedata.category(c)[0] in "LMN"


def wordAt(text, index):
    """The word around text[index]: letters, vowel signs and digits, so a Devanagari word stays whole."""
    if not text:
        return ""
    index = max(0, min(index, len(text)))
    if (index == len(text) or not _isWordChar(text[index])) and index > 0 and _isWordChar(text[index - 1]):
        index -= 1
    start = end = index
    while start > 0 and _isWordChar(text[start - 1]):
        start -= 1
    while end < len(text) and _isWordChar(text[end]):
        end += 1
    return text[start:end]


def wordOf(ctrl):
    """The selected text of a text control, or else the word at its cursor."""
    selected = ctrl.GetStringSelection().strip()
    if selected:
        return selected
    value = ctrl.GetValue()
    return wordAt(value, toIndex(value, ctrl.GetInsertionPoint()))


class TextFrame(wx.Frame):
    def __init__(self, parent, title, text, step=None, fontSize=12, marks=None, lookUp=None):
        """step(direction) -> (title, text) or None: the next (+1) or previous (-1) item.
        marks: where the headings of the text start (indexes in text); Alt+Down and Alt+Up move among them.
        lookUp(word): looks a word up in the dictionaries (Ctrl+K)."""
        super().__init__(parent, title=title, size=(950, 700))
        self._findText = ""
        self._step = step
        self._marks = list(marks or [])
        self._lookUp = lookUp
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        self._label = wx.StaticText(panel, label=title)
        sizer.Add(self._label, 0, wx.ALL, 6)
        self._text = wx.TextCtrl(panel, value=text, style=wx.TE_MULTILINE | wx.TE_RICH2 | wx.TE_READONLY)
        font = self._text.GetFont()
        font.SetPointSize(max(8, int(fontSize)))
        self._text.SetFont(font)
        sizer.Add(self._text, 1, wx.EXPAND | wx.ALL, 6)
        panel.SetSizer(sizer)
        bar = wx.MenuBar()
        self._menu(bar, _("&File"), [(_("Save as text file...\tCtrl+S"), self._saveAs), None,
                                     (_("&Close\tCtrl+W"), self.Close)])
        self._menu(bar, _("&Edit"), [(_("Copy all\tCtrl+Shift+C"), lambda: copyAndSay(self._text.GetValue())), None,
                                     (_("Find...\tCtrl+F"), self.findText), (_("Find next\tF3"), self.findNext),
                                     (_("Find previous\tShift+F3"), lambda: self.findNext(-1)),
                                     (_("Go to line...\tCtrl+L"), self.goToLine)]
                   + ([None, (_("Look up the word in the dictionaries\tCtrl+K"), self.lookUpWord)] if lookUp else []))
        if step:
            self._menu(bar, _("&Go"), [(_("Next item\tAlt+Down"), lambda: self.move(1)),
                                       (_("Previous item\tAlt+Up"), lambda: self.move(-1))])
        elif self._marks:
            self._menu(bar, _("&Go"), [(_("Next dictionary\tAlt+Down"), lambda: self.moveToMark(1)),
                                       (_("Previous dictionary\tAlt+Up"), lambda: self.moveToMark(-1))])
        self.SetMenuBar(bar)
        self.Bind(wx.EVT_CHAR_HOOK, self._onKey)
        self.CreateStatusBar()
        self.Show()
        self._text.SetFocus()
        self._text.SetInsertionPoint(0)

    def _menu(self, bar, title, items):
        menu = wx.Menu()
        for entry in items:
            if entry is None:
                menu.AppendSeparator()
                continue
            item = menu.Append(wx.ID_ANY, entry[0])
            self.Bind(wx.EVT_MENU, lambda e, h=entry[1]: h(), item)
        bar.Append(menu, title)

    def _onKey(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_ESCAPE and not event.HasAnyModifiers():
            self.Close()
            return
        if self._step and event.ControlDown() and key in (wx.WXK_PAGEDOWN, wx.WXK_PAGEUP):
            self.move(1 if key == wx.WXK_PAGEDOWN else -1)
            return
        if not self._step and self._marks and event.ControlDown() and key in (wx.WXK_PAGEDOWN, wx.WXK_PAGEUP):
            self.moveToMark(1 if key == wx.WXK_PAGEDOWN else -1)
            return
        event.Skip()

    def moveToMark(self, direction):
        """Go to the next (+1) or previous (-1) heading and say it."""
        value = self._text.GetValue()
        here = toIndex(value, self._text.GetInsertionPoint())
        if direction > 0:
            found = next((m for m in self._marks if m > here), None)
        else:
            found = next((m for m in reversed(self._marks) if m < here), None)
        if found is None:
            ui.message(_("No more items."))
            return
        self._text.SetFocus()
        self._text.SetInsertionPoint(toPosition(value, found))
        self._text.ShowPosition(toPosition(value, found))
        end = value.find("\n", found)
        ui.message(value[found:end if end >= 0 else len(value)])

    def lookUpWord(self):
        word = wordOf(self._text)
        if not word:
            ui.message(_("No word here."))
            return
        self._lookUp(word)

    def show(self, title, text):
        self.SetTitle(title)
        self._label.SetLabel(title)
        self._text.SetValue(text)
        self._text.SetInsertionPoint(0)
        self._text.SetFocus()

    def move(self, direction):
        result = self._step(direction) if self._step else None
        if not result:
            ui.message(_("No more items."))
            return
        self.show(*result)
        ui.message(result[0])

    def findText(self):
        text = askText(self, _("Text to find"), _("Find"), default=self._findText)
        if text:
            self._findText = text
            self.findNext()

    def findNext(self, direction=1):
        if not self._findText:
            self.findText()
            return
        value = self._text.GetValue()
        low, needle = value.lower(), self._findText.lower()
        here = self._text.GetInsertionPoint()
        if direction > 0:
            index = low.find(needle, here + 1)
            if index < 0:
                index = low.find(needle)
        else:
            index = low.rfind(needle, 0, max(0, here - 1))
            if index < 0:
                index = low.rfind(needle)
        if index < 0:
            ui.message(_("{text} not found.").format(text=self._findText))
            return
        self._text.SetFocus()
        self._text.SetSelection(index, index + len(self._findText))
        start = value.rfind("\n", 0, index) + 1
        end = value.find("\n", index)
        ui.message(value[start:end if end >= 0 else len(value)])

    def goToLine(self):
        lines = self._text.GetNumberOfLines()
        answer = askText(self, _("Line number (1 to {n})").format(n=lines), _("Go to line"))
        if answer and answer.strip().isdigit():
            line = min(max(int(answer.strip()), 1), lines)
            self._text.SetInsertionPoint(self._text.XYToPosition(0, line - 1))
            ui.message(self._text.GetLineText(line - 1) or _("blank"))

    def _saveAs(self):
        with wx.FileDialog(self, _("Save as"), wildcard=_("Text files (*.txt)|*.txt|All files|*.*"),
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(self._text.GetValue())
        ui.message(_("Saved."))
