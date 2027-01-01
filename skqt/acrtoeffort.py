"""Move to an effort... from the Acronym Finder (4.95.0; UX decision 114; acrcarry holds the rules). The same window
Quick tools' Shred uses (skqt/quickview: Move to, with A new effort first and then each effort by name; a new effort
asks its name and where it is saved, decisions 184 and 185), with what decision 114 asks as well: what the documents
are, and one document's name. Moved, the effort's Acronyms page opens on the work in the main window: the finds, the
decisions and the documents, with no second scan. A copy of the effort from before and of the Finder's list go in the
effort's backups; the Finder's list then starts empty. Every function that would ask takes the answer (tests).
Rules only (No AI); nothing leaves the PC."""
import datetime, os

from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QDialogButtonBox, QLineEdit, QVBoxLayout

import acrcarry as AC
import diag
from . import design as D
from .quickview import BUTTON, NEW, programs_safe, targets

__all__ = ["BUTTON", "SAVE", "MoveDialog", "ask_move", "main_window", "move"]
A_PROGRAM = "\nprogram"                  # 4.294.0 (PB-A): the data of A new program in Save to (no name holds a line break)
NEW_PROGRAM = "A new program"
SAVE = "Save to an effort or program..."            # QF1 (4.145.0; Nicholas 2026-12-07: "all I need to do is say Save List to an Effort")
TITLE = "Save to an effort or program"


def program_targets(registry):
    """The programs a job can go into, A to Z (not archived)."""
    import programs as PG
    return sorted(PG.names(registry), key=str.casefold)


def is_program(registry, name):
    import programs as PG
    return bool(name) and PG.is_program(registry, name)


def main_window():
    """The main window when it is running in this program (the Finder can also run alone, with --acronyms)."""
    for w in QApplication.topLevelWidgets():
        if hasattr(w, "open_effort") and hasattr(w, "efforts") and hasattr(w, "acronym_page"):
            return w
    return None


def registry_of(tool, main=None):
    import effort as E
    return main.efforts if main is not None else E.Registry(os.path.join(tool.host.config_dir, "efforts.json"))


class MoveDialog(QDialog):
    """Move to an effort: what moves, where to, what the documents are."""

    def __init__(self, tool, main, registry, holds):
        super().__init__(tool)
        self.tool, self.main, self.registry, self.h = tool, main, registry, holds
        self.setWindowTitle(TITLE); self.setMinimumWidth(540)
        v = QVBoxLayout(self)
        self.what = D.label("", None); self.what.setWordWrap(True); v.addWidget(self.what)
        self.to_label = D.label("Save to", "label"); v.addWidget(self.to_label)
        self.to = QComboBox()
        if main is not None:                                # a new effort is made by the main window
            self.to.addItem(NEW, ""); self.to.addItem(NEW_PROGRAM, A_PROGRAM)
        for n in targets(registry):
            self.to.addItem(n, n)
        for n in program_targets(registry):
            self.to.addItem(f"{n} (program)", n)
        v.addWidget(self.to)
        self.name_label = D.label("Effort name", "label"); v.addWidget(self.name_label)
        self.name = QLineEdit(); v.addWidget(self.name)
        self.saved_label = D.label("Saved in", "label"); v.addWidget(self.saved_label)
        if main is not None:
            from .starteffort import SavedIn
            self.saved = SavedIn(main)
        else:
            self.saved = QLineEdit()
        v.addWidget(self.saved)
        one = holds["documents"] == 1
        self.kind_label = D.label("What it is" if one else "What they are", "label"); v.addWidget(self.kind_label)
        self.kind = QComboBox()
        for k, words, _c, _r in AC.WHAT:
            self.kind.addItem(words, k)
        v.addWidget(self.kind)
        self.doc_label = D.label("Document name", "label"); v.addWidget(self.doc_label)
        self.doc = QLineEdit(os.path.splitext(holds["names"][0])[0].replace("_", " ") if one else ""); v.addWidget(self.doc)
        for w in (self.kind_label, self.kind):
            w.setVisible(bool(holds["documents"]))
        for w in (self.doc_label, self.doc):
            w.setVisible(one)
        self.reason = D.label("", "warn"); v.addWidget(self.reason)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Save", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.name.textChanged.connect(lambda _t: self.check())
        if main is not None:
            self.saved.changed.connect(self.check)
        self.to.currentIndexChanged.connect(lambda _i: self.picked())
        self.picked()

    def target(self):
        got = self.to.currentData() or ""
        return "" if got == A_PROGRAM else got

    def new_program(self):
        return self.main is not None and self.to.currentData() == A_PROGRAM

    def pick(self, name):
        i = self.to.findData(name or "")
        if i >= 0:
            self.to.setCurrentIndex(i)
        return i >= 0

    def is_new(self):
        return self.main is not None and not self.target()

    def picked(self):
        t, prog = self.target(), self.new_program()
        for w in (self.name_label, self.name):
            w.setVisible(self.is_new())
        for w in (self.saved_label, self.saved):            # a program takes a name only: its folder is made for it
            w.setVisible(self.is_new() and not prog)
        self.name_label.setText("Program name" if prog else "Effort name")
        for w in (self.kind_label, self.kind):              # in a program every document is a program document
            w.setVisible(bool(self.h["documents"]) and not prog and not is_program(self.registry, t))
        lead = f"{self.tool.job()}: {AC.holds_text(self.h)}. "
        self.what.setText(lead + (f"All of it goes into {t}, and the acronym scan is not run again. A term {t} has already decided keeps its decision."
                                  if t else f"All of it goes into the new {'program' if prog else 'effort'}, and the acronym scan is not run again."))
        self.check()

    def why(self):
        if not self.is_new():
            return "" if self.target() else "Pick an effort or a program to save it to."
        if self.new_program():
            import programs as PG
            return PG.check_name(self.registry, " ".join(self.name.text().split()))
        import homes as HM
        from .starteffort import saved_in_problem
        return HM.check_new(self.registry, " ".join(self.name.text().split()), "effort") or saved_in_problem(self.main, self.saved.folder())

    def check(self):
        why = self.why()
        self.reason.setText(why); self.reason.setVisible(bool(why))
        self.go.setEnabled(not why)
        return why

    def answer(self):
        a = {"what": self.kind.currentData(), "doc_name": " ".join(self.doc.text().split())}
        if self.new_program():
            a["program"] = " ".join(self.name.text().split())
        elif self.is_new():
            a.update(name=" ".join(self.name.text().split()), folder=self.saved.folder())
        else:
            a["into"] = self.target()
        return a


def ask_move(tool, answer=None, preset=None, run=True, seen=None):
    """Ask where the Finder's list moves, then move it. answer (tests): {"into": effort or program}, {"name", "folder"} (a new effort) or {"program": name} (a new one), with
    "what" and "doc_name". preset (EF1, 4.168.2): the one the question opens on ("" is a new effort, A_PROGRAM a new program). Returns the
    effort's name, or None (the status line says why)."""
    host, page = tool.host, tool.page
    if page.worker is not None:
        host.status("Wait for the scan to finish, or stop it, then save the job.")
        return None
    if page.session is not None:
        page.session.flush()
        page.session.save_now()
    h = AC.holds(host.ws.root, host.effort_path)
    if AC.empty(h):
        host.status("Nothing to save yet: scan files first.")
        return None
    main = main_window()
    reg = registry_of(tool, main)
    if main is None and not targets(reg) and not program_targets(reg):
        host.status("No effort or program on this PC yet: open Stationkeeper and make one, then move the list.")
        return None
    if answer is None:
        d = MoveDialog(tool, main, reg, h)
        if preset is not None:
            d.pick(preset)
        if seen is not None:
            seen.append(d)
        if not run or d.exec() != QDialog.Accepted:
            return None
        answer = d.answer()
    return move(tool, main, reg, answer)


def _first_checks(session):
    """4.168.2 (DM1; Nicholas 2026-12-09 13:21 MT: "I need to be able to track a new draft against what I did"): the
    job's Word files, each with its finds as a draft check, named as Check the drafts names a draft (by the file)."""
    import acrversions as AV
    out = {}
    for name in sorted(getattr(session, "scanned_paths", None) or {}):
        if name.lower().endswith((".docx", ".docm")):
            snap = AV.snapshot(session, name)
            if snap.get("terms"):
                snap["by"] = "finder"                       # 4.169.2: read again as a draft's check when the drafts are read (acrfirstcheck)
                out[name] = snap
    return out


def _by_draft(firsts, drafts):
    """{the name its draft goes by: the first check}. 4.379.0 (D33 d): by the whole file name, so a .docx and a .docm of one
    name keep a check each."""
    return {drafts[k]: snap for k, snap in firsts.items() if k in (drafts or {})}


def add_documents(tool, ddata, mpath, answer):
    """4.193.0 (DV2; his card V1 of 2026-12-14 22:50 MT: "Hand it to Add documents"): one of our drafts is filed through
    the effort's Add documents window, with the file on a row of type Draft (in Drafts when the effort has that folder),
    so Draft of, the folder and the type are asked in one place. Returns ask(lib, entries) for acrcarry: the plan, or
    None when the window is closed. answer["volume"] (tests): Draft of picked and Add pressed, the window not shown;
    answer["close"]: the window closed."""
    def ask(lib, entries):
        import docfolders as F
        import draftof as DO
        from PySide6.QtWidgets import QDialog as _QD
        from . import adddocs as AD
        M = None
        try:
            if mpath and os.path.isfile(mpath):
                import compliance as C
                M = C.Matrix(mpath).load()
        except Exception:  # noqa: BLE001  no structure read: Draft of offers the whole response and New volume...
            diag.swallowed()
        put = "Drafts" if "Drafts" in F.places(lib) else None
        dlg = AD.AddDialog(tool, entries, lib, None, put, DO.options(M, lib), DO.several(M), kind="draft")
        dlg.set_home(answer.get("into") or answer.get("name") or "")
        tool._adddocs = dlg
        if answer.get("close"):
            return None
        if "volume" in answer:
            for r, w in enumerate(dlg.rows):
                i = w["vol"].findData(answer["volume"])
                if i < 0 and answer["volume"] not in (None, DO.WHOLE):
                    w["vol"].setCurrentIndex(w["vol"].count() - 1)
                    dlg._vol_picked(r, answer["volume"])
                elif i >= 0:
                    w["vol"].setCurrentIndex(i)
            if dlg.problems():
                return None
            return dlg.result_plan()
        if dlg.exec() != _QD.Accepted:
            return None
        return dlg.result_plan()
    return ask


def move(tool, main, reg, answer):
    """The Finder's open list laid into an effort or a program (answer["into"]), a new effort
    (answer["name"], answer["folder"]) or a new program (answer["program"])."""
    import acrlists as AL
    import effort as E
    import picreadings as PR
    import quickcarry as QC
    import workspace as W
    host, page = tool.host, tool.page
    source, folder, list_path = host.name, host.ws.root, host.effort_path
    shown = tool.job() if hasattr(tool, "job") else source
    target = answer.get("into") or ""
    if not target:
        if main is None:
            host.status("Open Stationkeeper to make a new effort or program, then move the list.")
            return None
    if not target and "program" in answer:
        import app_gui
        import programs as PG
        name = " ".join((answer.get("program") or "").split())
        why = PG.check_name(reg, name)
        if why:
            host.status(why)
            return None
        target = PG.create(reg, app_gui.DATA_DIR, name)
        diag.activity("program_created")
    if not target:
        import homes as HM
        from .starteffort import list_path as new_list, saved_in_problem, start_effort
        name = " ".join((answer.get("name") or "").split())
        why = HM.check_new(reg, name, "effort") or saved_in_problem(main, answer.get("folder", ""))
        if why:
            host.status(why)
            return None
        target = start_effort(main, {"name": name, "path": new_list(answer["folder"], name), "first_use": "volume"})
        if not target:
            host.status(main.statusBar().currentMessage() or "The effort was not created, so nothing moved.")
            return None
    prog = is_program(reg, target)
    if target not in targets(reg) and not (prog and target in program_targets(reg)):
        host.status("That effort or program is not on this PC.")
        return None
    what = "reference" if prog else answer.get("what") or "customer"        # a program document, whatever it was read as
    from . import incomingwin as IW
    kept = []
    was_open = main is not None and main.ws is not None and main.effort_name == target
    if was_open:                                            # the effort's files change: it is closed first, as any move does
        main.save_now()
        main.close_effort()
    info = dict(reg.get(target) or {})
    ddata = W.data_dir_for(info["path"])
    ws = W.Workspace(ddata, target)
    if not ws.acquire_lock():
        host.status(f"{target} is open in another window, so nothing moved: it is still kept in {shown}.")
        return None
    PR.flush()
    before = IW.newest(ws)
    firsts = _first_checks(page.session) if what == "ours" else {}
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backups = os.path.join(ddata, "backups")
    try:
        __import__("effortrelink").settle(info["path"], lambda p: ws.backup(p, "matrix", force=True))   # 4.374.0 (D99): its own matrix
        mpath = (W.read_json(os.path.join(ddata, "settings.json"), {}) or {}).get("compliance_path") or ""
        QC.keep_copy(info, mpath, os.path.join(backups, f"{programs_safe(target)} before an Acronym Finder list moved in {stamp}.zip"))
        ours = what == "ours"
        out = AC.carry(reg, target, folder, list_path, source, what=what,
                       name=answer.get("doc_name") or "", who=getattr(main, "my_name", None) or None,
                       ask=add_documents(tool, ddata, mpath, answer) if ours else None)
        if out.get("ok"):                                   # 4.168.2 (DM1): the next draft's check is compared with this one
            import acrchecks as AK                          # 4.193.0 (DV2): kept by the name its draft goes by (its volume)
            firsts = _by_draft(firsts, out.get("drafts"))
            kept = [v for v, snap in firsts.items() if not AK.history(ws, v) and AK.add(ws, v, snap)]
    except (E.ListLocked, PermissionError):
        out = {"ok": False, "why": f"{target}'s acronym list is open in Excel. Close it and move again: it is still kept in {shown}."}
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        out = {"ok": False, "why": f"It could not all be moved ({type(e).__name__}). It is still kept in {shown}, and a copy of {target} "
                                   "from before is in its backups."}
    finally:
        ws.release_lock()
    if not out.get("ok"):
        if was_open:
            main.open_effort(target)
        host.status(out.get("why", "Nothing moved."))
        return None
    page.session = None
    PR.use(None)
    gone = AC.retire(folder, source == AL.FIRST, os.path.join(backups, f"Acronym Finder list before it moved into {programs_safe(target)} {stamp}.zip"))
    if gone:
        host.use(AL.FIRST)
    page.load()
    tool.fill_lists()
    if hasattr(tool, "tabs"):                               # QF2: the job's Changes tab leaves with it
        __import__("skqt.finderjobs", fromlist=["x"]).show(tool)
    diag.activity("acronym_tool_moved", n=out["documents"]["documents"] + out["documents"]["same"])
    short, more = AC.moved_text(shown, target, out), AC.more_text(target, out)
    if kept:
        more = (more + " " if more else "") + (f"{kept[0]} is kept as that draft's first check" if len(kept) == 1 else
                                               f"{len(kept)} drafts are each kept as a first check") + ": the next draft you check is compared with it (Changes)."
    if main is None:
        host.status(f"{short} Open {target} in Stationkeeper to go on." + (f" {more}" if more else ""))
        return target
    main.fill_efforts()
    if not main.open_effort(target):
        host.status(short)
        return target
    main.effort_box.setCurrentText(target)
    main.go("acronyms")
    main.toast(short)                                       # the notice stays one short line; the status line says the rest
    if more:
        main.status(more)
    main.show(); main.raise_(); main.activateWindow()
    IW.after_filed(main, before)                            # 4.358.0 (ID-1): edits a filed draft lost, old pictures
    tool.close()                                            # the work goes on in the effort's own Acronyms page
    return target
