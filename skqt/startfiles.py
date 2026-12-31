"""Start an effort from files and folders, in one window (4.376.0, step SF-1 of claude/stationkeeper-documents-hub-direction.md,
"Start an effort from files and folders"). Nicholas 2026-12-30: "Id like to be able to upload files for an effort and have
it start an effort form there. Right now I need to name an effort before uplaoding files"; his cards the same day: "One
window for effort and files" and "Straight to the Start an Effort window".

The files are read first, as Add Documents reads them, against an empty effort in a temporary folder (Stage), so every row
has its type and folder before there is an effort. Where the effort goes is startplace.settle's: the folder picked, his
folders copied somewhere else, or the default folders. Nothing is made until the button is pressed; Cancel keeps nothing.
A list at the top sends the files to an effort or program there already, through its own Add Documents window.
Rules only; nothing leaves the PC."""
import os
import shutil
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QHBoxLayout, QLineEdit, QRadioButton, QVBoxLayout, QWidget

import diag
import docintake as DI
import homes as HM
import startplace as SP
from counted import s as _pl
from . import design as D, docfolderpick as DFP, starteffort as SE
from .progress import JobWorker, TaskPanel, let_go

NEW = (HM.NEW_EFFORT, None)


class Stage:
    """The effort as it would be, with nothing in it: the folders a row can pick, and no documents."""

    def __init__(self, base, st, name):
        import docfolders as F
        import docversions as DV
        import effortfolders as EF
        import effortlib as EL
        import effortrec as RR
        import workspace as W
        self.dir = os.path.join(base, str(len(os.listdir(base)) + 1))
        root = os.path.join(self.dir, "Effort"); os.makedirs(root)
        path = os.path.join(root, "x.xlsx")
        data = W.data_dir_for(path); os.makedirs(data)
        if not st["own"]:
            EF.create_all(path, {"Effort": name}); F.start(path)
        elif not os.path.isdir(st["root"]):
            for p in set(st["places"].values()):
                os.makedirs(os.path.join(root, *[x for x in p.split("/") if x]), exist_ok=True)
        self.lib = EL.attach(DV.Library(os.path.join(data, "documents")).load(), path)
        if st["own"] and os.path.isdir(st["root"]):          # his folder as it is: read, never written
            self.lib.effort_root = st["root"]
        self.rec = RR.Record(data)


def key_of(st):
    """What the rows' folders depend on: the table is made again only when this changes."""
    if not st["own"]:
        return ("default",)
    return ("folder", st["root"]) if os.path.isdir(st["root"]) else ("copied", tuple(sorted(st["places"].items())))


class StartFiles(QDialog):
    def __init__(self, host, paths=()):
        super().__init__(host)
        self.host, self.made, self.into_home = host, None, None
        self.got = {"files": [], "tops": []}
        self.plan, self.table, self.key, self.worker, self.stopped = [], None, None, None, ""
        self.here_by = self.name_by = self.held = False                  # set by the person: never filled in again
        self.stage_dir = tempfile.mkdtemp(prefix="sk_start_")
        self.setWindowTitle("Start an Effort"); self.resize(1280, 680); self.setAcceptDrops(True)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["s"])
        self.form = QFormLayout(); self.form.setSpacing(D.SPACE["s"]); v.addLayout(self.form)
        self.into = QComboBox(); self.into.setAccessibleName("Add the files to")
        homes = [c for c in HM.choices(host.efforts, host.effort_name if host.ws is not None else "") if c["key"][0] == HM.HOME]
        self.into.addItem("A New Effort", NEW)
        for c in homes:
            self.into.addItem(c["label"], c["key"])
        self.form.addRow("Add To", self.into)
        self.name = QLineEdit(); self.name.setPlaceholderText("Effort name"); self.form.addRow("Effort Name", self.name)
        self.place = QWidget(); pv = QVBoxLayout(self.place); pv.setContentsMargins(0, 0, 0, 0); pv.setSpacing(4)
        self.here = QRadioButton("Use This Folder"); self.other = QRadioButton("Save Somewhere Else")
        self.saved = SE.SavedIn(host)
        for x in (self.here, self.other, self.saved):
            pv.addWidget(x)
        self.other.setChecked(True)
        self.form.addRow("Saved In", self.place)
        self.starts = QComboBox(); self.starts.setToolTip("The Global template set whose formatting, styles and Quick Parts this effort starts with")
        import globalsets as GSS
        for s in sorted(GSS.sets(host.config_dir), key=lambda s: s["for"] != "efforts"):
            self.starts.addItem(s["name"], s["id"])
        self.form.addRow("Starts From", self.starts)
        self.where = D.label("", "muted"); self.where.setTextInteractionFlags(Qt.TextSelectableByMouse); v.addWidget(self.where)
        self.panel = TaskPanel(on_stop=self._stop); v.addWidget(self.panel)
        self.holder = QVBoxLayout(); v.addLayout(self.holder, 1)
        self.none = D.label("Add files or a folder, or drop them here. An effort can start with none.", "muted")
        self.none.setAlignment(Qt.AlignCenter); self.holder.addWidget(self.none, 1)
        foot = QHBoxLayout(); v.addLayout(foot)
        self.files_btn = D.button("Add Files...", None, lambda: self.more(DFP.ask_files(self)), "More files for this list")
        self.folder_btn = D.button("Add a Folder...", None, lambda: self.more(DFP.ask(self)), "Everything in a folder and in the folders inside it")
        foot.addWidget(self.files_btn); foot.addWidget(self.folder_btn); foot.addStretch(1)
        foot.addWidget(D.button("Cancel", None, self.reject))
        self.start_btn = D.button("Start Effort", "primary", self.start); self.start_btn.setDefault(True); foot.addWidget(self.start_btn)
        self.name.textEdited.connect(lambda _t: setattr(self, "name_by", True))
        self.name.textChanged.connect(lambda _t: self.settle())
        for b in (self.here, self.other):
            b.clicked.connect(lambda _c=False: setattr(self, "here_by", True))
        self.here.toggled.connect(lambda _on: self.settle())
        self.saved.changed.connect(self.settle)
        self.into.currentIndexChanged.connect(lambda _i: self.settle())
        self.settle()
        if paths:
            self.more(paths)

    # ------------------------------------------------------------ the files
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and not self.reading():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.more([os.path.normpath(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()])

    def reading(self):
        return self.worker is not None

    def more(self, paths):
        """Files and folders, beside the ones here: read in the background, with the answers given so far kept."""
        if not paths or self.reading():
            return False
        now = SP.gather(paths)
        had = {os.path.normcase(p) for p, _r in self.got["files"]}
        new = [f for f in now["files"] if os.path.normcase(f[0]) not in had]
        if not new:
            self.host.status("There is nothing new to add there.")
            return False
        want = {"files": self.got["files"] + new, "tops": self.got["tops"] + [t for t in now["tops"] if t not in self.got["tops"]]}
        want["tops"] = [t for t in want["tops"] if not any(t != o and SP.inside(t, o) for o in want["tops"])]
        read = {e["path"]: e["sents"] for e in self.plan if e.get("sents")}
        lib, files = Stage(self.stage_dir, {"own": True, "root": "", "places": {}}, "").lib, want["files"]
        self.stopped = ""
        self.worker = JobWorker(lambda prog, stop: DI.plan(lib, [p for p, _r in files], lambda p: read.get(p) or DI.read(p), prog, stop, dict(files),
                                                           None, "replace"), reads=True)
        self.worker.progress.connect(self.panel.step)
        self.worker.done.connect(lambda res: self._read(want, res))
        self.panel.start(f"Reading {len(files)} document{_pl(len(files))}", "Getting ready")
        self.settle()
        self.worker.start()
        return True

    def _stop(self):
        if self.worker is not None:
            self.worker.stop_asked = True

    def _read(self, want, res):
        if self.worker is None:                              # cancelled
            return
        self.worker = let_go(self.worker)
        if isinstance(res, DI.Spill):                        # marked above CUI: nothing read is kept
            from .sensgate import spill_stop
            self.got, self.plan, self.stopped = {"files": [], "tops": []}, [], "Stopped: a document is marked above CUI."
            self._drop_table()
            self.panel.failed("Stopped: a document is marked above CUI", res.text(),
                              "Nothing was copied or added. Leave the file where it is and tell your security officer.")
            spill_stop(self.host, res)
        elif isinstance(res, DI.Stopped):
            self.panel.stopped("Reading stopped", "None of those files were added to the list.", "Add them again when you are ready.")
        elif isinstance(res, Exception):
            self.panel.failed("The documents could not be read", f"Reading stopped with an error ({type(res).__name__}). Nothing was added.",
                              "Try fewer files, or Help > Create a support file and send it in.")
        else:
            keep = self.table.answers() if self.table is not None else {}
            self.got, self.plan, self.key = want, res, None
            self._drop_table(); self._keep = keep
            self.panel.done("Read"); self.panel.dismiss()
            self.held = True             # one table for all of it, made by settle below
            if not self.name_by and not self.name.text():
                self.name.setText(HM.free_name(self.host.efforts, SP.suggest_name(want)))
            if SP.can_use(want) and not self.here_by and not self.saved.folder():
                self.here.setChecked(True)
            self.held = False
        self.settle()

    # ------------------------------------------------------------ where it goes
    def _spot(self):
        """startplace.settle's answer, with this PC's own reasons why not."""
        import effortfolders as EF
        name = self.name.text().strip()
        at = {n: EF.root((self.host.efforts.get(n) or {}).get("path") or "") for n in self.host.efforts.names()}
        here = SP.can_use(self.got) and self.here.isChecked()
        st = SP.settle(self.got, name, self.saved.folder(), here, [r for r in at.values() if r])
        if not here:
            st["why"] = SE.saved_in_problem(self.host, self.saved.folder()) or st["why"]
        elif SE._inside(st["root"], SE.backup_folder(self.host)):
            st["why"] = "That is the Effort Backup folder, which only mirrors efforts. Choose another folder."
        used = HM.check_new(self.host.efforts, name)
        if st["root"]:
            k = os.path.normcase(os.path.abspath(st["root"]))
            mine = next((n for n, r in at.items() if r and os.path.normcase(os.path.abspath(r)) == k), "")
            if mine and not here and used:               # a name was typed, not a folder picked: say that
                st["why"] = used
            elif mine:
                st["why"] = f"That folder is the effort {mine} already. To add files to it, pick {mine} in Add To."
        st["why"] = st["why"] or used
        return st

    def home(self):
        """The effort or program picked at the top, or "" for a new one."""
        k = self.into.currentData()
        return k[1] if k and k[0] == HM.HOME else ""

    def settle(self):
        """Show what the answers so far mean: which questions are left, the table, the line and the button."""
        if self.held:
            return self.spot
        home, use = self.home(), SP.can_use(self.got)
        self.form.setRowVisible(self.into, self.into.count() > 1)
        for w in (self.name, self.place):
            self.form.setRowVisible(w, not home)
        self.form.setRowVisible(self.starts, not home and self.starts.count() > 1)
        self.here.setVisible(use); self.other.setVisible(use)
        self.saved.setVisible(not use or not self.here.isChecked())
        self.here.setText(f"Use This Folder: {self.got['tops'][0]}" if use else "Use This Folder")
        st = self.spot = self._spot()
        self._show_table(st)
        busy = self.reading()
        for b in (self.files_btn, self.folder_btn):
            b.setEnabled(not busy)
        n = self.count()
        docs = f"{n} Document{_pl(n)}"
        if home:
            self.where.setText(f"The files open in Add Documents for {home}, with these answers.")
            self.start_btn.setText(f"Add {docs} to {home}...")
            self.start_btn.setEnabled(bool(n) and not busy)
        else:
            self.where.setText(self.stopped or st["why"] or self._goes(st))
            self.start_btn.setText(f"Start Effort with {docs}" if n else "Start Effort")
            self.start_btn.setEnabled(not busy and not st["why"] and not self.stopped)
        return st

    def _goes(self, st):
        n, root = st["copies"], st["root"]
        if st["own"] and not n:
            return f"Nothing is copied or moved. The effort's list and its app data are added to {root}."
        if st["own"] and os.path.isdir(root):
            return f"{n} file{_pl(n)} {'is' if n == 1 else 'are'} copied into {root}. Nothing there is moved or renamed."
        if st["own"]:
            return f"The files are copied to {root}, in the same folders. The originals stay where they are."
        return f"Its folder: {root}" + (". The files are copied there, and the originals stay where they are." if n else "")

    # ------------------------------------------------------------ the table
    def _drop_table(self):
        if self.table is not None:
            self.holder.removeWidget(self.table)
            self.table.hide(); self.table.deleteLater()
        self.table, self.key = None, None

    def _show_table(self, st):
        """The rows, made again only when the folders they can pick are others. The types and details stay; a folder picked
        by hand stays while the folders are the same ones."""
        self.none.setVisible(not self.plan and not self.reading())
        if not self.plan or self.reading():
            if self.table is not None:
                self.table.setEnabled(not self.reading())
            return
        if not st["places"] and st["own"]:                   # no place yet: his folders, as they would be copied
            st = SP.settle(self.got, "x", os.path.join(self.stage_dir, "none"))
        k = key_of(st)
        if self.table is not None and self.key == k:
            self.table.setEnabled(True)
            return
        from .adddocs import AddDialog
        keep = self.table.answers() if self.table is not None else self.__dict__.pop("_keep", {})
        same = self.key is None and k == self.__dict__.get("_was")
        stage = Stage(self.stage_dir, st, self.name.text().strip() or "Effort")
        for e in self.plan:
            e["keep"] = st["places"].get(e["path"], "") if st["own"] else None
        if self.table is not None:                           # the same files somewhere else: their rows stay
            self.table.setEnabled(True)
            self.key = self._was = k
            self.table.move_to(stage.lib, stage.rec); self.table.restore(keep, folders=False)
            return
        self.held = True                                     # the list is made in steps: nothing is worked out in between
        try:
            t = AddDialog(self, self.plan, stage.lib, stage.rec, embedded=True)
        finally:
            self.held = False
        t.restore(keep, folders=same)
        t.changed.connect(self._counted)
        self.table, self.key, self._was = t, k, k
        self.holder.addWidget(t, 1); t.show()

    def _counted(self):
        if self.table is not None:
            self.settle()

    def count(self):
        """How many documents the list would add."""
        t = self.table
        return sum(1 for r in t.left() if t.kind(r) != "skip") if t is not None else 0

    # ------------------------------------------------------------ start
    def start(self):
        if not self.start_btn.isEnabled():
            return None
        if self.home():
            return self._send(self.home())
        t, st, host = self.table, self.spot, self.host
        if t is not None and not t.ready():
            return None
        name, lp = self.name.text().strip(), host.library_page
        path = SP.list_path(st["root"], name) if st["own"] else SE.list_path(self.saved.folder(), name)
        plan = t.result_plan() if t is not None else []
        lp._adding = True                                    # the folder check waits: these files are about to be added
        try:
            made = SE.start_effort(host, {"name": name, "path": path, "first_use": "volume", "own_layout": st["own"], "files": self.count(),
                                          "starts_from": self.starts.currentData() or "efforts"})
        finally:
            lp._adding = False
        if not made:
            self.where.setText(host.statusBar().currentMessage() or "The effort was not created.")
            return None
        if made != name:                                     # the folder held an effort, and he opened it
            return self._send(made)
        self.made = made
        diag.activity("effort_started_from_files", n=len(plan))
        if self.count():
            from . import addplan
            host.go("library"); lp.refresh(); lp.lock(True)
            addplan.run(lp, plan)
        self.accept()
        return made

    def _send(self, name):
        """Open that effort or program on its own Add Documents window, with the files and the answers given here."""
        host, lp = self.host, self.host.library_page
        if (host.ws is None or host.effort_name != name) and not host.open_effort(name):
            return None
        host.effort_box.setCurrentText(name)
        files, keep, read = self.got["files"], self.table.answers() if self.table is not None else {}, {e["path"]: e["sents"] for e in self.plan if e.get("sents")}
        self.made = name
        self.accept()
        host.go("library"); lp.refresh()
        lp._carry = keep
        if lp.add([p for p, _r in files], folders=dict(files), reader=lambda p: read.get(p) or DI.read(p)) is None:
            lp._carry = None
        return name

    def done(self, r):
        self.worker = let_go(self.worker) if self.worker is not None else None
        shutil.rmtree(self.stage_dir, ignore_errors=True)
        super().done(r)


def start(host, paths=()):
    """Files or folders with nothing open (the Overview's drop box and its two buttons), or none: the window. Returns the
    effort's name, or None."""
    from .doorsview import CANNOT_READ
    paths = [p for p in paths or () if p]
    keep = [p for p in paths if os.path.isdir(p) or p.lower().endswith(DI.FILE_TYPES)]
    if paths and not keep:
        host.status(CANNOT_READ)
        return None
    if keep and not SP.gather(keep)["files"]:
        host.status("No documents (Word, PDF, PowerPoint, Excel, text) in that folder.")
        return None
    dlg = StartFiles(host, keep)
    dlg.exec()
    return dlg.made


def choose_folder(host):
    got = DFP.ask(host)
    return start(host, got) if got else None
