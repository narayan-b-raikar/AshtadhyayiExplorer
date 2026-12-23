# Ashtadhyayi Explorer: a check of the main window, its tabs and keys (needs wxPython and a desktop).
#     python tests/test_window.py
# It runs the program with an empty settings folder and the texts in textdata, opens the tabs, presses
# keys with the wx key simulator and checks where the focus is. NVDA itself is not checked.
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ashx import appstate, i18n  # noqa: E402

i18n.install("en")
appstate.init(tempfile.mkdtemp())
appstate.settings["rememberPlace"] = False
appstate.settings["checkUpdatesAtStart"] = False   # no look on the internet during the check

import wx  # noqa: E402

from ashx import forms, koshaindex, mainwin, searchwin, textwin, verbforms  # noqa: E402

# the background indexes take a minute; the look-up works without them (more slowly)
verbforms.prepare = lambda: None
koshaindex.prepare = lambda: None
forms.showInfo = lambda *a, **k: None
forms.showError = lambda parent, message: print("error shown:", message)
mainwin.showInfo = forms.showInfo
mainwin.showError = forms.showError

failures = []
keyboardWorks = [True]


def check(condition, what):
    print(("ok   " if condition else "FAIL ") + what, flush=True)
    if not condition:
        failures.append(what)


def focus():
    return wx.Window.FindFocus()


def describe(window):
    if window is None:
        return "nothing"
    names = []
    while window is not None and len(names) < 4:
        names.append(f"{type(window).__name__}({window.GetName()})")
        window = window.GetParent()
    return " in ".join(names)


def press(key, ctrl=False, shift=False, alt=False):
    """A real key press, through the system (wx.UIActionSimulator)."""
    modifiers = (wx.MOD_CONTROL if ctrl else 0) | (wx.MOD_SHIFT if shift else 0) | (wx.MOD_ALT if alt else 0)
    sim = wx.UIActionSimulator()
    sim.KeyDown(key, modifiers)
    sim.KeyUp(key, modifiers)


def steps(frame):
    yield 0.5
    check(frame.IsShown() and not frame.tabs.IsShown(), "the window opens with the Explorer and no tabs")
    frame.Raise()
    frame.list.SetFocus()
    yield 0.3
    if focus() is not frame.list:
        print("note: the window did not get the keyboard focus; the key presses are not checked", flush=True)
        keyboardWorks[0] = False

    # the Explorer keys that were menu shortcuts: Enter opens, Backspace goes up
    if keyboardWorks[0]:
        start = frame.current.path
        press(wx.WXK_RETURN)
        yield 1.5
        check(frame.current.path != start, "Enter in the list opens the folder")
        press(wx.WXK_BACK)
        yield 1.0
        check(frame.current.path == start, "Backspace in the list goes up")

    # the reading tab
    frame.goTo("sutraani", inside=True)
    yield 2.0
    frame.list.SetFocus()
    frame.openReader()
    yield 0.5
    check(frame.tabs.IsShown() and frame.tabs.GetPageCount() == 1, "F4 opens the reading tab beside the list")
    check(isinstance(frame.reader, textwin.TextPanel) and focus() is frame.reader._text,
          "the reading tab's text has the focus")
    check(len(wx.GetTopLevelWindows()) == 1, "no second window is opened")
    frame._restoreFocus()                    # what coming back with Alt+Tab does
    yield 0.2
    check(focus() is frame.reader._text, "coming back to the program leaves the focus in the reading tab")
    if keyboardWorks[0]:
        press(wx.WXK_F6)
        yield 0.4
        check(focus() is frame.list, "F6 goes from the tab to the list")
        press(wx.WXK_F6)
        yield 0.4
        check(focus() is frame.reader._text, "F6 goes from the list to the tab")
        title = frame.reader.title
        press(wx.WXK_DOWN, alt=True)
        yield 0.5
        check(frame.reader.title != title, "Alt+Down in the reading tab shows the next item")
    else:
        frame.switchPane()
        check(focus() is frame.list, "F6 (called) goes from the tab to the list")
        frame.switchPane()
        check(focus() is frame.reader._text, "F6 (called) goes from the list to the tab")

    # the Dictionaries tab
    frame.reader._text.SetFocus()
    frame.lookUp(word="अमरः")
    dictionary = frame.dictionaryWindow
    started = time.time()
    while not dictionary.items and time.time() - started < 180:
        yield 0.5
    check(frame.tabs.GetPageCount() == 2, "Ctrl+K opens the Dictionaries as a second tab")
    lines = [line for line, _value in dictionary.items]
    check(any("Amarakosha" in line for line in lines), "अमरः is found in the Amarakosha")
    check(focus() is dictionary.results, "the results get the focus")
    index = next(i for i, line in enumerate(lines) if "Amarakosha" in line)
    dictionary.results.SetSelection(index)
    dictionary.showDetail()
    check("पर्यायाः" in dictionary.details.GetValue(), "the Amarakosha entry has the synonyms")
    children = list(dictionary.GetChildren())
    check(children.index(dictionary.details) < children.index(dictionary.box) < children.index(dictionary.searchButton),
          "in Tab order the search box comes right after the details")
    dictionary.details.SetFocus()
    yield 0.3
    if keyboardWorks[0]:
        press(wx.WXK_TAB)
        yield 0.4
        check(focus() is dictionary.box or (focus() is not None and focus().GetParent() is dictionary.box),
              "Tab from the details goes to the search box")
        dictionary.box.SetValue("धर्मः")
        dictionary.box.SetFocus()
        dictionary.box.SetInsertionPointEnd()
        yield 0.3
        press(wx.WXK_BACK)
        yield 0.4
        check(dictionary.box.GetValue() == "धर्म", "Backspace in the search box deletes a letter")
        dictionary.details.SetFocus()
        yield 0.2
        before = dictionary.results.GetSelection()
        press(wx.WXK_DOWN, alt=True)
        yield 0.4
        check(dictionary.results.GetSelection() == before + 1 and focus() is dictionary.details,
              "Alt+Down in the details shows the next dictionary")
        press(wx.WXK_PAGEUP, ctrl=True)
        yield 0.4
        check(dictionary.results.GetSelection() == before and focus() is dictionary.details,
              "Ctrl+PageUp goes back to the previous dictionary")
        dictionary.results.SetFocus()
        yield 0.2
        press(wx.WXK_DOWN, alt=True)
        yield 0.4
        check(dictionary.results.GetSelection() == before + 1 and focus() is dictionary.details,
              f"Alt+Down in the list shows the next dictionary's entries (focus on {describe(focus())})")
        dictionary.box.SetFocus()
        yield 0.2
        press(wx.WXK_PAGEDOWN, ctrl=True)
        yield 0.4
        check(dictionary.results.GetSelection() == before + 2 and focus() is dictionary.details,
              "Ctrl+PageDown in the search box shows the next dictionary")
        press(wx.WXK_ESCAPE)
        yield 0.4
        check(focus() is frame.reader._text, "Escape goes back to the reading tab it came from")
        check(frame.tabs.GetPageCount() == 2, "the Dictionaries tab stays open")
        press(wx.WXK_TAB, ctrl=True)
        yield 0.5
        check(frame.currentTab() is dictionary, "Ctrl+Tab goes to the next tab")
        press(ord("W"), ctrl=True)
        yield 0.6
        check(frame.tabs.GetPageCount() == 1, "Ctrl+W closes the tab")
        check(focus() is frame.list, f"after Ctrl+W the list has the focus (it is on {describe(focus())})")
        frame.focusTab(frame.reader)
        yield 0.3
        press(wx.WXK_ESCAPE)
        yield 0.6
        check(frame.tabs.GetPageCount() == 0 and not frame.tabs.IsShown(), "Escape closes the reading tab")
    else:
        dictionary.stepResult(1)
        check(dictionary.results.GetSelection() == index + 1, "the next dictionary (called)")
        frame.closeTab(dictionary)
        frame.closeTab(frame.reader)
        yield 0.6
        check(frame.tabs.GetPageCount() == 0, "closing the tabs (called)")

    frame.lookUp(word="")
    yield 0.4
    check(frame.tabs.GetPageCount() == 1 and bool(dictionary.items), "Ctrl+K brings the Dictionaries back with the results")

    # the Dhatu search tab
    frame.goToDhatu()
    yield 0.3
    dhatu = frame.dhatuWindow
    dhatu.box.SetValue("भू")
    dhatu.search()
    started = time.time()
    while not dhatu.items and time.time() - started < 60:
        yield 0.5
    check(bool(dhatu.items) and frame.tabs.GetPageCount() == 2, "the Dhatu search is a tab and finds भू")
    dhatu.results.SetSelection(0)
    dhatu.openMain()
    yield 2.0
    check("dhatu" in frame.current.path and focus() is frame.list, "Enter on a dhatu opens it in the Explorer list")

    # the keys and the choice of dictionaries
    frame.showKeys()
    yield 0.3
    check(frame.tabs.GetPageCount() == 3, "the keys open in a tab")
    dialog = forms.ChecksDialog(frame, "Test", "Tick:", ["one", "two"], [True, False])
    check(dialog.ticked() == [True, False], "the tick list starts as given")
    dialog._setAll(True)
    check(dialog.ticked() == [True, True], "Tick all ticks all")
    dialog.Destroy()
    yield 0.5
    check(len(wx.GetTopLevelWindows()) == 1, "still one window")


def run(frame, generator):
    try:
        wait = next(generator)
    except StopIteration:
        finish(frame)
        return
    except Exception:
        traceback.print_exc()
        failures.append("the test stopped with an error")
        finish(frame)
        return
    wx.CallLater(int(wait * 1000), run, frame, generator)


def finish(frame):
    print(f"{len(failures)} failed." if failures else "All passed.", flush=True)
    frame.Close(force=True)
    wx.CallLater(500, wx.GetApp().ExitMainLoop)


def main():
    app = wx.App(False)
    frame = mainwin.MainFrame()
    wx.CallLater(300, run, frame, steps(frame))
    wx.CallLater(600_000, lambda: (failures.append("timed out"), finish(frame)))
    app.MainLoop()
    os._exit(1 if failures else 0)


if __name__ == "__main__":
    main()
