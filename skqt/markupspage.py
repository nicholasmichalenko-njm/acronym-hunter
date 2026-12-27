"""Drafts > Reviewer Markups (4.359.0, RL-C, open item 275; claude/stationkeeper-redlining-in-the-app-direction-2026-11-25.md,
"RL-C"; his picks 2026-12-27: "Accepted edits go into one Word copy", "Keep it as To Do until marked done"). The draft's page
with every place a reviewer marked lit, and beside it one list of every reviewer's comments, each accepted or rejected there.

Add a Reviewed Copy takes PDFs with comments and Word files with comments and tracked changes; a late one joins the same list.
Export to Word makes one dated copy of the draft with what was accepted, under each reviewer's own name; the draft itself is
never changed. The comments are kept in the effort's record (reviewlist, dispositions), the copies in the Redlines folder,
under Reviewed Copies. Nothing here blocks anything else. The Word files made from a reviewer's PDF, this page's work until
4.358, are under More (markupfiles). Rules only (No AI); nothing leaves the PC."""
import html, os, shutil

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QInputDialog, QMenu, QPushButton, QVBoxLayout, QWidget

import diag
import reviewlist as RL
from counted import s as _pl
from saydate import day as say_day
from . import design as D
from .adaptive import FlowLayout
from .commandbar import CommandBar
from .commentlist import CommentList, counted
from .markupfiles import MarkupFiles
from .redlinepage import _open, folder
from .redlineview import PageView
from .titlecase import keep

LAST = "reviews_open"                            # the effort's setting: the draft this page was last on
KEPT = "Reviewed Copies"                         # where the copies are kept, in the Redlines folder
UNDECIDED, SAME, DECIDED, OURS = "#FFE9A8", "#FFC58A", "#E3E7EC", "#6B7280"      # on white paper, in light and dark
ALL, OPEN, TODO, TWO = "all", "open", "todo", "two"
ADD_TIP = ("A PDF with comments, or a Word file with comments and tracked changes: your draft as a reviewer sent it back. Its comments "
           "join this list, however late it comes. The file is copied into the effort and never changed.")
OUT_TIP = ("A dated copy of your draft: accepted edits as tracked changes, accepted notes as Word comments, each under the reviewer's own "
           "name. Your draft is not changed.")


def drafts(host):
    """[{"id", "name", "versions": [{"id", "label", "path"}]}]: the effort's drafts whose newest file is a Word file on this
    PC, in Documents' order."""
    import draftvols as DV
    import programs as PG
    lib = DV._library(host.ws)
    out = []
    every = lib is not None and PG.holds(host.ws)          # a program's documents are ours without being marked Draft
    for d in lib.all if lib is not None else []:
        if not (d.get("draft") or every and d.get("category") == "ours"):
            continue
        vs = [{"id": v["id"], "label": v.get("label") or f"Version {n + 1}", "path": lib.path_of(v) or ""} for n, v in enumerate(d.get("versions") or [])]
        if vs and vs[-1]["path"].lower().endswith((".docx", ".docm")) and os.path.isfile(vs[-1]["path"]):
            out.append({"id": d["id"], "name": d.get("name") or os.path.basename(vs[-1]["path"]), "versions": vs})
    return out


class _Work:
    """What the page draws: the draft's words, and a mark at each place."""
    def __init__(self, doc, marks):
        self.doc, self.marks = doc, marks


class MarkupsPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.host = host
        self.setObjectName("page")
        self.rows, self.reviews, self.last, self.show_only, self._stamp, self._sync = [], None, None, ALL, None, False
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.main = QWidget(); m = QVBoxLayout(self.main); m.setContentsMargins(0, 0, 0, 0); m.setSpacing(D.SPACE["m"]); v.addWidget(self.main, 1)
        top = self.top = QHBoxLayout(); top.setSpacing(D.SPACE["s"]); m.addLayout(top)
        self.pick_doc = QComboBox(); self.pick_doc.setMinimumWidth(220); self.pick_doc.setMaximumWidth(420); self.pick_doc.setAccessibleName("The draft")
        self.pick_doc.activated.connect(lambda i: self._sync or self.open_draft(self.pick_doc.itemData(i)))
        self.pick_ver = QComboBox(); self.pick_ver.setAccessibleName("Which draft of it")
        self.pick_ver.activated.connect(lambda i: self._sync or self.open_draft(self.reviews.doc_id, self.pick_ver.itemData(i)))
        top.addWidget(self.pick_doc); top.addWidget(self.pick_ver)
        self.bar = CommandBar(); top.addWidget(self.bar, 1)
        self.b_undo = self.bar.add("Undo", lambda: self.undo(), "Puts back the last thing done here")
        self.b_add = self.bar.add("Add a Reviewed Copy", lambda: self.add_copies(), ADD_TIP)
        self.b_export = self.bar.primary("Export to Word", lambda: self.export(), OUT_TIP)
        self.bar.more("Reviewed Copies Added", lambda: self.show_copies(), "Each copy on this list: who, when, the draft it was made on")
        self.bar.more("Open the Reviewed Copies Folder", lambda: _open(self.kept_in()), "The reviewers' own files, as they came")
        self.bar.more_sep()
        self.bar.more("Make a Word File from the PDF...", lambda: self.pane.from_pdf(), "When there is no Word file of the draft: one that reads like the reviewer's PDF, with each comment where it was made")
        self.bar.more("Put a PDF's Comments into a Word File...", lambda: self.pane.into_word(), "Every comment of one PDF, into a copy of the Word file it was printed from, with nothing to decide first")
        self.bar.more("Word Files Made from PDFs", lambda: self.show_files(True), "The Word files made here from a reviewer's PDF, and the comments in each")
        self.say = D.label("", "muted"); self.say.setWordWrap(True); m.addWidget(self.say); self.say.hide()
        self.say.setTextInteractionFlags(Qt.TextBrowserInteraction); self.say.setOpenExternalLinks(False); self.say.linkActivated.connect(self._link)
        self.desk = QWidget(); h = QHBoxLayout(self.desk); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"]); m.addWidget(self.desk, 1)
        self.page_view = PageView(); self.page_view.setAccessibleName("The draft's page. Click a lit place to go to its comment.")
        self.page_view.touched.connect(self._touched); h.addWidget(self.page_view, 1)
        self.side = QWidget(); self.side.setFixedWidth(460); s = QVBoxLayout(self.side); s.setContentsMargins(0, 0, 0, 0); s.setSpacing(D.SPACE["s"]); h.addWidget(self.side)
        self.head = D.label("", "title"); self.head.setWordWrap(True); keep(self.head); s.addWidget(self.head)
        self.pills = QWidget(); self.flow = FlowLayout(self.pills, spacing=6); s.addWidget(self.pills)
        self.list = CommentList(); s.addWidget(self.list, 1)
        self.list.went.connect(self.go_mark); self.list.act.connect(self.do)
        self.none = D.EmptyState("No comments yet", "Add the copies reviewers sent back. Every comment is listed here, beside your draft.",
                                 "Add a Reviewed Copy", lambda: self.add_copies(), width=300)
        s.addWidget(self.none, 1)
        self.blank = D.EmptyState("No draft to review yet", "Reviewers' comments are listed beside your draft. Add it to Documents as a draft first.",
                                  "Open Documents", lambda: self.host.go("library"),
                                  also=("Make a Word File from the PDF...", lambda: self.pane.from_pdf(), "When there is only a reviewer's PDF"))
        m.addWidget(self.blank, 1)
        self.pane = MarkupFiles(host, self); v.addWidget(self.pane, 1); self.pane.hide()

    # -------------------------------------------------------------- what is shown
    def kept_in(self, make=False):
        f = folder(self.host, make=make)
        return os.path.join(f, KEPT) if f else ""

    def _record(self):
        import effortrec as RR
        return RR.Record(self.host.ws.root)

    def refresh(self):
        """The draft this page was last on, or the first one. With no draft: the Word files made from PDFs when there are
        some, else how to begin."""
        self.rows = drafts(self.host) if self.host.ws is not None else []
        ids = [d["id"] for d in self.rows]
        if not ids:
            self.reviews = None
            from . import quickmarkups as QM
            self.show_files(self.host.ws is None or bool(QM.kept(folder(self.host, make=False))))
            return
        want = self.reviews.doc_id if self.reviews is not None and self._root == self.host.ws.root else self.host.ws.get(LAST)
        want = want if want in ids else ids[0]
        d = self.rows[ids.index(want)]
        if self.reviews is not None and self._stamp == self._stamp_of(d):
            self.reviews._fresh(); self._fill_tops(d); self._changed()
        else:
            self.open_draft(want)
        self.show_files(False)

    def _stamp_of(self, d):
        p = d["versions"][-1]["path"]
        return self.host.ws.root, d["id"], tuple(v["id"] for v in d["versions"]), os.path.getmtime(p), os.path.getsize(p)

    def show_files(self, on, select=None):
        """The Word files made from PDFs, in place of the draft and its comments."""
        self.main.setVisible(not on); self.pane.setVisible(on)
        for w in (self.desk, self.bar, self.pick_doc):
            w.setVisible(self.reviews is not None)
        self.blank.setVisible(self.reviews is None)
        self.pane.b_back.setVisible(self.reviews is not None)
        if on:
            self.pane.refresh(select=select)

    def open_draft(self, doc_id, at=None):
        """One draft with its comments; at: an earlier one of its versions, only to look at. True when it is open."""
        d = next((d for d in self.rows if d["id"] == doc_id), None)
        if d is None:
            return False
        r = self._read(d, at)
        if r is None:
            self._fill_tops(d if self.reviews is None else next((x for x in self.rows if x["id"] == self.reviews.doc_id), d))
            return False
        self.reviews, self.last, self.show_only, self._root = r, None, ALL, self.host.ws.root
        self._stamp = self._stamp_of(d) if not r.look_only else None
        if self.host.ws.get(LAST) != doc_id:
            self.host.ws.set(LAST, doc_id)
        self.list.now = ""
        self.say.hide()
        if r.look_only:
            self._tell(f"This is {html.escape(r.version['label'])}, to look at. What was not decided is on the newest draft's list.")
        self._fill_tops(d)
        self.page_view.show_work(_Work(r.doc, self._marks()))
        self._changed()
        return True

    def _read(self, d, at=None):
        from . import offthread as OT
        try:
            return OT.run(self.host, "Opening the draft", d["name"], lambda: RL.Reviews(self._record(), d["id"], d["name"], d["versions"], at=at, who=self._who(),
                                                                                       copies=self.host.ws.p("page copies")))
        except (ValueError, KeyError, OSError, SyntaxError, AttributeError) as e:
            diag.swallowed()
            self.host.status(str(e) if str(e).startswith("This ") else f"{d['name']} could not be read, so its comments cannot be shown beside it. Open it in Word, save it and try again.")
            return None

    def _who(self):
        return getattr(self.host, "my_name", None) or None

    def _fill_tops(self, d):
        self._sync = True
        self.pick_doc.clear()
        for x in self.rows:
            self.pick_doc.addItem(x["name"], x["id"])
        self.pick_doc.setCurrentIndex(max(0, self.pick_doc.findData(d["id"])))
        self.pick_ver.clear()
        r = self.reviews
        have = {v for c in r._mine() for v in c.get("on") or []} if r is not None else set()
        vs = d["versions"]
        for v in reversed(vs):
            if v is vs[-1] or v["id"] in have and os.path.isfile(v["path"]):
                self.pick_ver.addItem(v["label"], v["id"])
        if r is not None:
            self.pick_ver.setCurrentIndex(max(0, self.pick_ver.findData(r.version["id"])))
        self.pick_ver.setVisible(self.pick_ver.count() > 1)
        self._sync = False

    # -------------------------------------------------------------- the page and the list
    def _marks(self):
        """Every comment as a mark on the page. An accepted edit shows as made; the rest are lit."""
        r = self.reviews
        both = {x["id"] for g in r.groups() if len(g) > 1 for x in g}
        out = []
        for x in r.rows():
            st = r.state(x)
            for i, (n, s, e) in enumerate(x["at"] or []):
                m = {"id": x["id"], "para": n, "s": s, "e": e, "words": r.texts[n][s:e], "new": "", "kind": "Comment", "note": "", "rank": 1}
                if st == RL.YES:
                    kind = "Strike" if x["kind"] == "Replace" and i else x["kind"]
                    m.update(kind=kind, new="" if kind == "Strike" else r.new_words(x))
                elif st == RL.OPEN:
                    m.update(tint=SAME if x["id"] in both else UNDECIDED, rank=0)
                else:
                    m.update(tint=UNDECIDED if st == RL.TODO else DECIDED, rank=1 if st == RL.TODO else 2)
                out.append(m)
        out += [dict(m, id=f"own{i}", ink=OURS, rank=3) for i, m in enumerate(r.doc.found) if m["kind"] != "Comment"]      # the draft's own changes, in gray
        return sorted(out, key=lambda m: m["rank"])

    def _shown(self):
        r, f = self.reviews, self.show_only
        test = {ALL: lambda g: True, OPEN: lambda g: any(r.state(x) == RL.OPEN for x in g), TODO: lambda g: any(r.state(x) == RL.TODO for x in g),
                TWO: lambda g: len(g) > 1}.get(f, lambda g: any(x["author"] == f for x in g))
        return [g for g in r.groups() if test(g)]

    def filter(self, what):
        self.show_only = what
        self._changed()

    def _changed(self, light=None):
        """The list, the pills, the page and the buttons, after anything changed."""
        r = self.reviews
        c, who = r.counts(), r.people()
        if self.show_only not in (ALL, OPEN, TODO, TWO, *who):
            self.show_only = ALL
        self._fill_pills(c, who)
        self.list.fill(self._shown(), r.look_only)
        self.head.setText(counted(c, len(who)))
        any_ = bool(c["all"])
        for w in (self.head, self.pills, self.list):
            w.setVisible(any_)
        self.none.setVisible(not any_)
        self.b_add.setVisible(any_ and not r.look_only); self.b_undo.setVisible(any_ and not r.look_only or r.can_undo()); self.b_undo.setEnabled(r.can_undo())
        self.b_export.setVisible(any_)
        self.page_view.work.marks = self._marks()
        self.page_view.redraw(light)

    def _fill_pills(self, c, who):
        sheet = lambda t: (f"QPushButton{{border:1px solid {t['border_strong']};border-radius:12px;padding:3px 10px;background:{t['surface']};color:{t['text']}}}"   # noqa: E731
                           f"QPushButton:checked{{border:2px solid {t['accent']};background:{t['accent_soft']};color:{t['accent']};font-weight:600}}")
        rows = [(ALL, "All", ""), (OPEN, "To Decide", ""), (TODO, f"To Do ({c['todo']})", "Accepted notes someone still has to act on"),
                (TWO, f"Same Words ({c['same']})", "Where more than one comment is on the same words")] + ([(w, w, f"Only the comments of {w}") for w in who] if len(who) > 1 else [])
        old = [self.flow.itemAt(i).widget() for i in range(self.flow.count())]
        for k, (key, text, tip) in enumerate(rows):
            if k < len(old):
                b = old[k]
            else:
                b = QPushButton(); b.setCheckable(True); b.setObjectName("chip"); D.themed(b, sheet); keep(b); self.flow.addWidget(b)
                b.clicked.connect(lambda _c=False, b=b: self.filter(b.property("only")))
            b.setText(text.replace("&", "&&")); b.setToolTip(tip); b.setProperty("only", key); b.setChecked(key == self.show_only); b.setVisible(True)
        for b in old[len(rows):]:
            b.hide()
        self.flow.invalidate(); self.pills.updateGeometry()

    def go_mark(self, cid):
        self.page_view.light(cid)

    def _touched(self, mid):
        """A lit place clicked: the list goes to its comment, and to the next one on the same words when clicked again."""
        if self.reviews is None or mid.startswith("own"):
            return
        g = next((g for g in self.reviews.groups() if any(x["id"] == mid for x in g)), [])
        ids = [x["id"] for x in g]
        if self.list.now in ids:
            mid = ids[(ids.index(self.list.now) + 1) % len(ids)]
        if not self.list.pick(mid):
            self.filter(ALL); self.list.pick(mid)
        self.page_view.light(mid)

    # -------------------------------------------------------------- deciding
    def do(self, what, cid):
        """One of the list's own actions on a comment."""
        if self.reviews is None or self.reviews.look_only:
            return
        if what == "who":
            return self._who_menu(cid)
        if what == "why":
            return self.say_why(cid)
        self.decide(cid, {"accept": "Accept", "reject": "Reject", "done": "Done"}.get(what, ""))

    def decide(self, cid, what="", reason=None, owner=None):
        r = self.reviews
        ids = self.list.order()
        try:
            why = r.decide(cid, what, reason=reason, owner=owner)
        except OSError:
            return self._not_saved()
        if why:
            self.host.status(why)
        nxt = next((x for x in ids[ids.index(cid) + 1:]), "") if cid in ids else ""
        self._changed(light=cid)
        if cid not in self.list.order():                       # it left the list as it is filtered: the one after it is next
            self.list.now = nxt if nxt in self.list.order() else ""
        self.list.list.setFocus()
        diag.activity("review_comment_decided")
        return not why

    def _not_saved(self):
        diag.swallowed()
        self.host.status("The effort's record could not be saved, so nothing changed. Check that the effort's folder can be reached, then try again.")
        self.reviews._fresh(); self.reviews._undo and self.reviews._undo.pop()
        self._changed()
        return False

    def _who_menu(self, cid):
        x = self.reviews.get(cid)
        menu = QMenu(self)
        for n in self.host.people():
            a = menu.addAction(n); a.setCheckable(True); a.setChecked(n == x.get("owner")); a.triggered.connect(lambda _c=False, n=n: self.give(cid, n))
        menu.addSeparator()
        menu.addAction("Someone Else...", lambda: self.give(cid))
        if x.get("owner"):
            menu.addAction("No One", lambda: self.give(cid, ""))
        self.who_menu = menu                                   # held while it is open; the tests read it
        if not os.environ.get("AH_TEST"):
            menu.popup(QCursor.pos())
        return menu

    def give(self, cid, name=None):
        if name is None:
            name, ok = QInputDialog.getText(self, "Who Does It", "Name:")
            if not ok:
                return False
        try:
            self.reviews.give(cid, name)
        except OSError:
            return self._not_saved()
        self._changed(light=cid)
        return True

    def say_why(self, cid, text=None):
        """The reason a comment was rejected, when there is one to give."""
        if text is None:
            text, ok = QInputDialog.getText(self, "Say Why", "Why it is rejected:")
            if not ok:
                return False
        return self.decide(cid, "Reject", reason=text)

    def undo(self):
        try:
            done = self.reviews.undo()
        except OSError:
            return self._not_saved()
        self.say.hide()
        self._changed()
        return done

    # -------------------------------------------------------------- a reviewer's copy
    def add_copies(self, paths=None):
        """Every comment of one or more reviewed copies onto the list. Returns what each gave."""
        if paths is None:
            paths, _f = QFileDialog.getOpenFileNames(self, "The copies reviewers sent back", "", "Reviewed copies (*.pdf *.docx *.docm)")
        if self.reviews is not None and self.reviews.look_only and paths:
            self.open_draft(self.reviews.doc_id)
        got, says = [], []
        for p in paths or []:
            try:
                res = self._add(p)
            except _Stop:
                break
            except _No as e:
                says.append(html.escape(str(e)))
                continue
            got.append(res)
            says.append(self._said_add(os.path.basename(p), res))
        if not says:
            return got
        self.show_only = ALL
        self._changed()
        self._tell(" ".join(says))
        self._notes = [x["copy"] for x in got if x["edits"]]
        diag.activity("review_copies_added", n=len(got))
        return got

    def _add(self, path):
        import docintake as DI
        import sensitivity as S
        from . import offthread as OT
        r, name = self.reviews, os.path.basename(path)
        undo = len(r._undo)
        try:
            if r.had(path) is not None:
                return r.add_copy(path)

            def work():
                S.guard(path)
                return r.read(path)
            got = OT.run(self.host, "Reading the reviewed copy", name, work)
            kept = self._keep(path)
            return r.add_copy(path, got, kept=os.path.basename(kept), name=name)
        except (S.Spill, DI.Spill) as e:                       # marked above CUI: stop, nothing is copied
            from .sensgate import spill_stop
            spill_stop(self.host, e)
            raise _Stop from e
        except ValueError as e:
            other = self._other(path) if "does not look like" in str(e) else ""
            raise _No(str(e) + (f" It looks like a copy of {other}: choose that draft, then add it there." if other else "")) from e
        except (OSError, KeyError, SyntaxError) as e:
            diag.swallowed()
            r._fresh(); del r._undo[undo:]                     # a save that was refused leaves nothing half added
            raise _No(f"{name} could not be read or copied into the effort, so nothing of it was added. Close it if it is open, then try again.") from e

    def _other(self, path):
        """The name of another draft of the effort that a copy is a copy of, or ""."""
        import reviewplace as PL
        import reviewread as RD
        from . import offthread as OT
        others = [d for d in self.rows if d["id"] != self.reviews.doc_id]

        def work():
            try:
                texts = RD.read(path, copies=self.reviews.pages)["texts"]
            except (ValueError, KeyError, OSError, SyntaxError):
                diag.swallowed()
                return ""
            for d in others:
                try:
                    if PL.alike(RL.Reviews(self._record(), d["id"], d["name"], d["versions"]).texts, texts) >= RL.LIKE:
                        return d["name"]
                except (ValueError, KeyError, OSError, SyntaxError, AttributeError):
                    diag.swallowed()
            return ""
        return OT.run(self.host, "Looking for the draft it is a copy of", os.path.basename(path), work) if others else ""

    def _keep(self, path):
        """A reviewer's file copied into the effort as it came; one already there is used as it is."""
        import redlineprep as RP
        import workspace as W
        f = self.kept_in(make=True)
        W.make_folder(f)
        sha = RL._sha(path)
        for n in os.listdir(f):
            if os.path.isfile(os.path.join(f, n)) and os.path.getsize(os.path.join(f, n)) == os.path.getsize(path) and RL._sha(os.path.join(f, n)) == sha:
                return os.path.join(f, n)
        out = RP._unused(os.path.join(f, os.path.basename(path)))
        shutil.copyfile(path, out)
        return out

    def _said_add(self, name, res):
        name = html.escape(name)
        if res["same"]:
            return f"{name} is already on this list."
        now, who = html.escape(self.reviews.version["label"]), html.escape(" and ".join(res["who"][:3]) + (" and others" if len(res["who"]) > 3 else ""))
        out = f"{res['added']} comment{_pl(res['added'])} from {who} added." if res["added"] else f"Every comment in {name} was on this list already."
        if res["had"] and res["added"]:
            out += f" {res['had']} more {_pl(res['had'], 'were', 'was')} on it already."
        if res["from"]:
            out += f" The copy was made on {html.escape(res['from'])}" + (f"; {res['lost']} {_pl(res['lost'], 'are', 'is')} not found in {now}." if res["lost"] else f"; every one was found in {now}.")
        elif res["lost"]:
            out += f" {res['lost']} {_pl(res['lost'], 'are', 'is')} not found in {now}: see the end of the list."
        if res["edits"]:
            out += f" <a href='edits'>{res['edits']} paragraph{_pl(res['edits'])}</a> in it {_pl(res['edits'], 'were', 'was')} changed without Track Changes, so {_pl(res['edits'], 'they are', 'it is')} not on this list."
        return out

    def show_copies(self):
        from .redlinefound import show
        r = self.reviews
        n = lambda c: sum(1 for x in r._mine() if c["id"] in (x.get("copies") or []))   # noqa: E731
        return show(self.host, f"Reviewed copies of {r.name}", ("Copy", "Reviewers", "Added", "Made on", "Comments"),
                    [(c["file"], ", ".join(c.get("who") or []), say_day(c.get("added") or ""), c.get("made_on") or "", n(c)) for c in r.copies()])

    def show_edits(self):
        """What a copy's words say that the draft does not, typed with Track Changes off."""
        from .redlinefound import show
        rows = [(c["file"], x["place"], x["was"], x["now"]) for c in self.reviews.copies() if c["id"] in getattr(self, "_notes", ()) for x in c.get("edits") or []]
        return show(self.host, "Changed without Track Changes", ("Copy", "Place", "Your draft", "The copy"), rows)

    # -------------------------------------------------------------- the Word copy
    def export(self):
        """One dated copy of the draft with what was accepted. Returns its result, or None."""
        import reviewout as RO
        from . import offthread as OT
        r = self.reviews
        if r is None:
            return None
        try:
            r._fresh()
            res = OT.run(self.host, "Making the Word copy", r.name + ": the accepted comments, then the check", lambda: RO.export(r, folder(self.host)))
        except (OSError, ValueError, KeyError, SyntaxError) as e:
            diag.swallowed()
            self.host.status(str(e) if str(e).startswith("This ") else "The copy could not be written in the effort's Redlines folder. Nothing was changed.")
            return None
        if res is None:
            self._tell("Nothing is accepted yet, so there is nothing to put in a copy. Accept a comment first.")
            return None
        self.last = res
        self._tell(said_export(res))
        diag.activity("review_exported", n=res["edits"] + res["notes"])
        return res

    def found(self):
        """(columns, rows) of what the last copy has to look at."""
        r = self.last or {}
        rows = [("Not the same as your draft", x["place"], x["was"], x["now"]) for x in r.get("differences") or []]
        rows += [("Accepted, not in the copy", f"{x['author']}, {x.get('where') or ''}".strip(", "), x["words"], x["new"] or x["note"]) for x in r.get("not_placed") or []]
        return ("What", "Place", "Was", "Now"), rows

    def _tell(self, text):
        self.say.setText(text); self.say.show()

    def _link(self, where):
        from .redlinefound import show
        if where == "file":
            return _open(self.last["path"])
        if where == "edits":
            return self.show_edits()
        return show(self.host, os.path.basename(self.last["path"]), *self.found())


class _Stop(Exception):
    """A copy marked above CUI: nothing more is added."""


class _No(Exception):
    """A copy that cannot be added, in words."""


def said_export(r):
    """One line about the copy just made: what is in it, whether it checks out, and what is not in it."""
    parts = [f"{r['edits']} edit{_pl(r['edits'])}"] * bool(r["edits"]) + [f"{r['notes']} note{_pl(r['notes'])}"] * bool(r["notes"])
    out = [f"<a href='file'>{html.escape(os.path.basename(r['path']))}</a> made with {' and '.join(parts) or 'nothing in it'}. Your draft is not changed."]
    k = len(r["differences"])
    out.append("With the changes taken back it is your draft, word for word." if not k else f"<a href='found'>{k} difference{_pl(k)}</a> from your draft: look before you use it.")
    if r["open"]:
        out.append(f"{r['open']} comment{_pl(r['open'])} not decided yet {_pl(r['open'], 'are', 'is')} left out.")
    if r["not_placed"]:
        k = len(r["not_placed"])
        out.append(f"<a href='found'>{k} accepted comment{_pl(k)} {_pl(k, 'are', 'is')} not in it</a>: {_pl(k, 'their', 'its')} words are not in this draft, or the draft has a change of its own there.")
    if r["undone"]:
        out.append("The draft's own tracked changes in headers, footers and footnotes are not in the copy.")
    return " ".join(out)
