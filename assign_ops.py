"""Every Assign decision as plain functions on a compliance matrix, without any screen (2.59.0, for the Qt edition;
the same rules as compliance_page): compliance requirement in a section (a sentence can be in several), support
(context) for requirements, the customer's, not used, combine, split, sections, links, author(s), notes, and undo.
Rules only (No AI); nothing leaves the PC.
"""
import copy
import compliance as C
import setupdoc as SD
from counted import s as _pl

UNDO_STEPS = 40


def _copy(x):
    """A copy for Undo with nothing shared with the original. 4.30.4: several times faster than copy.deepcopy on
    thousands of pieces (plain lists, dicts and text); anything it cannot take is copied the old way."""
    try:
        import pickle
        return pickle.loads(pickle.dumps(x, pickle.HIGHEST_PROTOCOL))
    except Exception:  # noqa: BLE001
        return copy.deepcopy(x)


class Review:
    """A matrix being assigned: its decisions, an undo history and the last requirement clicked (what C supports)."""

    def __init__(self, M):
        self.M = M
        self.undo = []
        self.last_req = None

    # ------------------------------------------------------------ looking
    def item(self, iid):
        """The piece with this id. 4.30.4: found through an index, not by reading down the whole list. Shred asks for a
        piece once per box on every redraw, so with 4,000 pieces each click read the list 4,000 times. The index is
        checked on every use (the place it names must still hold that id), so a list that changed is never read wrong."""
        items = self.M.items
        idx = getattr(self, "_idx", None)
        if idx is not None and self._idx_of is items:
            k = idx.get(iid)
            if k is not None and k < len(items) and items[k].get("id") == iid:
                return items[k]
        self._idx = idx = {}
        for k, it in enumerate(items):
            idx.setdefault(it.get("id"), k)                 # the first with an id, as before
        self._idx_of = items
        k = idx.get(iid)
        return items[k] if k is not None else None

    def files(self):
        """The documents the pieces are from; never a matrix made outside the app that rows came from (4.366.0)."""
        books = set(SD.setup_of(self.M).get("their_files") or ()) - {s[0] for s in self.M.sources if s}
        out = []
        for it in self.M.items:
            if it.get("file") and it["file"] not in out and it["file"] not in books:
                out.append(it["file"])
        return out

    def rows_of(self, f):
        return [it for it in self.M.items if it.get("file") == f]

    def labels(self):
        return [C.outline_label(o) for o in self.M.outline]

    def related(self, it):
        """(ids, how): a requirement's support sentences ("supports"), or the requirements a support sentence backs
        up ("hosts")."""
        if it is None:
            return [], ""
        if it.get("decision") == "Keep":
            return [x["id"] for x in self.M.items if x.get("decision") == "Context" and it["id"] in C.cf_ids(x.get("context_for", ""))], "supports"
        if it.get("decision") == "Context":
            return C.cf_ids(it.get("context_for", "")), "hosts"
        return [], ""

    def counts(self):
        """{section label: compliance requirements in it}."""
        out = {}
        for it in self.M.items:
            if it.get("decision") == "Keep":
                for lab in SD.item_sections(self.M, it):
                    out[lab] = out.get(lab, 0) + 1
        return out

    # ------------------------------------------------------------ history
    def group(self):
        """3.18.2: one Undo step for a change made of several (L on an undecided sentence: a requirement, then L)."""
        import contextlib

        @contextlib.contextmanager
        def _g():
            outer = getattr(self, "_group", False)
            if not outer:
                self._group, self._group_taken = True, False
            try:
                yield self
            finally:
                if not outer:
                    self._group = False
        return _g()

    def snap(self, label=""):
        """Before a change: the sentences, the setup and (3.18.2) the response structure, with what the change is
        ("add section 1.3"), so Undo puts all of it back and can say what it undoes. Inside a group only the first
        snapshot is kept."""
        if getattr(self, "_group", False):
            if self._group_taken:
                return
            self._group_taken = True
        extra = None
        if getattr(self, "extra_get", None):              # 3.29.1: what lives outside the matrix (captures' sections)
            try:
                extra = self.extra_get()
            except Exception:  # noqa: BLE001
                extra = None
        self.undo.append((_copy(self.M.items), _copy(SD.setup_of(self.M)),
                          _copy(getattr(self.M, "outline", None)), label or "", extra,
                          _copy(getattr(self.M, "headings", None))))      # 4.381.0: the customer's headings (numberoffer)
        del self.undo[:-UNDO_STEPS]
        self._fresh = True

    def label_last(self, label):
        """Name the change the last snapshot is for, once, right after the change (when its name is known); a snapshot
        that has a name keeps it."""
        if self.undo and label and getattr(self, "_fresh", False) and not self.undo[-1][3]:
            self.undo[-1] = self.undo[-1][:3] + (" ".join(str(label).split())[:90],) + tuple(self.undo[-1][4:])
        self._fresh = False

    def undo_label(self):
        """What Undo would put back ('' when there is nothing)."""
        return (self.undo[-1][3] or "the last change") if self.undo else ""

    def changed(self):
        C.link_contexts(self.M.items)
        self.M.pending = True

    def undo_last(self):
        if not self.undo:
            return False
        items, setup, outline, _label, *rest = self.undo.pop()
        if rest and rest[0] is not None and getattr(self, "extra_set", None):
            try:
                self.extra_set(rest[0])
            except Exception:  # noqa: BLE001
                pass
        self.M.items[:] = items
        self.M.setup = setup
        if outline is not None:                       # 3.18.2: a section added, moved, renamed or taken out comes back
            self.M.outline[:] = outline
        if len(rest) > 1 and rest[1] is not None:
            self.M.headings[:] = rest[1]
        self.M.pending = True
        return True

    # ------------------------------------------------------------ decisions
    def req(self, rows, label):
        """R: compliance requirements in section label; one already in another section is put in this one too."""
        if not rows:
            return 0
        if not label:                                  # 2.68.0: a requirement before the structure exists; placed later
            self.snap()
            todo = [it for it in rows if it.get("decision") != "Keep"]
            for it in todo:
                SD.clear_sections(self.M, it)
            if todo:
                C.assign_requirement(self.M.items, todo, "")      # 4.30.4: once for all of them, not once for each
            for it in todo:
                self.M.log(it["id"], "compliance requirement (no section yet)")
            if len(rows) == 1:
                self.last_req = rows[0]["id"]
            self.changed()
            return len(rows)
        if label not in set(self.labels()):
            return 0
        self.snap()
        new = [it for it in rows if it.get("decision") != "Keep" or not it.get("map")]
        for it in new:
            SD.clear_sections(self.M, it)
        if new:
            C.assign_requirement(self.M.items, new, label)
        for it in rows:
            if it in new:
                self.M.log(it["id"], f"compliance requirement in {label}")
            elif SD.add_section(self.M, it, label):
                self.M.log(it["id"], f"also in {label}")
        if len(rows) == 1:
            self.last_req = rows[0]["id"]
        self.changed()
        return len(rows)

    def put_in(self, rows, label):
        """3.18.2 Put in section: a decided sentence keeps its decision and goes in label too (a requirement, support,
        the customer's); an undecided one becomes a requirement there (as R). Ignored sentences stay out of the
        response. One Undo step. Returns how many are in label now."""
        if not rows or label not in set(self.labels()):
            return 0
        self.snap(f"put {len(rows)} piece{_pl(len(rows))} in {label}")
        new = [it for it in rows if not it.get("decision")]
        if new:
            C.assign_requirement(self.M.items, new, label)
            for it in new:
                self.M.log(it["id"], f"compliance requirement in {label}")
        n = len(new)
        for it in rows:
            if it in new or it.get("decision") not in ("Keep", "Context", "Customer"):
                continue
            if SD.add_section(self.M, it, label):
                self.M.log(it["id"], f"also in {label}")
            n += 1
        self.changed()
        return n

    def ctx(self, rows, req_ids=None):
        """C: support for req_ids, else the last requirement clicked, else the nearest requirement."""
        if not rows:
            return 0
        self.snap()
        last = self.item(self.last_req) if self.last_req else None
        if last is not None and (last.get("decision") != "Keep" or last in rows):
            last = None
        for it in rows:
            ids = list(req_ids) if req_ids else ([last["id"]] if last is not None else
                                                 [x for x in [C.default_context_for(self.M.items, it)] if x])
            SD.clear_sections(self.M, it)
            C.assign_context(self.M.items, [it], ids)
            self.M.log(it["id"], f"context for {it.get('context_for', '') or 'nothing yet'}")
        self.changed()
        return len(rows)

    def customer(self, rows):
        if not rows:
            return 0
        self.snap()
        C.assign_customer(self.M.items, rows)
        for it in rows:
            SD.clear_sections(self.M, it)
            self.M.log(it["id"], "customer's (identified, not answered)")
        self.changed()
        return len(rows)

    def clear(self, rows):
        if not rows:
            return 0
        self.snap()
        C.clear_assignment(self.M.items, rows)
        for it in rows:
            SD.clear_sections(self.M, it)
            self.M.log(it["id"], "not used (cleared)")
        self.changed()
        return len(rows)

    def ignore(self, rows):
        """3.18.1 X: ignored, a decision of its own (not used in the response), shown grey on the page."""
        if not rows:
            return 0
        self.snap()
        C.ignore_assignment(self.M.items, rows)
        for it in rows:
            SD.clear_sections(self.M, it)
            self.M.log(it["id"], "ignored (not used)")
        self.changed()
        return len(rows)

    def combine(self, rows, places=None):
        """M: one sentence from several (they need not be next to each other); each part keeps its place."""
        if len(rows) < 2:
            return None
        self.snap()
        for r in rows:
            if not r.get("place") and places and r["id"] in places:
                r["place"] = places[r["id"]][0]
        first = C.merge_items(self.M.items, [r["id"] for r in rows])
        self.M.log(first["id"], f"merged {len(rows)} rows")
        self.changed()
        return first

    def split(self, it, at=None):
        """S: the sentence in parts at character at (else where the rules see two requirements), the same way the
        tkinter edition splits: parts get ids with a, b..., no decision; support for the old row goes to the first part.
        Returns the parts, or [] when it cannot be split there."""
        text = it.get("text", "")
        if at is not None and 0 < at < len(text) and text[:at].strip() and text[at:].strip():
            parts = [text[:at].strip(), text[at:].strip()]
        else:
            parts = C.split_text(text)
        if len(parts) < 2:
            return []
        self.snap()
        i = self.M.items.index(it)
        new = []
        for n, p in enumerate(parts):
            x = dict(it)
            x.update(text=p, id=f"{it['id']}{chr(97 + n)}", key=C.text_key(p), compound=False, decision="", context_for="",
                     draft="", draft_cf="", place="")
            new.append(x)
        self.M.items[i:i + 1] = new
        C.remap_context_for(self.M.items, it["id"], new[0]["id"])
        SD.clear_sections(self.M, it)
        self.M.log(it["id"], f"split into {len(new)}")
        self.changed()
        return new

    def extract(self, it, s, e):
        """3.20.3: the characters s..e of a sentence become a sentence of their own, between what comes before and after
        (each a sentence too, when it holds words). One Undo step. Returns the middle part, or None."""
        text = it.get("text", "")
        s, e = max(0, s), min(len(text), e)
        before, mid, after = text[:s].strip(), text[s:e].strip(), text[e:].strip()
        if not mid or (not before and not after):
            return None
        with self.group():
            self.snap("extract words into their own piece")
            parts = [p for p in (before, mid, after) if p]
            i = self.M.items.index(it)
            new = []
            for n, p in enumerate(parts):
                x = dict(it)
                x.update(text=p, id=f"{it['id']}{chr(97 + n)}", key=C.text_key(p), compound=False, decision="", context_for="",
                         draft="", draft_cf="", place="", area="")
                new.append(x)
            self.M.items[i:i + 1] = new
            C.remap_context_for(self.M.items, it["id"], new[0]["id"])
            SD.clear_sections(self.M, it)
            self.M.log(it["id"], f"words extracted into {new[parts.index(mid)]['id']}")
            self.changed()
        return new[parts.index(mid)]

    def add_section(self, it, label):
        if label not in set(self.labels()):
            return False
        self.snap()
        ok = SD.add_section(self.M, it, label)
        self.changed()
        return ok

    def remove_section(self, it, label):
        self.snap()
        ok = SD.remove_section(self.M, it, label)
        self.M.log(it["id"], f"removed from {label}")
        self.changed()
        return ok

    def link(self, sup, req_id):
        self.snap()
        C.assign_context(self.M.items, [sup], list(dict.fromkeys(C.cf_ids(sup.get("context_for", "")) + [req_id])))
        self.changed()

    def unlink(self, sup, req_id):
        self.snap()
        ids = [i for i in C.cf_ids(sup.get("context_for", "")) if i != req_id]
        C.assign_context(self.M.items, [sup], ids, section=None if ids else (sup.get("map") or None))
        self.M.log(sup["id"], f"support no longer for {req_id}")
        self.changed()

    def set_lm(self, rows, lm):
        """2.68.0: L (Instructions, Conditions and Notices to Offerors) or M (Evaluation Factors for Award); a sentence
        not yet a requirement becomes one (in the target section, or none yet)."""
        if not rows:
            return 0
        self.snap()
        n = SD.set_lm(self.M, rows, lm)
        self.changed()
        return n

    def set_authors(self, rows, text):
        value = ", ".join(SD.split_names(text))
        rows = [it for it in rows if it.get("decision") in ("Keep", "Context") and (it.get("owner") or "") != value]
        if not rows:
            return 0
        self.snap()
        for it in rows:
            it["owner"] = value
            self.M.log(it["id"], f"author(s): {value or '(section lead)'}")
        self.changed()
        return len(rows)

    def set_notes(self, it, text):
        text = (text or "").strip()
        if (it.get("notes") or "").strip() == text:
            return False
        it["notes"] = text
        self.M.log(it["id"], "notes changed")
        self.changed()
        return True
