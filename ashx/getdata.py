# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Getting the texts of ashtadhyayi.com onto this computer.

The program does not ship the texts. They are downloaded from github.com/ashtadhyayi-com/data:
- by the installer, which runs the program with --get-data at the end of the installation;
- when the program starts and finds no texts (the download was skipped, or failed without internet);
- later as updates, with File, Check for data updates.

Every step is spoken: how much there is to download, every tenth of the way, and the result.
"""

import sys

import ui
import wx

from . import appstate, sections
from .common import logError, runAsync
from .datastore import remoteFiles
from .forms import confirm, showError, showInfo

# when this file is missing, the texts are not on this computer
ESSENTIAL = "sutraani/data.txt"


def missing():
    """True when the texts are not on this computer yet."""
    return not appstate.store.has(ESSENTIAL)


def check(parent, done=None, firstRun=False, ask=True, quiet=False):
    """Look for new or changed texts on GitHub, then (after asking, unless ask is False) download them.

    quiet: the look made by itself when the program starts; it says nothing unless there is something
    new, and then asks. done(changed) is called at the end; changed is True when files were downloaded."""
    finish = done or (lambda changed: None)
    waiting = _("Looking for the texts on GitHub...") if firstRun else _("Checking for data updates...")
    if not quiet:
        ui.message(waiting)
    if isinstance(parent, wx.Frame) and parent.GetStatusBar():
        parent.SetStatusText(waiting)

    def checked(result, error):
        if isinstance(parent, wx.Frame) and parent.GetStatusBar():
            parent.SetStatusText("")
        if quiet and (error or not result):
            if error:
                logError(f"Update check at start: {error}")
            finish(False)
            return
        if quiet:
            ui.message(_("New texts of ashtadhyayi.com are available."))
        if error:
            if firstRun:
                error = _("The texts could not be downloaded: {err}\n\nCheck the internet connection. The program "
                          "asks again when it starts, or use File, Check for data updates.").format(err=error)
            showError(parent, error)
            finish(False)
            return
        if not result:
            if ask and not firstRun:
                ui.message(_("The data is up to date."))
                showInfo(parent, _("The data is up to date."))
            finish(False)
            return
        size = sum(s for _p, _b, s in result) / 1e6
        if firstRun:
            question = _("The texts of ashtadhyayi.com are not on this computer yet: {n} files, {mb:.0f} MB. "
                         "Download them now?").format(n=len(result), mb=size)
        else:
            question = _("{n} data files are new or changed ({mb:.1f} MB):\n{names}\n\nDownload them now?").format(
                n=len(result), mb=size, names=describe(result))
        if ask and not confirm(parent, question):
            finish(False)
            return
        download(parent, result, finish)

    runAsync(parent, lambda: appstate.store.changes(remoteFiles()), checked)


def describe(changes):
    """Which texts the changes are in, so the question says what is new: "sutraani (3 files, changed),
    newtext (1 file, new)"."""
    groups = {}
    for path, _blob, _size in changes:
        name = path.split("/", 1)[0]
        new = not appstate.store.has(path)
        entry = groups.setdefault(name, [0, 0])
        entry[0 if new else 1] += 1
    lines = []
    for name, (new, changed) in sorted(groups.items()):
        parts = []
        if new:
            parts.append(_("{n} new").format(n=new))
        if changed:
            parts.append(_("{n} changed").format(n=changed))
        lines.append(f"{name}: {', '.join(parts)}")
    return "\n".join(lines)


def download(parent, changes, done):
    """Download these files with a progress window that can be cancelled. done(changed)."""
    total = sum(s for _p, _b, s in changes) / 1e6
    dialog = wx.ProgressDialog(_("Downloading the texts"),
                               _("{n} files, {mb:.0f} MB").format(n=len(changes), mb=total), maximum=1000,
                               parent=parent, style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_AUTO_HIDE
                               | wx.PD_ELAPSED_TIME | wx.PD_REMAINING_TIME)
    state = {"cancel": False, "spoken": -1}
    ui.message(_("Downloading {n} files, {mb:.0f} MB. Escape cancels.").format(n=len(changes), mb=total))

    def progress(index, count, path, got, size):
        wx.CallAfter(show, index, count, path, got, size)

    def show(index, count, path, got, size):
        if state["cancel"]:
            return
        share = (index + (got / size if size else 0)) / max(1, count)
        try:
            keepGoing, _skip = dialog.Update(min(999, int(share * 1000)),
                                             _("File {i} of {n}: {path}").format(i=index + 1, n=count, path=path))
        except RuntimeError:
            return
        if not keepGoing:
            state["cancel"] = True
        percent = int(share * 10) * 10
        if percent != state["spoken"]:
            state["spoken"] = percent
            ui.message(f"{percent}%")

    def finished(count, error):
        try:
            dialog.Destroy()
        except RuntimeError:
            pass
        sections.forget()
        appstate.store.forget()
        count = count or 0
        if error:
            showError(parent, _("{n} files were downloaded, then: {err}\n\nUse File, Check for data updates to "
                                "get the rest.").format(n=count, err=error))
        elif state["cancel"]:
            showInfo(parent, _("Cancelled after {n} files. Use File, Check for data updates to get the rest.")
                     .format(n=count))
        else:
            ui.message(_("{n} data files were downloaded.").format(n=count))
            showInfo(parent, _("{n} data files were downloaded.").format(n=count))
        done(count > 0)

    runAsync(parent, lambda: appstate.store.applyUpdates(changes, progress, lambda: state["cancel"]), finished)


def prepareVerbForms(parent, then):
    """Make the index of verb forms and of the dictionaries (about a minute) with a progress window,
    then call then(). The program makes them by itself when they are missing; here they are ready at once."""
    from . import koshaindex, verbforms
    dialog = wx.ProgressDialog(_("Preparing the verb forms and the dictionaries"),
                               _("Reading the forms of the dhatus and the dictionaries once, so that dhatu search "
                                 "and look-up are fast. This takes about a minute."),
                               parent=parent, style=wx.PD_APP_MODAL | wx.PD_ELAPSED_TIME)
    ui.message(_("Preparing the verb forms and the dictionaries. This takes about a minute."))
    timer = wx.Timer(dialog)
    dialog.Bind(wx.EVT_TIMER, lambda event: dialog.Pulse())
    timer.Start(300)

    def work():
        verbforms.index()
        koshaindex.make()

    def finished(_result, error):
        if error:
            logError(f"verb forms: {type(error).__name__}: {error}")
        timer.Stop()
        try:
            dialog.Destroy()
        except RuntimeError:
            pass
        then()

    runAsync(parent, work, finished)


def runAlone():
    """--get-data: download the texts with only the progress window, then exit (used by the installer).

    The exit code is 0 when the texts are on this computer at the end, 1 when not."""
    app = wx.App(False)
    holder = wx.Frame(None, title=_("Ashtadhyayi Explorer: downloading the texts"))
    result = {"code": 1}

    def done(changed):
        result["code"] = 0 if not missing() else 1
        if result["code"] == 0:
            prepareVerbForms(holder, holder.Destroy)    # so the first start needs no half minute for it
        else:
            holder.Destroy()

    def start():
        try:
            check(holder, done, firstRun=missing(), ask=False)
        except Exception as error:      # never leave the installer waiting
            logError(f"--get-data: {type(error).__name__}: {error}", withTrace=True)
            holder.Destroy()

    wx.CallAfter(start)
    app.MainLoop()
    sys.exit(result["code"])
