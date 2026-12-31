"""Settings > Backups > Put Settings Back... (4.378.0, D107 (1)): a day's backup picked, what each part would change said
before anything does, the parts to put back ticked. What is here now is kept as a backup of its own first. Stationkeeper
closes, puts them back and opens again, so nothing it holds in memory is written over them. Rules only (No AI); nothing
leaves the PC."""
import io
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QHeaderView,
                               QMessageBox, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import diag
import globalfolder as GF
import settingsback as SB
from saydate import day as say_day, moment as say_moment
from . import design as D


def _places():
    import app_gui as A
    return A.CONFIG_DIR, A.SETTINGS_FILE


class SettingsBackDialog(QDialog):
    def __init__(self, parent, folder, config_dir=None, settings_file=None):
        super().__init__(parent)
        cfg, st = _places()
        self.folder, self.cfg, self.st, self.linked = folder, config_dir or cfg, settings_file or st, bool(GF.folder())
        self.setWindowTitle("Put Settings Back"); self.resize(640, 480)
        v = QVBoxLayout(self)
        row = QHBoxLayout(); v.addLayout(row)
        row.addWidget(D.label("Backup from", "label"))
        self.pick = QComboBox(); self.pick.setAccessibleName("Backup from"); row.addWidget(self.pick, 1)
        self.other = D.button("Another File...", None, lambda: self.choose()); row.addWidget(self.other)
        self.said = D.label("", None); self.said.setWordWrap(True); v.addWidget(self.said)
        self.tree = QTreeWidget(); self.tree.setColumnCount(2); self.tree.setHeaderLabels(["What", "What Changes Here"])
        self.tree.setRootIsDecorated(False); self.tree.setSelectionMode(QAbstractItemView.NoSelection); self.tree.setWordWrap(True)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tree.itemChanged.connect(lambda *_a: self._ready())
        v.addWidget(self.tree, 1)
        self.stays = D.label("", "muted"); self.stays.setWordWrap(True); v.addWidget(self.stays)
        bb = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.go = bb.addButton("Put Back and Restart", QDialogButtonBox.AcceptRole)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); v.addWidget(bb)
        for path, when, kept in SB.backups(folder):
            self.pick.addItem(f"{say_moment(when)}, kept before settings were put back" if kept else say_day(when), path)
        self.pick.currentIndexChanged.connect(lambda _i: self.fill())
        self.fill()

    def choose(self, path=None):
        """path (tests): the file picked."""
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "A backup of Stationkeeper's settings", self.folder or "", "Backup (*.zip)")
        if path:
            self.pick.insertItem(0, os.path.basename(path), path)
            self.pick.setCurrentIndex(0)
            self.fill()

    def fill(self):
        self.tree.clear(); self.stays.setText("")
        path = self.pick.currentData()
        try:
            got = SB.plan(path, self.cfg, self.st, self.linked) if path else None
        except (OSError, ValueError) as e:
            self.said.setText(str(e) if isinstance(e, ValueError) else "The backup could not be opened."); self._ready()
            return
        if got is None:
            self.said.setText("There is no backup of the settings in the backup folder. Pick one with Another File...")
        elif not got["parts"]:
            self.said.setText("Nothing to put back: what is here is the same as in this backup.")
        else:
            self.said.setText("Ticked parts go back to how they were in this backup. What is here now is kept first, as a backup in the "
                              "same list. Stationkeeper saves your work, closes and opens again.")
        for d in (got or {}).get("parts", []):
            it = QTreeWidgetItem([d["name"], d["says"]]); it.setData(0, Qt.UserRole, d["key"])
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable); it.setCheckState(0, Qt.Checked); it.setToolTip(1, d["says"])
            self.tree.addTopLevelItem(it)
        self.stays.setText(" ".join((got or {}).get("stays", [])))
        self._ready()

    def keys(self):
        its = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        return [it.data(0, Qt.UserRole) for it in its if it.checkState(0) == Qt.Checked]

    def _ready(self):
        self.go.setEnabled(bool(self.keys()))


def run(page, dialog=None, restart=None):
    """dialog (tests): the window, answered. restart (tests): called instead of closing and opening again."""
    host = page.host
    d = dialog or SettingsBackDialog(page, page.backup_dir())
    if dialog is None and d.exec() != QDialog.Accepted:
        return None
    path, keys, where = d.pick.currentData(), d.keys(), d.folder or os.path.dirname(d.pick.currentData() or "")
    if not path or not keys:
        return None
    from . import winfit as W
    try:
        with open(path, "rb") as f:                                # before the window closes: closing writes today's backup
            blob = io.BytesIO(f.read())                            # again, over the one picked
    except OSError:
        host.status("The backup could not be opened, so nothing was changed.")
        return None
    if restart is None and not host.window().close():             # closing saves the work; it may say no
        return None
    try:
        got = SB.put_back(blob, d.cfg, d.st, keys, where, d.linked)
        diag.activity("settings_put_back", n=len(keys))
    except (OSError, ValueError) as e:
        diag.swallowed(); got = None
        QMessageBox.warning(None, "Put Settings Back", f"The settings could not all be put back ({type(e).__name__}). What was here is "
                            f"in the backup folder, as {SB.KEPT}.")
    if restart is None:
        W.go_again()
    else:
        restart()
    return got
