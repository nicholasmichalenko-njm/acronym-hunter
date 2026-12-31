"""Move To..., on Documents (4.338.0; step AD-2 of claude/stationkeeper-documents-hub-direction.md, calls a and b; Nicholas
2026-12-23 20:02 MT: "I can't seem to change a uploaded doc to either another effort or program after it's been
uploaded"). One window for every place a document can go, for one document or several: a folder of this effort, another
effort, a program, a new one, or the Acronym Finder. It takes the place of Move to..., Move to another effort... (4.181.0,
skqt/docmoveeffort) and Take out to the Acronym Finder... (4.190.0).

An effort asks the folder, from its own; a program keeps its files in Program Documents, and asks which folder only when it
has subfolders there. No folder of one side is offered, or made, on the other. Between an effort and a program the type is
asked in the same window, since their lists differ: it is never guessed, and a type both sides have is kept. What goes
with the document (its versions, finds, decisions, readings, the terms it alone put on the list) is said before it goes.
The work is docmove's; the document then leaves through the Trash here, so nothing is lost.

MoveTo(page, docs)                      the window; answer() is what run takes
run(page, ids=None, answer=None)        ask, then move. Returns how many moved
    answer (tests): {"place"} a folder here; {"into", "place", "type", "terms"} another effort or program; {"name", "folder",
    "place", "type"} a new effort; {"program", "type"} a new program; {"finder": True}
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QLineEdit, QVBoxLayout

import diag
import docfolders as F
import docmove as MV
import ourcopy as OC
import owntypes as OT
import typemarks as T
from . import design as D

TITLE = "Move To"
HERE, NEW, NEW_PROGRAM, FINDER = "\nhere", "\nnew", "\nnew program", "\nfinder"      # no effort's name holds a line break
WORDS = {NEW: "New Effort...", NEW_PROGRAM: "New Program...", FINDER: "Acronym Finder"}


def _lib_at(host, name):
    """Another effort's documents, only read."""
    import os
    import docversions as DV
    import effortlib as EL
    import workspace as W
    path = (host.efforts.get(name) or {}).get("path", "")
    return EL.attach(DV.Library(os.path.join(W.data_dir_for(path), "documents")).load(), path)


def _planned():
    """The folders a new effort is made with (Settings > Folders and file names) that a document can go to."""
    import folderplan as FP
    out = []
    for t in FP.current()["tree"]:
        parts = FP.folder_path(t["path"], {}) if "{" not in t["path"] else []
        if parts and t.get("role") not in F.HIDE_ROLES:
            out.append(("/".join(parts), t.get("type") or ""))
    return out


class MoveTo(QDialog):
    def __init__(self, page, docs):
        super().__init__(page)
        from . import docmanage as DM
        host, self.page, self.docs = page.host, page, list(docs)
        self.host, self.lib = host, page.lib
        self.side = T.side(self.lib)
        self.setWindowTitle(TITLE); self.setMinimumWidth(540)
        self.holds, self.pieces = [], 0
        lib = DM._lib(host)
        for d in self.docs:
            ap = DM.acr_page(host, d)
            self.holds.append(MV.holds(ap.session if ap is not None else None, host.ws, lib, lib.doc(d["id"]) or d))
            try:
                import docremove as DR
                self.pieces += (DR.what_goes(lib, DM._M(host), d["id"]) or {}).get("pieces", 0)
            except Exception:  # noqa: BLE001
                diag.swallowed()
        self.listed = sorted({t for h in self.holds for t in h["listed"]})
        v = QVBoxLayout(self)
        self.to = self._row(v, "Move To", QComboBox())
        self.to.addItem(f"{host.effort_name} (this {self.side})", HERE)
        for n in MV.targets(host.efforts, host.effort_name):
            self.to.addItem(n, n)
        for n in MV.programs(host.efforts, host.effort_name):
            self.to.addItem(f"{n} (program)", n)
        for k in (NEW, NEW_PROGRAM, FINDER):
            self.to.addItem(WORDS[k], k)
        self.name = self._row(v, "Name", QLineEdit())
        from .starteffort import SavedIn
        self.saved = self._row(v, "Saved In", SavedIn(host))
        self.folder = self._row(v, "Folder", QComboBox())
        self.fixed = self._row(v, "Folder", D.label("Program Documents", None))
        self.type = self._row(v, "Type", QComboBox())
        self.what = D.label("", "muted"); self.what.setWordWrap(True); v.addWidget(self.what)
        self.terms = QCheckBox(); self.terms.setChecked(True); v.addWidget(self.terms)
        self.reason = D.label("", "warn"); self.reason.setWordWrap(True); v.addWidget(self.reason)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Move", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.name.textChanged.connect(lambda _t: self.check())
        self.saved.changed.connect(self.check)
        self.folder.currentIndexChanged.connect(lambda _i: self.check())
        self.type.currentIndexChanged.connect(lambda _i: self.check())
        self.to.currentIndexChanged.connect(lambda _i: self.picked())
        self.picked()

    def _row(self, v, words, w):
        lab = D.label(words, "label"); lab.setBuddy(w)
        w.setAccessibleName(words)
        w.lab = lab
        v.addWidget(lab); v.addWidget(w)
        return w

    @staticmethod
    def _show(w, on):
        w.lab.setVisible(on); w.setVisible(on)

    # ------------------------------------------------------------------ where
    def target(self):
        return self.to.currentData()

    def to_side(self):
        t = self.target()
        if t == HERE or t == FINDER:
            return self.side
        return "program" if t == NEW_PROGRAM or t in MV.programs(self.host.efforts) else "effort"

    def asks_folder(self):
        return self.target() != FINDER and (self.to_side() == "effort" or len(self.program_folders()) > 1)

    def program_folders(self):
        """The folders of the program picked: Program Documents, then what is in it."""
        import programs as PG
        t = self.target()
        if t == NEW_PROGRAM:
            return [PG.DOCS]
        from . import doctree as DT
        got = DT.choices(self.page) if t == HERE else F.places(_lib_at(self.host, t))
        return [PG.DOCS] + [p for p in got if p != PG.DOCS and (t == HERE or p.startswith(PG.DOCS + "/"))]

    def asks_type(self):
        return self.to_side() != self.side

    def picked(self):
        t = self.target()
        for w, on in ((self.name, t in (NEW, NEW_PROGRAM)), (self.saved, t == NEW), (self.folder, self.asks_folder()),
                      (self.fixed, t != FINDER and self.to_side() == "program" and not self.asks_folder()), (self.type, self.asks_type())):
            self._show(w, on)
        self._fill_folder(); self._fill_type(); self._say()
        self.check()

    def _fill_folder(self):
        """The folders there: it starts on the one of the same name, else the first that gives the document's type."""
        if not self.asks_folder():
            return
        from . import doctree as DT
        d, t = self.docs[0], self.target()
        now = F.place_of(self.lib, d)
        lib, gives = self.lib, {}
        if t == NEW:
            lib, places = None, _planned()
            gives, places = dict(places), [p for p, _k in places]
        else:
            if t != HERE:
                lib = _lib_at(self.host, t)
            places = F.places(lib)
            gives = {p: T.folder_type(lib, p) for p in places}
        self.folder.blockSignals(True)
        self.folder.clear()
        if self.to_side() == "program":                       # never loose beside Program Documents
            places = self.program_folders()
        else:
            places = [""] + places
        for p in places:
            self.folder.addItem(DT.name_of(p, lib), p)
        mine = T.of(self.lib, d)
        at = now if now in places or t == HERE else next((p for p in places if gives.get(p) in mine and gives.get(p)), "")
        self.folder.setCurrentIndex(max(0, self.folder.findData(at)))
        self.folder.blockSignals(False)

    def _fill_type(self):
        if not self.asks_type():
            return
        side = self.to_side()
        self.type.blockSignals(True)
        self.type.clear()
        self.type.addItem("No Type", "")
        for k, n in (list(T.TYPES) if side == "effort" else []) + [(T.own(n), n) for n in OT.names(side)]:
            self.type.addItem(n, k)
        kept = {MV.kept_type(self.lib, d, side) for d in self.docs}
        self.type.setCurrentIndex(max(0, self.type.findData(kept.pop())) if len(kept) == 1 else 0)
        self.type.blockSignals(False)

    # ------------------------------------------------------------------ what is said
    def _say(self):
        t, n, src = self.target(), len(self.docs), self.host.effort_name
        many = f"{n} documents"
        self.terms.setVisible(bool(self.listed) and t != HERE and not (t == FINDER and self.side == "program"))
        if t == HERE:
            self.what.setText("" if n == 1 else f"{many}, with every version of each.")
            return
        h = {k: sum(x[k] for x in self.holds) for k in ("versions", "finds", "decided", "readings")}
        what = f"{self.holds[0]['name'] if n == 1 else many}: {MV.holds_text(h)}. "
        if t == FINDER:
            from . import docfinderout as DFO
            self.terms.setText(DFO.terms_text(self.listed) if self.listed else "")
            self.what.setText(what + f"{'It leaves' if n == 1 else 'They leave'} {src} and become{'s' if n == 1 else ''} "
                              f"{'a job of its own' if n == 1 else 'jobs of their own'} in the Acronym Finder, with the finds and "
                              "what was decided about them.")
            return
        self.terms.setText(MV.terms_text(self.listed, self.side == "program") if self.listed else "")
        to = {NEW: "the new effort", NEW_PROGRAM: "the new program"}.get(t, t)
        self.what.setText(what + f"All of it goes into {to} and leaves {src}. The acronym scan is not run again."
                          + (f" A term {to} has already decided keeps its decision." if t in MV.targets(self.host.efforts) else "")
                          + MV.pieces_text(self.pieces, src, to) + self.pair())

    def pair(self):
        """4.377.0 (call i): a customer's file and our copy of it go together, whichever was picked."""
        ids = [d["id"] for d in self.docs]
        more = [self.lib.doc(i)["name"] for i in OC.together(self.lib, ids) if i not in ids] if self.side == "effort" else []
        return f" {', '.join(more)} goes too: a customer's file and our copy of it stay together." if more else ""

    def why(self):
        t = self.target()
        if t == HERE:
            return ""
        name = " ".join(self.name.text().split())
        if t == NEW_PROGRAM:
            import programs as PG
            return PG.check_name(self.host.efforts, name)
        if t == NEW:
            import homes as HM
            from .starteffort import saved_in_problem
            why = HM.check_new(self.host.efforts, name, "effort") or saved_in_problem(self.host, self.saved.folder())
            if why:
                return why
        if self.asks_type() and self.type.currentData() == "draft":
            import draftvols as DVL
            bad = next((d for d in self.docs if not DVL.can_draft((d.get("versions") or [{}])[-1].get("file"))), None)
            if bad is not None:
                return f"{bad.get('name')}: a draft is a Word file or a PowerPoint deck. Pick another type."
        return ""

    def check(self):
        why = self.why()
        self.reason.setText(why); self.reason.setVisible(bool(why))
        still = self.target() == HERE and all(F.place_of(self.lib, d) == self.answer()["place"] for d in self.docs)
        self.go.setEnabled(not why and not still)
        return why

    def answer(self):
        t = self.target()
        if t == HERE:
            return {"place": self.folder.currentData() if self.asks_folder() else self.program_folders()[0]}
        a = {"terms": self.terms.isChecked() and bool(self.listed)}
        if t == FINDER:
            return dict(a, finder=True)
        if self.asks_type():
            a["type"] = self.type.currentData()
        if self.asks_folder():
            a["place"] = self.folder.currentData()
        name = " ".join(self.name.text().split())
        if t == NEW:
            a.update(name=name, folder=self.saved.folder())
        elif t == NEW_PROGRAM:
            a["program"] = name
        else:
            a["into"] = t
        return a


# ---------------------------------------------------------------------------------------------- the move
def _new_effort(host, answer, source):
    """The new effort made, and the one the move began in opened again. Returns its name, or None with the reason said."""
    import homes as HM
    from .starteffort import list_path, saved_in_problem, start_effort
    name = " ".join((answer.get("name") or "").split())
    why = HM.check_new(host.efforts, name, "effort") or saved_in_problem(host, answer.get("folder", ""))
    if why:
        host.status(why)
        return None
    target = start_effort(host, {"name": name, "path": list_path(answer["folder"], name), "first_use": "volume"})
    if not target:
        host.status(host.statusBar().currentMessage() or "The effort was not created, so nothing moved.")
        return None
    host.fill_efforts()
    if not host.open_effort(source):
        host.status(f"{target} was made, but {source} could not be opened again, so nothing moved.")
        return None
    host.effort_box.setCurrentText(source)
    host.go("library")
    return target


def _new_program(host, answer, source):
    import app_gui
    import programs as PG
    name = " ".join((answer.get("program") or "").split())
    why = PG.check_name(host.efforts, name)
    if why:
        host.status(why)
        return None
    name = PG.create(host.efforts, app_gui.DATA_DIR, name)
    diag.activity("program_created")
    host.fill_efforts()
    host.effort_box.setCurrentText(source)
    return name


def _one(host, doc_id, target, answer, source):
    """One document moved to another effort or program. Returns docmove's answer."""
    from . import docmanage as DM
    page, lib = host.library_page, DM._lib(host)
    d = lib.doc(doc_id)
    if d is None:
        return {"ok": False, "why": f"The document is no longer in {source}, so it was not moved."}
    name = d.get("name", "")
    ap = DM.acr_page(host, d)
    s = ap.session if ap is not None else None
    try:
        if s is not None:
            s.flush()
        out = MV.move(host.efforts, target, host.ws, lib, s, d, source, who=getattr(host, "my_name", None) or None,
                      terms=bool(answer.get("terms", True)), place=answer.get("place"), kind=answer.get("type"))
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        out = {"ok": False, "why": f"It could not all be moved ({type(e).__name__}). {name} is still in {source}."}
    if not out.get("ok"):
        return out
    try:
        gone = DM.delete(page, d, answer=True, moved=target)
    except Exception:  # noqa: BLE001  4.378.0 (D42 aa): said, and the others picked still move
        diag.swallowed(); gone = None
    if gone is None:
        out["stays"] = f"{name} is in {target} now, but could not be taken out of {source}, so it is in both. Delete it here once nothing else has it open. "
    try:
        if MV.drop_listed(s, out.get("listed") or []) and ap is not None:
            ap.fill()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    diag.activity("document_moved_to_effort")
    return dict(out, name=name)


def run(page, ids=None, answer=None, open_it=True):
    """Ask where (answer: tests), then move the documents there. Returns how many moved. open_it False (tests) leaves an
    Acronym Finder window closed."""
    host, lib = page.host, page.lib
    ids = [i for i in (ids if ids is not None else page.selected_ids()) if i] if lib is not None else []
    docs = [d for d in (lib.doc(i) for i in ids) if d is not None] if lib is not None else []
    if not docs:
        host.status("Select the documents to move first.")
        return 0
    if answer is None:
        dlg = MoveTo(page, docs)
        if dlg.exec() != QDialog.Accepted:
            return 0
        answer = dlg.answer()
    ids, source = [d["id"] for d in docs], host.effort_name
    if answer.get("finder"):
        from . import docfinderout as DFO
        n = 0
        for i in ids:
            got = DFO.run(host.library_page, host.library_page.lib.doc(i), answer, open_it and i == ids[-1])
            if got is None:
                break
            n += 1
        return n
    target = answer.get("into") or ""
    if not target and not (answer.get("name") or "program" in answer):
        from . import doctree as DT
        return DT.move_to(page, answer.get("place"), ids)
    if not target:
        target = _new_program(host, answer, source) if "program" in answer else _new_effort(host, answer, source)
        if not target:
            return 0
    outs, ends, asked = [], {}, set(ids)
    if T.side(lib) == "effort":
        ids = OC.together(lib, ids)                          # 4.377.0 (call i): the customer's file and our copy
    stopped, own = None, {}
    if len(ids) > len(asked) and host.efforts.get(target):   # one that comes along keeps its folder, where that effort has it
        there = F.places(_lib_at(host, target))
        own = {i: {"place": p} for i in ids if i not in asked and lib.doc(i) is not None for p in [F.place_of(lib, lib.doc(i))] if p in there}
    for i in ids:
        out = _one(host, i, target, answer if i in asked else dict(own.get(i, {}), terms=answer.get("terms", True)), source)
        if not out.get("ok"):
            stopped = out
            break
        outs.append(out); ends[i] = out["doc"]
    if len(ends) > 1:                                       # what went is linked there, also when a later one could not go
        try:
            OC.moved(_lib_at(host, target), ends)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            stopped = stopped or {"why": "The customer's file and our copy of it could not be linked there."}
    if stopped is not None:
        host.status((f"{len(outs)} of {len(ids)} moved to {target}. " if outs else "") + stopped.get("why", "Nothing moved."))
        return len(outs)
    texts = [MV.moved_text(o["name"], target, o) for o in outs]
    more = " ".join([o["stays"].strip() for o in outs if o.get("stays")] + [m for _s, m in texts if m])
    stay = sum(1 for o in outs if o.get("stays"))
    short = texts[0][0] if len(texts) == 1 else f"Moved {len(texts)} documents to {target}." + ("" if stay else " They are in the Trash here until emptied.")
    if stay and len(texts) == 1:
        short = f"{outs[0]['name']} is in both {target} and {source}."
    host.toast(short)
    if more:
        host.status(short + " " + more)
    return len(outs)
