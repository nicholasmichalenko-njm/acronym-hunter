"""What a new Global version changed on this PC (4.378.0, D107 (3); his card pick 2026-12-31: "Finish two, drop one"). When
a version is taken, by itself as the app opens or with Use It Now, a window lists each change: the part, what changed, what
was here and what is here now. It does not stop the work; Close marks it as read. A version that changed nothing here says
nothing. globalfile keeps the notice. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QDialog, QDialogButtonBox, QHeaderView, QTreeWidget, QTreeWidgetItem, QVBoxLayout

import globalfile as GX
import prodfix as PF
from counted import s as _pl
from saydate import day as say_day
from . import design as D


SAY = {"True": "On", "False": "Off", "added": "There", "there": "There", "removed": "Not there", "(not there)": "Not there",
       "(not set)": "Not set", "as the version has it": "The version's", "changed": "What was here", "": "Empty"}


def words(r):
    """A row as a person reads it: [part, what, before, now]. The file's own keys (page.margin_top) become words."""
    what = str(r.get("what") or "")
    if "." in what and " " not in what and what.rsplit(".", 1)[1] in ("json", "csv", "docx", "dotx", "png", "txt", "xlsx"):
        what = what.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        what = "All of it" if r.get("part", "").casefold().startswith(what.replace("_", " ").casefold()[:8]) else what
    said = lambda x: "On or off" if x == "on" else PF.RULE_TEXT.get(x) or x.replace("_", " ").strip()      # noqa: E731
    what = " > ".join(said(x) for x in what.split(".") if x.strip())
    say = lambda v: SAY.get(str(v if v is not None else ""), str(v if v is not None else ""))      # noqa: E731
    return [str(r.get("part") or ""), what[:1].upper() + what[1:], say(r.get("was")), say(r.get("now"))]


class GlobalNotice(QDialog):
    def __init__(self, host, d):
        super().__init__(host)
        self.host = host
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(f"What Global Version {d['version']} Changed Here"); self.resize(760, 420)
        v = QVBoxLayout(self)
        n = len(d["rows"])
        by = " by " + d["by"] if d.get("by") else ""
        on = " on " + say_day(d["when"]) if d.get("when") else ""
        self.said = D.label(f"{n}{' or more' if n >= GX.MOST_ROWS else ''} change{_pl(n)}, shared{by}{on}." if by or on else
                            f"{n} change{_pl(n)}.", None)
        self.said.setWordWrap(True); v.addWidget(self.said)
        more = [d["note"]] if d.get("note") else []
        if d.get("replaced"):
            more.append(f"It replaced this PC's own changes in: {', '.join(d['replaced'])}. They are kept in {d.get('backup', '')}.")
        self.more = D.label("\n".join(more), "muted"); self.more.setWordWrap(True); self.more.setVisible(bool(more)); v.addWidget(self.more)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(["Part", "What", "Before", "Now"])
        self.tree.setRootIsDecorated(False); self.tree.setSelectionMode(QAbstractItemView.NoSelection); self.tree.setWordWrap(True)
        h = self.tree.header(); h.setStretchLastSection(True)
        for i, w in enumerate((160, 220, 170)):
            h.setSectionResizeMode(i, QHeaderView.Interactive); h.resizeSection(i, w)
        for r in d["rows"]:
            it = QTreeWidgetItem(words(r))
            for i in range(4):
                it.setToolTip(i, it.text(i)); it.setTextAlignment(i, Qt.AlignLeft | Qt.AlignTop)
            self.tree.addTopLevelItem(it)
        v.addWidget(self.tree, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(self.reject); v.addWidget(bb)

    def done(self, r):
        try:
            GX.seen(self.host.config_dir)
        except OSError:                                          # it is shown once more next time
            pass
        super().done(r)


def show(host):
    """The notice not read yet, in a window beside the work. Returns the window, or None when there is nothing to say."""
    d = GX.notice(host.config_dir)
    if not d or not d["rows"]:
        return None
    was = getattr(host, "global_notice", None)
    if was is not None:
        try:
            was.close()
        except RuntimeError:                                     # closed, and gone with it
            pass
    host.global_notice = GlobalNotice(host, d)
    host.global_notice.show()
    return host.global_notice
