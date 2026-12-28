"""Graphics Review for people who only review (4.360.0, open item 286; graphics direction page, "The reviewer's round trip,
tested", The design), part of its window (skqt/grwin.py). Three things: a Review Pack opens on the first picture that needs
this person's look, and Files says why on the others until each is seen; Not Approved with nothing said asks once what needs
to change; Send Review saves this effort's Review Pack in the folder used last and shows it there. That folder may be one
OneDrive keeps in step with SharePoint: OneDrive does the upload, this program reaches no network, so it says where the
file was saved and never that it was sent."""
import os
import subprocess
import sys

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QMenu, QToolButton

import grjoin as J
import grmodel as M

from . import grdialogs as D
from . import grstyle as S

ANOTHER = "Choose Another Folder"


def pick_folder(win, start):
    return QFileDialog.getExistingDirectory(win, "Where to save this effort's Review Packs", start or os.path.expanduser("~"))


def show_file(path):
    """The file's folder in Windows Explorer, the file selected."""
    if os.environ.get("AH_TEST"):
        return
    path = os.path.normpath(path)
    if sys.platform.startswith("win"):
        try:
            exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "explorer.exe")    # Windows' own, by its full path
            subprocess.Popen('"%s" /select,"%s"' % (exe, path))    # Explorer reads its own quotes, so this is one string
            return
        except OSError:
            pass
    QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))


class SendBack:
    _hold = False                                        # packs are being opened: nothing on the screen counts as seen yet

    # ---------------------------------------------------------------- what needs a look
    def looks(self):
        """{picture id: why}, for the Files cards. The picture on the screen, at its newest version, is seen
        (picture() answers only for the newest)."""
        if self.pid and not self._hold and self.picture():
            self.here.seen(self.eid, self.me, self.pid)
        return self.here.looks(self.eid, self.me)

    def look_first(self):
        """After a pack: the first picture that needs this person's look, or the one on the screen when none does."""
        due = self.here.looks(self.eid, self.me)
        pid = next((p["id"] for p in M.live_pictures(self.st) if p["id"] in due), self.pid)
        if pid:
            self.pick_version(pid, M.newest(M.picture(self.st, pid))["n"])

    # ---------------------------------------------------------------- what needs to change
    def why_not(self, word):
        """The words to post with this decision: "" for none, None to go back."""
        if word != M.NOT_APPROVED or not M.live(self.st, self.pid, self.n, self.me):
            return ""
        p = M.picture(self.st, self.pid)
        return "" if J.said_why(p, self.version(), self.me) else D.ask_change(self, p["name"])

    def decide(self, word):
        if not self.pid:
            return
        p = self.picture()
        k = len(J.to_check(p)) if p and M.live(self.st, self.pid, self.n, self.me) else 0
        if k and not D.ask(self, "Decide", "%d comment%s from earlier versions %s not checked." % (
                k, "" if k == 1 else "s", "is" if k == 1 else "are"), ["Decide Anyway", "Go Back"]):
            self.refresh()                                    # the button pressed lifts again
            return
        if not self.settle("Decide", pid=self.pid):
            self.refresh()
            return
        words = self.why_not(word)
        if words is None:
            self.refresh()
            return
        self.commit(J.decide_saying, self.st, self.pid, self.n, self.me, word, words)

    # ---------------------------------------------------------------- Send Review
    def send_button(self):
        b = self.send_btn = QToolButton()
        b.setText("Send Review"); b.setObjectName("send"); b.setCursor(Qt.PointingHandCursor)
        b.setPopupMode(QToolButton.MenuButtonPopup)
        b.setStyleSheet(S.send_sheet())
        m = QMenu(b)
        m.addAction("Change Folder...", self.change_folder)
        b.setMenu(m)
        b.clicked.connect(lambda: self.send_review())
        return b

    def send_state(self):
        folder = self.here.folder(self.eid)
        self.send_btn.setEnabled(bool(M.live_pictures(self.st)))
        self.send_btn.setToolTip("Saves this effort's Review Pack in %s and shows it there" % (folder or "a folder you pick"))

    def change_folder(self):
        folder = pick_folder(self, self.here.folder(self.eid))
        if folder:
            self.here.set_folder(self.eid, folder)
            self.send_state()
            self.statusBar().showMessage("Send Review saves in %s from now on." % folder, 8000)
        return folder

    def send_review(self):
        if not self.settle("Send Review", eids=[self.eid]):
            self.refresh()
            return None
        why = self.save()                                # "", or why it could not be written
        if why:
            D.tell(self, "Send Review", "Your last changes could not be saved, so no Review Pack was made: " + why)
            return None
        self.refresh()
        folder = self.here.folder(self.eid) or pick_folder(self, "")
        while folder:
            try:
                if not os.path.isdir(folder):
                    raise FileNotFoundError
                path = self.store.export_packs([self.eid], self.me, folder)[0]
                break
            except OSError as e:
                why = ("%s cannot be reached." % folder if not os.path.isdir(folder) else
                       "The Review Pack could not be saved in %s: %s." % (folder, e.strerror or e))
                if D.ask(self, "Send Review", why + " Nothing was saved.", [ANOTHER, "Cancel"]) != ANOTHER:
                    return None
                folder = pick_folder(self, os.path.dirname(folder))
        else:
            return None
        self.here.set_folder(self.eid, folder)
        self.send_state()
        self.statusBar().showMessage("Saved in %s as %s." % (folder, os.path.basename(path)), 15000)
        show_file(path)
        return path
