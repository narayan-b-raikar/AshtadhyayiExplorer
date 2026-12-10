# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The reading window: a read-only text with Find (Ctrl+F, F3), Go to line (Ctrl+L), Save as (Ctrl+S).

Alt+Down and Alt+Up (or Ctrl+PageDown and Ctrl+PageUp) show the next or previous item of the
Explorer list in the same window, so a commentary can be read sutra after sutra.
Escape or Ctrl+W closes it and returns to the Explorer.
"""

import ui
import wx

from .common import copyAndSay
from .forms import askText


class TextFrame(wx.Frame):
    def __init__(self, parent, title, text, step=None, fontSize=12):
        """step(direction) -> (title, text) or None: the next (+1) or previous (-1) item."""
        super().__init__(parent, title=title, size=(950, 700))
        self._findText = ""
        self._step = step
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
                                     (_("Go to line...\tCtrl+L"), self.goToLine)])
        if step:
            self._menu(bar, _("&Go"), [(_("Next item\tAlt+Down"), lambda: self.move(1)),
                                       (_("Previous item\tAlt+Up"), lambda: self.move(-1))])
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
        event.Skip()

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
