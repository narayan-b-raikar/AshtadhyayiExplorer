# Ashtadhyayi Explorer: a check of the menus of the Applications key (Windows, wxPython and a desktop).
#     python tests/test_context_menus.py
# It opens every menu with the Applications key, Shift+F10 and a right click, reads its lines, and chooses
# some of them with their access letters. NVDA itself is not checked.
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ashx import appstate, i18n  # noqa: E402

i18n.install("en")
appstate.init(tempfile.mkdtemp())
appstate.settings["rememberPlace"] = False
appstate.settings["checkUpdatesAtStart"] = False

import wx  # noqa: E402

import menuprobe  # noqa: E402
from ashx import common, forms, koshaindex, mainwin, searchwin, verbforms  # noqa: E402

verbforms.prepare = lambda: None
koshaindex.prepare = lambda: None
copied = []
for module in (common, mainwin, searchwin):
    module.copyAndSay = copied.append
menuprobe.orLeaveOut()

failures = []


def check(condition, what):
    print(("ok   " if condition else "FAIL ") + what, flush=True)
    if not condition:
        failures.append(what)


def lineOf(box, index):
    """A point on a line of a list box."""
    from ashx import ctxmenu
    rect = ctxmenu._listLineRect(box, index)
    return wx.Point(rect.x + 20, rect.y + rect.height // 2)


def steps(frame):
    yield 0.8
    frame.Raise()
    three = menuprobe.threeWays
    yield from three(check, "Home list", frame.list, ["Open (Enter)", "Reading tab", "Copy the name", "Add a bookmark"])
    frame.goTo("sutraani/1/1", inside=True)
    yield 2.0
    frame.list.SetFocus()
    frame.list.SetSelection(3)
    frame.showDetail()
    yield from three(check, "sutra list", frame.list, ["Open", "Reading tab", "References", "Add a bookmark",
                                                        "Write a note", "Copy the text", "Up one level", "Filter"])
    check(frame.list.GetSelection() == 0, "a right click selects the line under the pointer")
    yield from menuprobe.openMenu("click", frame.list.ClientToScreen(lineOf(frame.list, 2)))
    check(frame.list.GetSelection() == 2 and frame.items[2].title.split()[-1] in frame.details.GetValue(),
          "a right click on the third line selects it and shows its details")
    menu = yield from menuprobe.openMenu("apps")
    top = frame.list.ClientToScreen(lineOf(frame.list, 2)).y
    check(menu is not None and 0 <= menu.rect.y - top <= 40, "the Applications key opens the menu under the line")
    path = frame.selected().path
    yield from menuprobe.openMenu("apps", choose="Add a bookmark")
    check(appstate.userdata.isBookmarked(path), "Add a bookmark adds it")
    menu = yield from menuprobe.openMenu("apps", choose="Remove the bookmark")
    check(menu.has("Remove the bookmark") and not appstate.userdata.isBookmarked(path), "and Remove takes it away")
    yield from menuprobe.openMenu("shift+f10", choose="Copy the name")
    check(copied[-1:] == [frame.fullTitle(frame.selected())], f"Copy the name: {copied[-1:]}")
    here = frame.current.path
    yield from menuprobe.openMenu("apps", choose="Open")
    yield 1.0
    check(frame.current.path != here, "Open opens the item")
    frame.up()
    yield 1.0
    frame.filterText = "zzzz"
    frame.fillList()
    yield from three(check, "empty list", frame.list, ["Up one level", "Clear the filter"])
    frame.clearFilter()

    yield from three(check, "details", frame.details, ["Select all", "Copy the text", "Look up the word", "Reading tab",
                                                        "References", "Write a note"])
    frame.details.SelectAll()
    yield from menuprobe.openMenu("apps", choose="Copy the selected text")
    check(copied[-1:] == [frame.details.GetValue()], "Copy the selected text")

    frame.goTo("dhatu/1/01.0001/tin/plat")
    yield 1.5
    frame.list.SetFocus()
    menu = yield from menuprobe.openMenu("apps")
    isForm = mainwin.prakriya.placeOf(frame.selected().path) is not None
    check(menu is not None and menu.has("Prakriya of a form") == isForm,
          f"only a table of forms has the prakriya: {frame.selected().path}, {menu!r}")

    frame.openReader()
    yield 0.6
    yield from three(check, "reading tab", frame.reader._text, ["Select all", "Find...", "Copy all", "Look up the word",
                                                                 "Next item", "Close the tab"])

    frame.lookUp(word="अमरः")
    panel = frame.dictionaryWindow
    started = time.time()
    while not panel.items and time.time() - started < 120:
        yield 0.5
    yield from three(check, "dictionaries", panel.results, ["Go to its entries", "Read all", "Choose the dictionaries",
                                                             "Copy this line", "Next result", "New search",
                                                             "Close the tab"])
    yield from menuprobe.openMenu("apps", choose="Next result")
    check(panel.results.GetSelection() == 1, "Next result goes to the next dictionary")
    yield from three(check, "entries", panel.details, ["Select all", "Copy the details", "Look up the word",
                                                        "Previous result", "Close the tab"])
    yield from three(check, "search box (the menu of Windows)", panel.box, ["Cut", "Copy"], own=False)
    panel.searchButton.SetFocus()
    menu = yield from menuprobe.openMenu("apps")
    check(menu is not None and menu.has("Next tab", "Close the tab"), f"on a button of a tab: {menu!r}")

    frame.goToDhatu()
    yield 0.4
    dhatu = frame.dhatuWindow
    dhatu.box.SetValue("भू")
    dhatu.search()
    started = time.time()
    while not dhatu.items and time.time() - started < 60:
        yield 0.5
    yield from three(check, "dhatu search", dhatu.results, ["Open the main forms", "Copy this line", "New search"])
    menu = yield from menuprobe.openMenu("apps")
    texts = [t for t in menu.texts(all_=True) if t.startswith("Open the main forms")]
    check(len(texts) == 1, "Open the main forms is there once")

    dialog = forms.StepsDialog(frame, "Prakriya", "Steps", [("भू", None), ("भू + लट् 3.2.123", "sutraani/3/2/123")])
    dialog.Show()
    yield 0.4
    yield from three(check, "steps of a prakriya", dialog.list, ["Copy this line", "Copy all"])
    dialog.Destroy()
    dialog = forms.ChecksDialog(frame, "Test", "Tick:", ["one", "two"], [True, False])
    dialog.Show()
    yield 0.4
    yield from three(check, "list of ticks", dialog._list, ["Clear this one", "Tick all", "Clear all"])
    yield from menuprobe.openMenu("apps", choose="Clear this one")
    check(dialog.ticked() == [False, False], "Clear this one clears it")
    dialog.Destroy()


def main():
    app = wx.App(False)
    frame = mainwin.MainFrame()

    def done(error):
        if error:
            print(error, flush=True)
            failures.append("the test stopped with an error")
        print(f"{len(failures)} failed." if failures else "All passed.", flush=True)
        os._exit(1 if failures else 0)
    wx.CallLater(300, menuprobe.run, steps(frame), done)
    wx.CallLater(400_000, lambda: done("timed out"))
    app.MainLoop()


if __name__ == "__main__":
    main()
