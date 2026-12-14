# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Accessible building blocks for dialogs: forms, confirmations, messages and choices.

Every input has a visible label placed right before it, so NVDA reads the label when the input gets
focus. Ctrl+Enter accepts a form from any field, Escape cancels.
"""

import ui
import wx

APP = "Ashtadhyayi Explorer"


def showError(parent, message):
    try:
        from .common import logError
        logError(f"Shown to the user: {message}")
    except ImportError:
        pass
    ui.message(message)
    wx.MessageBox(message, APP, wx.OK | wx.ICON_WARNING, parent)


def showInfo(parent, message, title=None):
    wx.MessageBox(message, title or APP, wx.OK | wx.ICON_INFORMATION, parent)


def confirm(parent, message):
    return wx.MessageBox(message, APP, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, parent) == wx.YES


def pickOne(parent, prompt, choices, selection=0, title=None):
    """Let the user choose one entry. Returns its index, or None when cancelled."""
    if not choices:
        return None
    with wx.SingleChoiceDialog(parent, prompt, title or APP, list(choices)) as dlg:
        dlg.SetSelection(max(0, min(selection, len(choices) - 1)))
        if dlg.ShowModal() != wx.ID_OK:
            return None
        return dlg.GetSelection()


def askText(parent, prompt, title, default="", multiline=False, choices=None):
    """Ask for one text (with earlier entries offered when choices are given). None when cancelled."""
    kind = "multiline" if multiline else ("combo" if choices else "text")
    with FormDialog(parent, title, [("value", kind, prompt, default, choices or [])]) as dlg:
        if dlg.ShowModal() != wx.ID_OK:
            return None
        return dlg.values()["value"]


class FormDialog(wx.Dialog):
    """A dialog built from a list of fields.

    Each field is a tuple (key, kind, label, default[, choices]). Kinds: text, multiline, check,
    choice (default and value are indexes), combo (editable, with suggestions), info (read-only text).
    validate(values) returns an error text to keep the dialog open, or None.
    """

    def __init__(self, parent, title, fields, okLabel=None, validate=None, size=None):
        multi = any(f[1] in ("multiline", "info", "checklist") for f in fields)
        super().__init__(parent, title=title, size=size or ((640, 560) if multi else (520, -1)),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._controls = {}
        self._kinds = {}
        self._validate = validate
        sizer = wx.BoxSizer(wx.VERTICAL)
        for field in fields:
            key, kind, label, default = field[:4]
            choices = list(field[4]) if len(field) > 4 and field[4] else []
            self._kinds[key] = kind
            if kind == "check":
                ctrl = wx.CheckBox(self, label=label)
                ctrl.SetValue(bool(default))
                sizer.Add(ctrl, 0, wx.ALL, 8)
            else:
                sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                proportion = 0
                if kind == "multiline":
                    ctrl = wx.TextCtrl(self, value=default or "", style=wx.TE_MULTILINE | wx.TE_RICH2, size=(-1, 200))
                    proportion = 1
                elif kind == "info":
                    ctrl = wx.TextCtrl(self, value=default or "", style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
                                       size=(-1, 160))
                    proportion = 1
                elif kind == "choice":
                    ctrl = wx.Choice(self, choices=choices)
                    if choices:
                        ctrl.SetSelection(default if isinstance(default, int) and 0 <= default < len(choices) else 0)
                elif kind == "combo":
                    ctrl = wx.ComboBox(self, value=default or "", choices=choices, style=wx.CB_DROPDOWN)
                elif kind == "checklist":           # default: the indexes that are checked; Space checks
                    ctrl = wx.CheckListBox(self, choices=choices, size=(-1, 180))
                    for index in default or ():
                        if 0 <= index < len(choices):
                            ctrl.Check(index)
                    if choices:
                        ctrl.SetSelection(0)
                    proportion = 1
                else:
                    ctrl = wx.TextCtrl(self, value=default or "")
                sizer.Add(ctrl, proportion, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            self._controls[key] = ctrl
        buttons = wx.StdDialogButtonSizer()
        self._ok = wx.Button(self, wx.ID_OK, label=okLabel or _("OK"))
        self._ok.SetDefault()
        buttons.AddButton(self._ok)
        buttons.AddButton(wx.Button(self, wx.ID_CANCEL, label=_("Cancel")))
        buttons.Realize()
        sizer.Add(buttons, 0, wx.ALL | wx.EXPAND, 8)
        self.SetSizer(sizer)
        if not size and not multi:
            self.Fit()
            self.SetSize((max(self.GetSize()[0], 520), self.GetSize()[1]))
        self._ok.Bind(wx.EVT_BUTTON, self._onOk)
        self.Bind(wx.EVT_CHAR_HOOK, self._onKey)
        self.SetEscapeId(wx.ID_CANCEL)
        first = next((c for k, c in self._controls.items() if self._kinds[k] != "info"), None)
        (first or self._ok).SetFocus()
        if isinstance(first, wx.TextCtrl):
            first.SelectAll()
        self.CentreOnParent()

    def _onKey(self, event):
        if event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and event.ControlDown():
            self._onOk(None)
            return
        event.Skip()

    def _onOk(self, event):
        if self._validate:
            error = self._validate(self.values())
            if error:
                showError(self, error)
                return
        self.EndModal(wx.ID_OK)

    def getValue(self, key):
        ctrl, kind = self._controls[key], self._kinds[key]
        if kind == "check":
            return ctrl.GetValue()
        if kind == "choice":
            return ctrl.GetSelection()
        if kind == "checklist":
            return [i for i in range(ctrl.GetCount()) if ctrl.IsChecked(i)]
        return ctrl.GetValue()

    def values(self):
        return {key: self.getValue(key) for key in self._controls}


class StepsDialog(wx.Dialog):
    """A list of steps to read one by one, such as a prakriya. Each line can lead to a place in the
    Explorer (the sutra of the step): Enter goes there and closes the dialog. Escape closes it.

    lines is [(text, path or None)]. After ShowModal, self.target is the chosen path or None."""

    def __init__(self, parent, title, intro, lines, copyText=""):
        super().__init__(parent, title=title, size=(760, 560), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.lines = lines
        self.target = None
        self._copyText = copyText or "\n".join(text for text, _path in lines)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=intro), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)   # the name of the list
        self.list = wx.ListBox(self, choices=[text for text, _path in lines], style=wx.LB_SINGLE)
        sizer.Add(self.list, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._go = wx.Button(self, wx.ID_OK, label=_("&Go to the sutra"))
        self._go.SetDefault()
        copy = wx.Button(self, label=_("&Copy all"))
        close = wx.Button(self, wx.ID_CANCEL, label=_("Close"))
        for button in (self._go, copy, close):
            buttons.Add(button, 0, wx.RIGHT, 8)
        sizer.Add(buttons, 0, wx.ALL, 8)
        self.SetSizer(sizer)
        self._go.Bind(wx.EVT_BUTTON, lambda e: self.goToSelected())
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.goToSelected())
        copy.Bind(wx.EVT_BUTTON, lambda e: self.copyAll())
        self.SetEscapeId(wx.ID_CANCEL)
        if lines:
            self.list.SetSelection(0)
        self.list.SetFocus()
        self.CentreOnParent()

    def goToSelected(self):
        index = self.list.GetSelection()
        path = self.lines[index][1] if 0 <= index < len(self.lines) else None
        if not path:
            ui.message(_("This line has no sutra to go to."))
            return
        self.target = path
        self.EndModal(wx.ID_OK)

    def copyAll(self):
        from .common import copyAndSay
        copyAndSay(self._copyText)
