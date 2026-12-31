# License: GNU General Public License v3 (GPL-3.0)

"""What is asked and said before the window opens. This module is the same in Ashtadhyayi Explorer and Tarkakosha
Explorer.

A portable copy that cannot keep its files says why and does not start. A copy that starts for the first time offers to
copy the notes and settings of the copy that was used before. The program opens only once for each data folder.
"""

import os
import sys
import threading

import ui
import wx

from . import NAME, portable


def ready(folder):
    """Whether the program can go on with this data folder."""
    if portable.inTemporaryFolder():
        _stop(_("{name} was opened from inside the zip file, or it is in the temporary folder of Windows. What you write "
                "here would be lost.\n\nFirst take the whole folder out of the zip file (Extract all) to a place of your "
                "own, for example Documents or a USB drive. Then open the program there.").format(name=NAME))
        return False
    if portable.isPortable() and not portable.writable(folder):
        _stop(_("{name} cannot write into its own folder, so your notes and settings could not be kept:\n{folder}\n\nMove "
                "the whole folder of the program to another place, for example Documents, or remove the write protection "
                "of the USB drive. Then open it again. Nothing was changed.").format(name=NAME, folder=folder))
        return False
    portable.keepCaches(folder)
    portable.sign(folder)
    try:
        if portable.isNew(folder):
            _offer(folder)
    except Exception as error:              # the program can be used without the copy
        wx.MessageBox(_("Unexpected error: {err}").format(err=error), NAME, wx.OK | wx.ICON_WARNING)
    return True


def _stop(message):
    wx.MessageBox(message, NAME, wx.OK | wx.ICON_ERROR)


def describe(folder):
    notes, marks, private = portable.counts(folder)
    parts = [_("{n} notes").format(n=notes), _("{n} bookmarks").format(n=marks)]
    if private:
        parts.append(_("{n} private files").format(n=private))
    return ", ".join(parts)


def _offer(folder):
    """Copy the notes and settings of the copy that was used last, after asking."""
    found = portable.others(folder)
    if not found:
        return
    source = found[0]
    question = _("This copy of {name} starts for the first time. Another copy on this computer has your settings and {what}:"
                 "\n{folder}\n\nCopy them here? The other copy stays as it is.").format(
                     name=NAME, what=describe(source), folder=source)
    if wx.MessageBox(question, NAME, wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION) != wx.YES:
        return
    result = {}
    dialog = wx.ProgressDialog(NAME, _("Copying. This can take a few minutes."),
                               style=wx.PD_APP_MODAL | wx.PD_ELAPSED_TIME)
    ui.message(_("Copying. This can take a few minutes."))

    def work():
        try:
            result["left"] = portable.bring(source, folder)
        except Exception as error:
            result["error"] = error
    worker = threading.Thread(target=work)
    worker.start()
    while worker.is_alive():
        worker.join(0.2)
        dialog.Pulse()
        wx.SafeYield()
    dialog.Destroy()
    if "error" in result:
        message = _("Your notes and settings could not be copied: {err}\n\nThey are still in the other copy. This copy asks "
                    "again when it starts the next time.").format(err=result["error"])
        ui.message(message)
        wx.MessageBox(message, NAME, wx.OK | wx.ICON_WARNING)
        return
    message = _("Copied: your settings and {what}.").format(what=describe(folder))
    if result["left"]:
        message += " " + _("There was no room for some of the downloaded texts; the program downloads them again.")
    ui.message(message)
    wx.MessageBox(message, NAME, wx.OK | wx.ICON_INFORMATION)


# ----- only once -----

def alreadyOpen(folder):
    """(checker, open): open is True when the program is open with the same data folder; its window comes to the front.
    Two of them would write over each other's notes. The checker is kept as long as the program runs."""
    import hashlib
    name = f"{portable.FOLDER}-" + hashlib.sha1(str(folder.resolve()).lower().encode()).hexdigest()[:16]
    checker = wx.SingleInstanceChecker(name)
    if not checker.IsAnotherRunning():
        return checker, False
    return checker, sys.platform != "win32" or _bringToFront()


def _bringToFront():
    import ctypes
    from ctypes import wintypes
    user = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def look(window, _more):
        title = ctypes.create_unicode_buffer(500)
        user.GetWindowTextW(window, title, 500)
        if user.IsWindowVisible(window) and (title.value == NAME or title.value.endswith(f" - {NAME}")) \
                and _sameProgram(window):
            found.append(window)
        return True
    user.EnumWindows(look, 0)
    if not found or user.IsHungAppWindow(found[0]):
        return False                        # it has no window or does not answer: this one opens
    if user.IsIconic(found[0]):
        user.ShowWindow(found[0], 9)        # restore
    user.SetForegroundWindow(found[0])
    return True


def _sameProgram(window):
    """Whether the window is of this copy: an installed and a portable one can be open together."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = wintypes.HANDLE
    process = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(process))
    handle = kernel.OpenProcess(0x1000, False, process.value)       # only its name is asked
    if not handle:
        return True
    try:
        path, size = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768)
        if not kernel.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, path, ctypes.byref(size)):
            return True
        return os.path.normcase(os.path.realpath(path.value)) == os.path.normcase(os.path.realpath(sys.executable))
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))
