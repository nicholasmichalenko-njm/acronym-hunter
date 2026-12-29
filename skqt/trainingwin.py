"""Stationkeeper Training, the slim reader trainer (TR2, 4.162.0; reader training direction, shape A, his choice of
2026-12-07 11:27 MT). Admin only: built on request and kept on his PCs (TR1). Four steps, one main button each (house
rule 8): 1 Samples (Learn from every effort on this PC, colleagues' files, past compliance matrices), 2 Check (only the
lines worth a look: Keep, Drop or Fix the text), 3 Teach (Teach the reader on this PC's processor, or the docTR GPU kit),
4 Keep it? (before and after on the lines the reader did not learn from; Keep on this PC, Put back, Share with everyone).
More: box text by hand (the Trainer) and Updates. Dropped from 2.72.0's five steps: Measure's per-area switches (an area
that got worse is still left out of the pack on its own) and the separate Load, Export and Undo buttons. The engine is
the same (corrections, studio, trainpack, tess_train, efftrain); nothing leaves the PC. No generative AI.
"""
import datetime, json, os
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView,
                               QInputDialog, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QProgressBar,
                               QPushButton, QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
import app_gui as eng
import diag
import corrections as CO
import studio as ST
from . import design as D
from . import progress as PR
from .commandbar import CommandBar
from counted import s as _pl

STEPS = (("samples", "1 Samples"), ("check", "2 Check"), ("teach", "3 Teach"), ("keep", "4 Keep it?"))
TITLES = {"samples": ("Samples", "What the reader learns from: your efforts, colleagues' files and past compliance matrices"),
          "check": ("Check", "Only the lines worth a look. Every other line is taught unless you drop it"),
          "teach": ("Teach", "Teach the reader on this PC's processor, offline, or with the GPU kit"),
          "keep": ("Keep it?", "Before and after, on lines the reader did not learn from"),
          "trainer": ("Box text by hand", "Box text the reader missed in a document or picture, and save it as a sample"),
          "updates": ("Updates", "Update packs for this program, and why it needs no administrator password")}
CHECK_COLS = ("Why", "Correct text", "Read as", "From", "State")


class TrainWorker(QThread):
    progress = Signal(str, float)
    done = Signal(object, str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            r = self.fn(lambda msg, frac=None: self.progress.emit(str(msg), -1.0 if frac is None else float(frac)))
            self.done.emit(r, "")
        except Exception as e:
            eng.log_error("Improve Reading failed")
            self.done.emit(None, f"{type(e).__name__}: {e}")


def _scroll(widget):
    outer = QVBoxLayout(widget); outer.setContentsMargins(0, 0, 0, 0)
    sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
    outer.addWidget(sc)
    inner = QWidget(); inner.setObjectName("page"); sc.setWidget(inner)
    v = QVBoxLayout(inner)
    v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
    return v


def _scroll(widget):
    outer = QVBoxLayout(widget); outer.setContentsMargins(0, 0, 0, 0)
    sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
    outer.addWidget(sc)
    inner = QWidget(); inner.setObjectName("page"); sc.setWidget(inner)
    v = QVBoxLayout(inner)
    v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
    return v


class TrainingWindow(QMainWindow):
    def __init__(self, app=None):
        super().__init__()
        self.app = app
        self.setWindowTitle(f"Stationkeeper Training {eng.APP_VERSION}: corrections in, a better reader out (100% local)")
        self.resize(1360, 880)
        self.score_rows, self.worker, self.train_fn, self.candidate, self.check_rows = [], None, None, None, []
        root = QWidget(); rh = QHBoxLayout(root); rh.setContentsMargins(0, 0, 0, 0); rh.setSpacing(0)
        rail = QWidget(); rail.setObjectName("railbox"); rail.setFixedWidth(220)
        rv = QVBoxLayout(rail); rv.setContentsMargins(D.SPACE["s"], 0, D.SPACE["s"], D.SPACE["m"]); rv.setSpacing(2)
        brand = QLabel("Training"); brand.setObjectName("brand"); rv.addWidget(brand)
        h = QLabel("TEACH THE READER"); h.setObjectName("railhead"); rv.addWidget(h)
        self.group = QButtonGroup(self); self.step_btns = {}
        for key, text in STEPS:
            b = QPushButton(text); b.setObjectName("rail"); b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self.go(k))
            self.group.addButton(b); self.step_btns[key] = b; rv.addWidget(b)
        rv.addStretch(1)
        ver = QLabel(f"Offline. No AI. {eng.APP_VERSION}"); ver.setObjectName("railhead"); rv.addWidget(ver)
        rh.addWidget(rail)
        col = QWidget(); cv = QVBoxLayout(col); cv.setContentsMargins(0, 0, 0, 0); cv.setSpacing(0)
        bar = QFrame(); bar.setProperty("bar", True)
        bh = QHBoxLayout(bar); bh.setContentsMargins(D.SPACE["xl"], D.SPACE["m"], D.SPACE["xl"], D.SPACE["m"])
        tcol = QVBoxLayout(); tcol.setSpacing(0)
        self.page_title = D.label("", "display", wrap=False); tcol.addWidget(self.page_title)
        self.page_sub = D.label("", "muted", wrap=False); tcol.addWidget(self.page_sub)
        bh.addLayout(tcol, 1)
        self.state = D.label("", "muted"); self.state.setAlignment(Qt.AlignRight | Qt.AlignVCenter); bh.addWidget(self.state)
        self.more_menu = QMenu(self)                     # the rare tools, by role: under More, never on the rail
        self.more_menu.addAction("Box text by hand (the Trainer)", lambda: self.open_trainer())
        self.more_menu.addAction("Updates and security", lambda: self.go("updates"))
        self.b_more = D.button("More", None, None, "Box text by hand, and updates")
        self.b_more.setMenu(self.more_menu); bh.addWidget(self.b_more)
        cv.addWidget(bar)
        self.stack = QStackedWidget(); cv.addWidget(self.stack, 1)
        foot = D.label("Offline: nothing leaves this PC. Training data and Knowledge Packs hold what was learned from internal "
                       "documents: approved SharePoint folder only, never GitHub.", "muted")
        foot.setContentsMargins(D.SPACE["xl"], D.SPACE["s"], D.SPACE["xl"], D.SPACE["s"]); cv.addWidget(foot)
        rh.addWidget(col, 1)
        self.setCentralWidget(root)
        self.toaster = D.Toast(self)
        self.pages, self.bars = {}, {}
        for key, build in (("samples", self._samples), ("check", self._check), ("teach", self._teach),
                           ("keep", self._keep), ("updates", self._updates)):
            w = QWidget(); w.setObjectName("page"); build(w); self.stack.addWidget(w); self.pages[key] = w
        from .trainerpage import TrainerPage
        self.trainer = TrainerPage(self)
        self.stack.addWidget(self.trainer); self.pages["trainer"] = self.trainer
        diag.activity("training_qt_started")
        self.refresh()
        self.go("samples")

    # ------------------------------------------------------------ shell
    def go(self, key):
        self.stack.setCurrentWidget(self.pages[key])
        if key in self.step_btns:
            self.step_btns[key].setChecked(True)
        else:                                            # a More page: no step is lit
            self.group.setExclusive(False)
            for b in self.step_btns.values():
                b.setChecked(False)
            self.group.setExclusive(True)
        t, sub = TITLES[key]
        self.page_title.setText(t); self.page_sub.setText(sub)

    def toast(self, text):
        self.toaster.show_text(text)

    def status(self, text):
        self.statusBar().showMessage(text, 9000)

    def _bar(self, v, key):
        cb = CommandBar(); self.bars[key] = cb; v.addWidget(cb)
        return cb

    def _next(self, v, key, text):
        row = QHBoxLayout(); row.addStretch(1)
        row.addWidget(D.button(text, None, lambda: self.go(key)))
        v.addLayout(row)

    def refresh(self):
        all_ = CO.samples()
        rej = sum(s["rejected"] for s in all_)
        ks = eng.knowledge_status()
        self.state.setText(f"{len(all_) - rej} lines to teach, {rej} dropped\n{ks.splitlines()[0] if ks else ''}")
        self.samples_refresh()
        self.fill()
        n, new = self.training_state()
        self.practice_refresh()
        self.lbl_teach.setText(f"{n} lines to teach ({new} new since the reader was last taught).")
        self.keep_refresh()

    @staticmethod
    def training_state():
        import tess_train
        n = len(tess_train.read_samples(eng.TRAIN_DIR))
        try:
            with open(os.path.join(eng.TRAIN_DIR, "model", "training_report.json"), encoding="utf-8") as f:
                last = json.load(f).get("samples", 0)
        except (OSError, ValueError):
            last = 0
        return n, max(0, n - last)

    # ------------------------------------------------------------ 1 samples
    def _samples(self, w):
        v = _scroll(w)
        card = D.Card("Samples", "Every fix made on the Acronyms page of your efforts, colleagues' files (what Send training "
                      "data... makes), and past compliance matrices, whose Keep and Drop decisions are learned as numbered "
                      "word buckets and counts only. Only efforts whose sensitivity is set and at most CUI are used.")
        cb = CommandBar(); self.bars["samples"] = cb; card.body.addWidget(cb)
        cb.add("Add colleagues' files...", lambda: self.import_packs(), "Training data files (.sktrain) from the approved folder")
        cb.add("Add past compliance matrices...", lambda: self.gather_matrices())
        cb.primary("Learn from every effort on this PC", lambda: self.learn_effort(),
                   "Every effort this PC knows whose sensitivity allows it; the same fix twice counts once")
        self.lbl_samples = card.add(D.label(""))
        v.addWidget(card)
        self._next(v, "check", "Next: 2 Check")
        v.addStretch(1)

    def samples_refresh(self):
        import complearn
        import workspace as W
        st = ST.load_state(eng.CONFIG_DIR)
        all_ = CO.samples()
        cs = complearn.Learner(eng.COMPLIANCE_LEARNED_FILE).summary()
        kept = W.read_json(self._efforts_keep(), {}) or {}
        smp = kept.get("samples", [])
        self.lbl_samples.setText(
            f"Corrected lines: {len(all_)} ({sum(s['rejected'] for s in all_)} dropped)\n"
            f"Fixes from efforts: {len(smp)} from {len({x.get('effort', '') for x in smp})} effort{_pl(len({x.get('effort', '') for x in smp}))}\n"
            f"Colleagues' files added: {len(CO.packs())}\n"
            f"Past compliance matrices: {len(st['matrices'])}; compliance decisions learned: {cs['decisions']}")

    @staticmethod
    def _efforts_keep():
        return os.path.join(getattr(eng, "DATA_DIR", eng.BASE_DIR), "training_data", "from_efforts.json")

    def import_packs(self, paths=None, ask=True, confirm_old=None):
        """Training data packs (.sktrain), each area filed where it belongs; older corrections packs (.zip) still import.
        2.97.0: a pack marked above CUI is refused; one made before 2.97 (no sensitivity) only when the person confirms
        it holds nothing above CUI (confirm_old (tests): True or False)."""
        import trainpack as TP

        def old_ok(p):
            if confirm_old is not None:
                return confirm_old
            if not ask:
                return True
            return QMessageBox.question(self, "Sensitivity not stated", f"{os.path.basename(p)} was made before Stationkeeper 2.97 "
                                        "and does not say its sensitivity. Import it only if you know it holds nothing above CUI "
                                        "(no Confidential, Secret or Top Secret). Import it?") == QMessageBox.Yes
        if paths is None:
            paths, _ = QFileDialog.getOpenFileNames(self, "Training data (from the approved SharePoint folder)", "",
                                                    "Training data (*.sktrain *.zip)")
        done, failed = [], []
        for p in paths or []:
            try:
                if p.lower().endswith(TP.EXT):
                    man, _d = TP.read(p)
                    why = TP.sensitivity_problem(man)
                    old = man.get("sensitivity") is None
                    if why and not (old and old_ok(p)):
                        raise TP.PackError(why)
                    r = TP.import_pack(p, os.path.join(getattr(eng, "DATA_DIR", eng.BASE_DIR), "training_data", "imported"),
                                       os.path.join(eng.CONFIG_DIR, "compliance_learned.json"),
                                       merge_fixes=eng.merge_pack_fixes, merge_ignore=eng.merge_pack_ignore, confirmed_old=old,
                                       samples_keep=os.path.join(getattr(eng, "DATA_DIR", eng.BASE_DIR), "training_data", "from_efforts.json"))
                    r["ocrfix"] += self._misread_fixes(r.get("misreads", []), "sent from an effort")      # TR0 (4.160.0)
                    r["reading"] += __import__("efftrain").to_lines(r.get("new_samples", []), os.path.join(os.path.dirname(
                        self._efforts_keep()), "from_efforts_crops"))     # LR1 (4.165.0): lines the reader is taught from
                    done.append(f"{os.path.basename(p)}: {r['reading']} misread lines and regions, {r['ocrfix']} OCR fixes, "
                                f"{r['compliance']} compliance decisions ({r['learned']} learned), {r['words']} word choices, "
                                f"{r.get('samples', 0)} fixes from efforts"
                                + (f" ({r['skipped']} already here)" if r["skipped"] else ""))
                    continue
                if not old_ok(p):                       # a corrections pack never says its sensitivity
                    raise TP.PackError("Not imported: its sensitivity was not confirmed (nothing above CUI is imported).")
                r = CO.import_pack(p)
                done.append(f"{os.path.basename(p)}: {r['lines']} lines, {r['regions']} regions"
                            + (f" ({r['skipped']} already here)" if r["skipped"] else ""))
            except (TP.PackError, CO.PackError) as ex:
                failed.append(f"{os.path.basename(p)}: {ex}")
            except Exception as ex:
                eng.log_error("Training data import failed")
                failed.append(f"{os.path.basename(p)}: {type(ex).__name__}")
        if done or failed:
            diag.activity("corrections_imported", files=len(done), errors=len(failed))
            self.refresh()
            if ask:
                QMessageBox.information(self, "Import", ("Imported:\n" + "\n".join(done) if done else "")
                                        + ("\n\nNot imported (nothing copied):\n" + "\n".join(failed) if failed else ""))
        return done, failed

    def learn_effort(self, folder=None, ask=True):
        """3.76.0: the effort is the training packet. TR2 (4.162.0): with no folder, every effort this PC knows whose
        sensitivity is set and at most CUI (trainpack.TrainingGather), with no folder to pick; with a folder, the effort
        folders under it. Misread letters become fixes for misread text on this PC; every sample is kept for teaching.
        Returns {"new", "fixes", "same", "efforts"}."""
        import efftrain as ET
        import workspace as W
        if folder is None:
            roots = self.effort_roots()
        else:
            roots = [dp for dp, _d, fs in os.walk(folder) if ET.FILE in fs][:50]
        keep = self._efforts_keep()
        have = W.read_json(keep, {}) or {}
        got = ET.learn(roots, have.get("ids", []), crops_to=os.path.join(os.path.dirname(keep), "from_efforts_crops"))
        fixes = self._misread_fixes([(x["read"], x["right"]) for x in got if x.get("kind") == "misread" and x.get("right")
                                     and x.get("read")], "learned from an effort")
        lines = ET.to_lines(got, os.path.join(os.path.dirname(keep), "from_efforts_crops"))   # LR1 (4.165.0)
        if got:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            W.write_json(keep, {"format": 1, "ids": list(have.get("ids", [])) + [x["id"] for x in got],
                                "samples": list(have.get("samples", [])) + got})
        out = {"new": len(got), "fixes": fixes, "lines": lines, "same": sum(len(ET.load(r)) for r in roots) - len(got), "efforts": len(roots)}
        diag.activity("training_learned_from_effort", n=len(got))
        self.refresh()
        if ask:
            QMessageBox.information(self, "Learn from every effort", f"{out['new']} new fix{_pl(out['new'], 'es')} from {len(roots)} effort{_pl(len(roots))}: "
                                    f"{out['fixes']} fix{_pl(out['fixes'], 'es')} for misread text; {out['lines']} line{_pl(out['lines'])} to teach the reader; "
                                    f"{out['same']} already learned."
                                    + (f"\nLeft out (sensitivity not set or above CUI): {', '.join(self.left_out[:6])}"
                                       if getattr(self, "left_out", None) else ""))
        return out

    def effort_roots(self):
        """The working folders of the efforts this PC knows that may give training data."""
        import effort as E
        from trainpack import TrainingGather
        g = type("Gather", (TrainingGather,), {})()
        g.efforts, g.matrix = E.Registry(os.path.join(eng.CONFIG_DIR, "efforts.json")), None
        roots = g.tp_effort_roots()
        self.left_out = list(getattr(g, "tp_left_out", []))
        return roots

    def _misread_fixes(self, pairs, note):
        """Misread letters from the efforts' samples become fixes for misread text on this PC. Returns how many."""
        import ocrfixes as OF
        n = 0
        for read, right in pairs:
            try:
                OF.add(read, right, note=note)
                n += 1
            except PermissionError:
                diag.swallowed()
        return n

    def gather_matrices(self, paths=None):
        if paths is None:
            paths, _ = QFileDialog.getOpenFileNames(self, "Past compliance matrices (Excel)", "", "Compliance matrix (*.xlsx)")
        if not paths:
            return []
        from .sensgate import training_gate              # 2.97.0: nothing above CUI; an unmarked file is declared
        said = []
        paths = [p for p in paths if training_gate(self, p, getattr(self, "declare_answer", None), said.append)]
        if said:
            self.toast(said[-1])
        if not paths:
            return []
        res = ST.gather_matrices(list(paths), eng.COMPLIANCE_LEARNED_FILE, eng.CONFIG_DIR)
        diag.activity("studio_matrices_gathered", files=len(res), items=sum(n for _f, n in res))
        self.refresh()
        self.toast(f"{len(res)} matrices gathered")
        return res

    # ------------------------------------------------------------ 2 check
    def _check(self, w):
        v = QVBoxLayout(w); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.lbl_check = D.label("", "muted"); v.addWidget(self.lbl_check)
        body = QHBoxLayout(); body.setSpacing(D.SPACE["m"]); v.addLayout(body, 1)
        self.table = QTableWidget(0, len(CHECK_COLS))
        self.table.setHorizontalHeaderLabels(list(CHECK_COLS))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        for k, wd in enumerate((150, 190, 160, 220, 80)):
            self.table.setColumnWidth(k, wd)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.itemSelectionChanged.connect(self.show_picture)
        self.table.itemDoubleClicked.connect(lambda _i: self.fix_text())
        body.addWidget(self.table, 1)
        side = D.Card("Picture"); side.setFixedWidth(360)
        self.pic = QLabel(); self.pic.setMinimumHeight(140); self.pic.setAlignment(Qt.AlignCenter)
        self.pic.setStyleSheet("background:#F8FAFC;border-radius:6px;")
        side.add(self.pic)
        self.lbl_pic = side.add(D.label("Select a line."))
        cb = CommandBar(); self.bars["check"] = cb; side.add(cb)
        cb.add("Drop", lambda: self.set_rejected(True), "Never teach this line")
        cb.add("Fix the text...", lambda: self.fix_text())
        cb.primary("Keep", lambda: self.set_rejected(False), "Teach this line")
        side.add(D.label("Double-click a row to fix its text.", "muted"))
        side.body.addStretch(1)
        body.addWidget(side)
        self._next(v, "teach", "Next: 3 Teach")

    def fill(self):
        import trainercheck as TC
        keep = set(self.selected())
        self.table.blockSignals(True)
        all_ = CO.samples()
        self.check_rows = TC.worth_a_look(all_, CO.TRAIN_DIR)
        self.table.setRowCount(len(self.check_rows))
        grey = D.color("muted")
        for i, (s, why) in enumerate(self.check_rows):
            for k, val in enumerate((why, s["text"], s["read"], s["source"], "Dropped" if s["rejected"] else "Taught")):
                it = QTableWidgetItem(val)
                it.setData(Qt.UserRole, s["rel"])
                if s["rejected"]:
                    it.setForeground(grey)
                self.table.setItem(i, k, it)
            if s["rel"] in keep:
                self.table.selectRow(i)
        self.table.blockSignals(False)
        n = len(self.check_rows)
        self.lbl_check.setText((f"{n} of {len(all_)} lines are worth a look: corrected two ways, already read right, or a "
                                "picture too small or blank. Every other line is taught." if n else
                                f"Nothing to check: all {len(all_)} lines are taught."))
        self.show_picture()

    def selected(self):
        rows = sorted({i.row() for i in self.table.selectedItems()})
        return [self.table.item(r, 0).data(Qt.UserRole) for r in rows if self.table.item(r, 0)]

    def select(self, rels):
        self.table.clearSelection()
        for r in range(self.table.rowCount()):
            if self.table.item(r, 0).data(Qt.UserRole) in rels:
                self.table.selectRow(r)

    def set_rejected(self, on, rels=None):
        """Drop (on) or Keep a line."""
        rels = rels or self.selected()
        if rels:
            CO.set_rejected(rels, on)
            if on:
                diag.activity("corrections_rejected", n=len(rels))
            else:
                diag.activity("corrections_accepted", n=len(rels))
            self.refresh()
            self.toast(f"{len(rels)} line{_pl(len(rels))} " + ("dropped: never taught" if on else "kept: taught"))
        return len(rels)

    def fix_text(self, rel=None, text=None):
        rel = rel or (self.selected()[:1] or [None])[0]
        if not rel:
            return False
        cur = next((s["text"] for s in CO.samples() if s["rel"] == rel), "")
        if text is None:
            text, ok = QInputDialog.getText(self, "Fix the text", "Correct text for this line:", QLineEdit.Normal, cur)
            if not ok:
                return False
        if not text or text.strip() == cur:
            return False
        ok = CO.set_text(rel, text)
        if ok:
            diag.activity("corrections_fixed")
            self.refresh(); self.select([rel])
        return ok

    def show_picture(self):
        sel = self.selected()
        if len(sel) != 1:
            self.pic.clear()
            self.lbl_pic.setText(f"{len(sel)} lines selected." if sel else "Select a line.")
            return
        rel = sel[0]
        pm = QPixmap(os.path.join(CO.TRAIN_DIR, rel.replace("/", os.sep)))
        if not pm.isNull():
            self.pic.setPixmap(pm.scaled(330, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.pic.clear()
        s = next((x for x in CO.samples() if x["rel"] == rel), {"text": "", "read": ""})
        why = next((w for x, w in self.check_rows if x["rel"] == rel), "")
        self.lbl_pic.setText(f"{why}\nCorrect text: {s['text']}\nRead as: {s['read']}")

    # ------------------------------------------------------------ 3 teach
    def _teach(self, w):
        v = _scroll(w)
        card = D.Card("Teach the reader", "Fine-tunes the Tesseract reader on the taught lines, on this PC's processor, "
                      "offline. Or make a package for the docTR GPU kit on an RTX card, then bring back its result. Either "
                      "way, step 4 shows before and after, and nothing changes until you keep it.")
        self.lbl_teach = card.add(D.label("", "title"))
        import practicewords as PW                       # 4.373.0 (PR-4): his lists as practice, only the ones ticked
        card.add(D.label("Practice words, drawn on this PC from the lists you tick and taught with your lines. Step 4 then scores each "
                         "type of picture, and the new reader can be kept only when no type reads worse.", "muted"))
        row, self.practice = QHBoxLayout(), {}
        for key, text in PW.LISTS:
            b = self.practice[key] = QCheckBox(text)
            b.clicked.connect(lambda _on=False: self._ticked()); row.addWidget(b)
        row.addStretch(1); card.body.addLayout(row)
        cb = CommandBar(); self.bars["teach"] = cb; card.body.addWidget(cb)
        cb.add("Make a GPU kit package...", lambda: self.prepare_package(),
               "Splits the lines into the train and check lists the docTR GPU kit reads")
        cb.add("Bring back the kit's result...", lambda: self.load_models(), "The kit's output folder (output\\models)")
        self.btn_teach = cb.primary("Teach the reader", lambda: self.improve())
        self.bar = QProgressBar(); self.bar.setRange(0, 100); self.bar.setValue(0); card.add(self.bar)
        self.stage = card.add(D.label("", "muted"))
        v.addWidget(card)
        v.addStretch(1)

    def practice_words(self):
        """{list: [words]} his lists hold now (the acronym databases ticked in Settings, and the corrected lines)."""
        import acrdbs
        import practicewords as PW
        return PW.words_of(acrdbs.raw_rows(), [s["text"] for s in CO.samples() if not s["rejected"]])

    def practice_refresh(self):
        import practicewords as PW
        words, on = self.practice_words(), ST.load_state(eng.CONFIG_DIR)["practice"]
        for key, text in PW.LISTS:
            b = self.practice[key]
            b.setText(f"{text} ({len(words[key]):,})"); b.setEnabled(bool(words[key])); b.setChecked(bool(words[key]) and key in on)

    def _ticked(self):
        st = ST.load_state(eng.CONFIG_DIR)
        st["practice"] = [k for k, b in self.practice.items() if b.isChecked()]
        ST.save_state(eng.CONFIG_DIR, st)

    def _default_train(self, say):
        """The corrected lines, and practice words from the lists ticked: drawn for this teaching, then deleted."""
        import shutil
        import practicewords as PW
        import tess_train
        out_dir = os.path.join(eng.TRAIN_DIR, "model")
        drawn, taught, held = os.path.join(out_dir, "practice"), [], {}
        words = PW.picked(self.practice_words(), ST.load_state(eng.CONFIG_DIR)["practice"])
        try:
            if words:
                say("Drawing practice words from your lists", None)
                taught, held = PW.make(drawn, words, n=max(200, min(1200, 2 * self.training_state()[0])))
                if not taught:
                    raise RuntimeError("No practice words could be drawn: no fonts were found on this PC. Untick the lists, then teach again.")
            return self._train_on(tess_train, out_dir, say, taught, held, dict(PW.TYPES))
        finally:
            shutil.rmtree(drawn, ignore_errors=True)

    @staticmethod
    def _train_on(tess_train, out_dir, say, taught, held, titles):
        current = os.path.join(eng.MODELS_DIR, eng.CUSTOM_TESS_MODEL + ".traineddata")
        return tess_train.train(eng.TESS_DIR, eng.TRAIN_DIR, out_dir, progress=say, current_model=current,
                                practice=taught, checks=held, titles=titles,
                                runner=lambda cmd, timeout=600: eng.run_tesseract_tool(cmd, b"", timeout, write_dirs=[out_dir]))

    def improve(self, wait=False):
        """Teach the reader on a worker thread. wait (tests): return the result when it is done. The new reader is not
        used until Keep (step 4)."""
        import tess_train
        if self.worker is not None:
            return None
        n, _new = self.training_state()
        if n < tess_train.MIN_SAMPLES and self.train_fn is None:
            self.stage.setText(f"{n} corrected lines: at least {tess_train.MIN_SAMPLES} are needed.")
            return None
        diag.activity("improve_reading_started")
        self.btn_teach.setEnabled(False); self.btn_teach.setText("Working...")
        self.bar.setRange(0, 0)
        self.worker = TrainWorker(self.train_fn or self._default_train)
        self.worker.progress.connect(self._progress)
        self.worker.done.connect(self._trained)
        self._result = None
        self.worker.start()
        if wait:
            self.worker.wait()
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()
            return self._result
        return self.worker

    def _progress(self, msg, frac):
        self.stage.setText(msg)
        if frac < 0 or 0.3 <= frac < 0.95:
            self.bar.setRange(0, 0)
        else:
            self.bar.setRange(0, 100); self.bar.setValue(int(frac * 100))

    def _trained(self, r, err):
        self.worker = PR.let_go(self.worker)
        self.btn_teach.setEnabled(True); self.btn_teach.setText("Teach the reader")
        self.bar.setRange(0, 100); self.bar.setValue(100 if r else 0)
        self._result = r if r is not None else {"error": err}
        if err:
            self.stage.setText("Stopped. Your reader was not changed.")
            self.candidate = {"error": err}
            diag.activity("improve_reading_failed")
        else:
            self.candidate = {"folder": os.path.dirname(r.get("model") or "") if r.get("better") else "", "report": r}
            self.stage.setText("Done. See 4 Keep it?")
            if r.get("better"):
                diag.activity("improve_reading_applied")
            else:
                diag.activity("improve_reading_not_applied")
        self.refresh()
        self.go("keep")

    def prepare_package(self, show=True):
        import trainerkit
        rep = trainerkit.build_training_package()
        diag.activity("training_package_prepared")
        if show:
            QMessageBox.information(self, "GPU kit package", rep)
        return rep

    def load_models(self, folder=None):
        """Bring back the kit's result: held for step 4, used only on Keep."""
        if folder is None:
            folder = QFileDialog.getExistingDirectory(self, "The GPU kit's output folder (output\\models)")
            if not folder:
                return None
        self.candidate = {"folder": folder, "kit": True}
        diag.activity("trained_models_brought_back")
        self.refresh()
        self.go("keep")
        return folder

    def open_trainer(self, path=None):
        """2.73.0: the Trainer is a page of this window. TR2: under More (Box text by hand)."""
        diag.activity("trainer_opened")
        self.go("trainer")
        if path:
            self.trainer.load_file(path)
        return self.trainer

    # ------------------------------------------------------------ 4 keep it?
    def _keep(self, w):
        v = _scroll(w)
        card = D.Card("Keep it?", "Keep uses the new reader on this PC only. Put back returns to the reader before it. When "
                      "you are satisfied (after a rescan of a real effort, say), Share with everyone makes the Knowledge "
                      "Pack for the approved folder. An area that got worse is left out of the pack on its own.")
        self.lbl_keep = card.add(D.label("", "title"))
        self.lbl_score = card.add(D.label(""))
        cb = CommandBar(); self.bars["keep"] = cb; card.body.addWidget(cb)
        cb.add("Put back", lambda: self.undo_knowledge(), "The reader and knowledge before the last change")
        cb.add("Fixes to share...", lambda: self.fixes_to_share(), "Only the misread fixes ticked go out with the reader")
        cb.add("Share with everyone...", lambda: self.build_pack())
        self.btn_keep = cb.primary("Keep", lambda: self.keep_reader(), "Use the new reader on this PC")
        self.lbl_know = card.add(D.label("", "muted"))
        card.add(D.label("Knowledge Packs contain what was learned from internal documents. Save them only to the approved "
                         "SharePoint folder: never GitHub, email or personal storage.", "crit"))
        v.addWidget(card)
        v.addStretch(1)

    def fixes_to_share(self, answer=None):
        """TL4 (4.274.0): tick the misread fixes that go out with Share with everyone (skqt/fixshareview)."""
        from .fixshareview import open_dialog
        got = open_dialog(self, eng.CONFIG_DIR, eng.read_ocr_fix_rows(), answer)
        if got is not None:
            self.status(f"{len(got)} misread fix{_pl(len(got), 'es go', ' goes')} out with the next reader; the rest stay on this PC.")
        return got

    def keep_refresh(self):
        import tess_train
        c = self.candidate or {}
        if not c:
            head, score = "Nothing new to keep. Teach the reader in step 3 first.", ""
        elif c.get("error"):
            head, score = "Teaching stopped. Your reader was not changed.", c["error"]
        elif c.get("kit"):
            head, score = "The GPU kit's reader is ready to keep.", f"From {c['folder']}. The kit's own report says how it read."
        elif c.get("folder"):
            head = "The new reader reads the held-back lines at least as well as the one you have."
            score = tess_train.describe(c["report"])
            if c["report"].get("fixed_examples"):
                score += "\n\nNow read correctly (was wrong before):\n" + "\n".join(f"  {t}    (was: {b})" for t, b in c["report"]["fixed_examples"])
            if c["report"].get("new_mistakes"):
                score += "\n\nNew mistakes to watch:\n" + "\n".join(f"  {t}    (now: {a})" for t, a in c["report"]["new_mistakes"])
        elif c["report"].get("worse"):
            worse = [t[0].lower() + t[1:] for t in c["report"]["worse"]]
            head = f"Nothing to keep. The new reader reads these worse than the one you have: {', '.join(worse)}."
            score = tess_train.describe(c["report"]) + "\n\nSave more corrected lines of that kind, or tick fewer lists, then teach again."
        else:
            head = "Not better: the reader you have reads the held-back lines as well or better. Nothing to keep."
            score = tess_train.describe(c["report"]) + "\n\nSave more corrected lines (varied pictures and fonts), then teach again."
        self.lbl_keep.setText(head); self.lbl_score.setText(score)
        self.btn_keep.setEnabled(bool(c.get("folder")))
        self.lbl_know.setText(eng.knowledge_status() + f"\nReaders to put back: {len(eng.list_knowledge_backups())}")

    def keep_reader(self):
        """Keep: the new reader is used on this PC (the reader before it is backed up for Put back)."""
        c = self.candidate or {}
        if not c.get("folder"):
            return None
        try:
            found = eng.load_trained_models(c["folder"])
        except Exception as e:
            eng.log_error("Keep the new reader failed")
            QMessageBox.warning(self, "Not kept", f"{e}\n\nNothing was changed.")
            return None
        self.candidate = None
        diag.activity("trained_models_loaded", n=len(found))
        self.refresh()
        self.status("Kept: " + ", ".join(found) + " on this PC. Put back returns to the reader before it.")
        return found

    def undo_knowledge(self):
        what = eng.restore_last_knowledge_backup()
        msg = f"Put back the reader and knowledge from {what}." if what else "Nothing to put back."
        if what:
            diag.activity("knowledge_undone")
        else:
            diag.activity("knowledge_undo_nothing")
        self.status(msg)
        self.refresh()
        return what

    def measure(self):
        """The scorecard behind Share with everyone: an area that got worse is left out (no switches, TR2)."""
        st = ST.load_state(eng.CONFIG_DIR)
        report = None
        try:
            with open(os.path.join(eng.TRAIN_DIR, "model", "training_report.json"), encoding="utf-8") as f:
                report = json.load(f)
        except (OSError, ValueError):
            pass
        have = [n for n, _p in eng._knowledge_sources()]
        self.score_rows = ST.scorecard(CO.samples(), eng.load_ocr_fixes(), eng.load_ocr_ignore(), report,
                                       ST._matrices(st["matrices"]), have, left_out=[])
        diag.activity("studio_measured", rows=len(self.score_rows))
        return self.score_rows

    def build_pack(self, path=None, linked=None):
        """Share with everyone: one Knowledge Pack (.skknow) of what this PC keeps. TR4 (4.163.0): with a linked folder
        this PC can write to, it goes there as the next reader version (readerfolder), and every PC takes it by itself;
        otherwise (or with path, tests) it is saved as a file for Install a Knowledge Pack.... linked (tests): the
        linked folder; None reads Settings."""
        import globalfolder as GF
        import readerfolder as RF
        self.measure()
        if not any(r["include"] for r in self.score_rows):
            QMessageBox.information(self, "Share with everyone", "Nothing to share: every area is empty or got worse.")
            return None
        linked = GF.folder() if linked is None else linked
        if path is None and linked and GF.can_update(linked):
            import tempfile
            with tempfile.TemporaryDirectory() as td:
                info = self.build_pack(os.path.join(td, RF.PACK))
                try:
                    man = RF.share(RF.where(linked), os.path.join(td, RF.PACK), note=info.get("notes", "") if info else "")
                except OSError as e:
                    QMessageBox.warning(self, "Not shared", f"The linked folder could not be written ({e}). Nothing was shared.")
                    return None
            RF.set_in_use(eng.CONFIG_DIR, man["version"])
            diag.activity("reader_shared", n=man["version"])
            self.status(f"Shared as reader version {man['version']} in the linked folder. Every PC takes it when Stationkeeper "
                        "opens, or within two minutes.")
            self.toast(f"Reader version {man['version']} shared")
            return dict(info or {}, shared=man["version"])
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Save the Knowledge Pack (approved SharePoint folder)",
                                                  ST.default_name(datetime.date.today()), f"Knowledge Pack (*{ST.EXT})")
            if not path:
                return None
        n, _new = self.training_state()
        info = eng.make_knowledge_pack(path, f"Taught on {n} lines, {datetime.date.today():%Y-%m-%d}",
                                       include=ST.included_files(self.score_rows), scorecard=self.score_rows)
        diag.activity("studio_pack_built", files=len(info["files"]))
        kept = sorted({r["title"] for r in self.score_rows if r["include"]})
        out = sorted({r["title"] for r in self.score_rows if not r["include"] and r["files"]})
        self.status(f"Saved {os.path.basename(path)}. In the pack: {', '.join(kept)}."
                    + (f" Left out: {', '.join(out)}." if out else ""))
        self.toast("Knowledge Pack saved")
        return info

    # ------------------------------------------------------------ more: updates
    def _updates(self, w):
        v = _scroll(w)
        from . import updates as UP                      # 2.76.0: update packs, and why no admin password is needed
        self.up = UP.updates_card(self)
        self.up.lbl.setWordWrap(True)
        v.addWidget(self.up)
        v.addWidget(UP.security_card())
        v.addStretch(1)
