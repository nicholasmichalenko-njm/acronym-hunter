"""The Word template line of a template set (4.335.0, TS-4 of claude/stationkeeper-template-sets-direction.md): on the
bar over Styles, Formatting and Quick Parts, whether the set's Word template is made and still what the set says, and
one button that makes it. An effort's or program's set makes one for each volume, into the effort's setup folder; a
Global set makes one, into the output folder. Other Templates opens the page of the rest (Templates, with
Effort Profiles). Rules only (No AI); nothing leaves the PC."""
import html
import os
import sys

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QWidget

import diag
import effortset as ES
import settemplate as ST
from . import design as D, setplace as SP, setvaluesview as SVV

ON = ("styles", "effortfmt", "setfmt", "designs")             # the three pages of a set
MOST = 3                                                       # file names on the line; the rest are counted
TONE = {ST.NEW: "muted", ST.CURRENT: "ok", ST.CHANGED: "warn"}
EVERY_MS = 2000


class TemplateLine(QWidget):
    def __init__(self, host):
        super().__init__()
        self.host, self.now, self._seen = host, None, None
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        self.name = D.label("", None, wrap=False); h.addWidget(self.name)
        self.said = QLabel(""); h.addWidget(self.said)
        self.b_make = D.button("Make the Template", None, lambda: self.make()); h.addWidget(self.b_make)
        self.files = QLabel(""); self.files.setTextFormat(Qt.RichText); self.files.linkActivated.connect(lambda i: self.open(int(i)))
        h.addWidget(self.files, 1)
        self.b_more = D.button("More", None, None); m = QMenu(self.b_more); self.b_more.setMenu(m); h.addWidget(self.b_more)
        for text, fn in self.entries():
            m.addAction(text, fn)
        self.watch = QTimer(self); self.watch.setInterval(EVERY_MS); self.watch.timeout.connect(lambda: self.look())
        self.setVisible(False)

    def entries(self):
        """What its More holds; on a page with a bar of its own, that bar's More has them instead (stdbar.join)."""
        return (("Open the Folder", lambda: self.open_folder()), ("Other Templates", lambda: self.host.go("templates")))

    # ------------------------------------------------------------------ what is in view
    def place(self):
        return SVV.place(self.host)

    def rows(self, pl):
        R = getattr(self.host, "review", None)
        return ST.plan(pl, R.M if R is not None and pl.ws is not None else None, (self.host.efforts.get(pl.name) or {}) if pl.ws is not None else None)

    def show_for(self, step):
        on = step in ON and (ES.viewing_global() or SP.effort_open(self.host))
        self.setVisible(on)
        self.watch.start() if on else self.watch.stop()
        if on:
            self.refresh()

    def _stamp(self):
        """The set's own files and the effort's settings by their times: a change anywhere on these pages moves it."""
        pl, out = self.place(), []
        with pl.here():
            base = ES.base(pl.config_dir)
        for d in (base, os.path.join(base, "template_library"), pl.ws.root if pl.ws is not None else ""):
            try:
                out += [(e.name, e.stat().st_mtime_ns) for e in os.scandir(d) if e.is_file()] if d else []
            except OSError:
                pass
        return sorted(out)

    def look(self):
        """Every two seconds while it shows: read again when something it is made from was saved."""
        if self.isVisible() and self._stamp() != self._seen:
            self.refresh()

    def refresh(self):
        try:
            pl = self.place(); rows = self.rows(pl)
            self.now = st = ST.state(pl, rows)
            self._seen = self._stamp()
        except Exception:  # noqa: BLE001  the page still works without its line
            diag.swallowed()
            self.setVisible(False)
            return None
        many = pl.ws is not None and len(rows) > 1
        self.name.setText(f"{pl.name}'s Word Template{'s' if many else ''}" if pl.ws is not None else "Word Template")
        self.said.setText(st["state"])
        self.said.setStyleSheet(f"color:{D.tokens()[TONE[st['state']]]};background:transparent;font-weight:600")
        self.b_make.setText("Make Again" if st["files"] else "Make the Templates" if many else "Make the Template")
        self.b_make.setToolTip("One Word template for each volume: " + ", ".join(n for n, _s in rows) if many else "A Word template with this set's formatting, styles and Quick Parts")
        import roleaccess as RA
        self.b_make.setVisible(RA.builds_templates(self.host.profile()[0]))
        color, there = D.tokens()["accent"], [(i, p) for i, p in enumerate(st["files"]) if os.path.isfile(p)]
        said = ", ".join(f"<a style='color:{color}' href='{i}'>{html.escape(os.path.basename(p))}</a>" for i, p in there[:MOST])
        if st["files"] and not there:                              # nothing to be up to date: say what happened to it
            self.said.setText("The files were moved or deleted" if len(st["files"]) > 1 else "The file was moved or deleted")
            self.said.setStyleSheet(f"color:{D.tokens()['warn']};background:transparent;font-weight:600")
        self.files.setText(said + (f" and {len(there) - MOST} more" if len(there) > MOST else ""))
        return st

    # ------------------------------------------------------------------ the files
    def folder(self):
        """An effort's templates go where Setup puts its own; a Global set's in the output folder."""
        h = self.host
        if self.place().ws is None:
            return os.path.join(h.templates_page.folder(), "Global Sets")
        d = h.out_path("setup_documents") if h.effort_path else h.ws.root
        return os.path.join(d if os.path.isdir(d) or not os.path.splitext(d)[1] else os.path.dirname(d), "Templates")

    def make(self, word=None):
        """Returns the paths made, or None with the reason at the foot of the window."""
        pl = self.place()
        if word is None and sys.platform.startswith("win"):
            import prodwordgate as WG
            if WG.available():
                import prodword
                word = prodword.update_fields
        self.b_make.setEnabled(False); self.said.setText("Making..."); self.said.repaint()
        try:
            from . import offthread as OT                   # 4.375.0 (E42): Word held the window for 6 to 10 s
            folder, rows = self.folder(), self.rows(pl)
            made = OT.run(self.host, "Making the Word template", pl.name or "", lambda: ST.make(pl, folder, rows, word=word))
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"The Word template was not made ({e}).")
            made = None
        self.b_make.setEnabled(True)
        self.refresh()
        if made:
            diag.activity("set_template_made", files=len(made))
            self.host.status(f"{len(made)} Word templates are made." if len(made) > 1 else f"{os.path.basename(made[0])} is made.")
        return made

    def _start(self, path):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        return path if os.environ.get("AH_TEST") else QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def open(self, i):
        fs = (self.now or {}).get("files") or []
        return self._start(fs[i]) if i < len(fs) and os.path.isfile(fs[i]) else None

    def open_folder(self):
        fs = [p for p in (self.now or {}).get("files") or [] if os.path.isfile(p)]
        d = os.path.dirname(fs[0]) if fs else self.folder()
        if not os.path.isdir(d):
            self.host.status("No Word template is made yet.")
            return None
        return self._start(d)
