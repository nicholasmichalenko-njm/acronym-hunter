"""One acronym list per document in a program (4.295.0, PB-B; claude/stationkeeper-programs-direction-2026-11-25.md,
"Programs beside efforts"; Nicholas's card 2026-12-21 17:54 MT: "One list per document").

In a program Decide, Lists and First use work one program document at a time. Each document has a folder of its own in
the program's app data, <app data>/program_documents/<document id>/: its finds and decisions (session.json), its list
(<document> Acronym List.xlsx), its picked meanings, the places left out, its flags, its backups. Everything else (the
documents themselves, the picture readings, the exclusion list, the settings) stays the program's. An effort is as it
was: one list.

- A meaning decided in one document is offered first in the others, the newest decided first, naming its document.
- Not a term holds in every document of the program; a document's own decision wins, and taking it back takes it back.
- A program from before 4.295.0 had one shared list. It is kept, unchanged, as a source of meanings; each document
  starts, once, from its own finds there with what was decided about them.

holds(ws)                         a program's workspace (programs.holds)
docs(ws) -> [{"id", "ids", "name", "path", "files"}]: the program documents by name; files of one name are one document
pick(ws) / set_pick(ws, id)       the document the Acronyms pages are on
open_session(ws, home, efforts, settings, doc=None) -> the document's AcronymSession (.doc, .home); home: the program's
    (list path, name). With no document yet, a session on nothing (.doc is None)
home_of(session) -> the program's (list path, name), or an effort's own
note(session, terms, on)          Not a term, for the whole program; sync(session): the program's Not a term and the
    other documents' meanings laid on this document's finds
merged(list path, name) -> every list of the program read as one (never saved); an effort's list as it is
lay_job(...)                      an Acronym Finder job into its documents' own lists (acrcarry)
Rules only (No AI); nothing leaves the PC; no Qt."""
import copy, os
from types import SimpleNamespace

import diag
import effort as E
import programs as PG
import workspace as W

FOLDER, SLOT, NOTS, NONE = "program_documents", "document.json", "not_terms.json", "_none"
FORMAT = 1                                        # formats.py "program document" and "program not terms"
PICK = "acronym_program_document"                 # the program's setting: the document picked last
TAIL = " Acronym List.xlsx"
SOURCE = "Program"                                # acrsuggest's name for a meaning decided elsewhere in the program
FILES = ("session.json", "choices.json", "excluded_instances.json", "acronym_flags.json", "recovery", "backups")
KEYS = ("picked_definitions", "acronym_later", "seen_terms", "acronym_timeline", "acronym_volume_use",
        "acronym_figure_use", "program_not_terms")
MARKED = "program_not_terms"                      # the document's rows that are Not a term only because the program says so
holds = PG.holds


class DocWorkspace(W.Workspace):
    """The program's workspace with one document's own finds, decisions, flags and picked meanings."""

    def __init__(self, ws, folder, name):
        self.doc_root = self.flags_root = folder
        super().__init__(ws.root, name, os.path.join(folder, "choices.json"))
        os.makedirs(folder, exist_ok=True)

    def p(self, *parts):
        return os.path.join(self.doc_root if parts and parts[0] in FILES else self.root, *parts)

    def _mine(self):
        d = W.read_json(os.path.join(self.doc_root, "settings.json"), {})
        return d if isinstance(d, dict) else {}

    def get(self, key, default=None):
        return self._mine().get(key, default) if key in KEYS else super().get(key, default)

    def set(self, key, value):
        if key not in KEYS:
            return super().set(key, value)
        W.write_json(os.path.join(self.doc_root, "settings.json"), dict(self._mine(), **{key: value}))


# ------------------------------------------------------------------ the documents
def docs(ws):
    import app_gui as A
    import draftvols as DV
    lib = DV._library(ws) if ws is not None and holds(ws) else None
    by = {}
    for d in (lib.all if lib is not None else ()):
        v = lib.latest(d) if d.get("versions") else None
        p = lib.path_of(v) if v else ""
        if not (p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in A.SUPPORTED_EXTS):
            continue
        name = d.get("name") or os.path.splitext(os.path.basename(p))[0]
        g = by.setdefault(name, {"id": d["id"], "ids": [], "name": name, "path": p, "files": []})
        g["ids"].append(d["id"])
        g["files"] += [x["file"] for x in d["versions"] if x.get("file") and x["file"] not in g["files"]]
        if os.path.getmtime(p) >= os.path.getmtime(g["path"]):       # as draftvols: the newest file under that name
            g["path"] = p
    for g in by.values():                         # filed twice under one name: the folder made for either is the document's
        g["id"] = next((i for i in g["ids"] if os.path.isdir(folder(ws, i))), g["id"])
    return sorted(by.values(), key=lambda g: g["name"].casefold())


def folder(ws, doc_id):
    return os.path.join(ws.root, FOLDER, str(doc_id))


def find(rows, doc_id):
    return next((d for d in rows if doc_id and doc_id in d["ids"]), None)


def of_path(rows, path):
    """The program document a file is (any of its versions, by its file name)."""
    n = os.path.normcase(os.path.basename(str(path or "")))
    return next((d for d in rows if any(os.path.normcase(f) == n for f in d["files"])), None)


def pick(ws, rows=None):
    """The document picked last while it is still there, else the first one; None with no document."""
    rows = docs(ws) if rows is None else rows
    return find(rows, ws.get(PICK)) or (rows[0] if rows else None)


def set_pick(ws, doc_id):
    if ws.get(PICK) != doc_id:
        ws.set(PICK, doc_id)


def is_word(d):
    return bool(d) and d["path"].lower().endswith(".docx")


def list_path(root, name):
    """The document's list in its folder; it keeps the file it was first saved in when the document is renamed."""
    try:
        got = sorted(n for n in os.listdir(root) if n.endswith(TAIL) and not n.startswith("~$"))
    except OSError:
        got = []
    return os.path.join(root, got[0] if got else (PG.safe_name(name)[:60] or "Document") + TAIL)


# ------------------------------------------------------------------ one document's session
def open_session(ws, home, efforts, settings=None, doc=None):
    import acrsession as S
    rows = docs(ws)
    d = find(rows, doc) if doc else pick(ws, rows)
    root = folder(ws, d["id"] if d else NONE)
    name = d["name"] if d else home[1]
    slot = os.path.join(root, SLOT)
    was = W.read_json(slot, None)
    s = S.AcronymSession(DocWorkspace(ws, root, name), list_path(root, name), efforts, settings)
    s.doc, s.home = d, tuple(home)
    s.restore()
    if d is None:
        return s
    if not isinstance(was, dict):
        adopt(ws, home[0], s, d)
    elif was.get("name") != name:                 # renamed on Documents: its finds, readings and list go by the new name
        import draftrename as DR
        DR.rename(s.ws, s, was.get("name") or "", name)
        if s.effort.rows:
            s.effort.name = name
            s._save_list_now(s.effort, backup=False)
    if not isinstance(was, dict) or was.get("name") != name:
        W.write_json(slot, {"format": FORMAT, "name": name})
    s.effort.name = name
    sync(s)
    return s


def home_of(session):
    got = getattr(session, "home", None)
    L = getattr(session, "effort", None)
    return got or ((L.path, L.name) if L is not None else ("", ""))


def home_name(session):
    return home_of(session)[1]


def adopt(ws, shared_list, s, d):
    """Call c: the document's own finds in the program's earlier shared list, with what was decided about them. Once,
    when the document's folder is made; the shared list and its finds are only read. Returns how many finds came."""
    import acrdocpart as P
    old = ws.load_session() or {}
    L = E.EffortList(shared_list).load() if E.present(shared_list) else None
    if not old.get("results"):
        return 0
    src = SimpleNamespace(**{k: old.get(k) or {} for k in P.TERM_KEYS + P.PLACE_KEYS + ("results", "last_scan")})
    p = P.part(src, ws, d["files"], d["name"])
    p.update(readings=[], acts=None, read=None)   # the readings are kept by the document's name for the whole program
    if p["paths"]:
        s.last_scan = {"paths": [], "folder": None, "cache": {}}
        s.scanned_paths.update({os.path.basename(x): x for x in p["paths"]})
    P.put(s, s.ws, p)
    have = set(p["results"])
    for k in ("variants_auto", "wrong_auto"):
        getattr(s, k).update({t: v for t, v in (old.get(k) or {}).items() if t in have})
    s.variant_no, s.rules_extra = list(old.get("variant_no") or []), dict(old.get("rules_extra") or {})
    choices = {t: v for t, v in ws.load_choices().items() if t in have}
    if choices:
        W.write_json(s.ws.choices_file, choices)
    s.ws.save_instance_excludes({t: [x for x in locs if any(x.startswith(f) for f in d["files"])]
                                 for t, locs in ws.instance_excludes().items()})
    for k in ("acronym_volume_use", "acronym_figure_use"):
        use = {t: {d["name"]: v[d["name"]]} for t, v in (ws.get(k, {}) or {}).items() if d["name"] in (v or {})}
        if use:
            s.ws.set(k, use)
    if L is not None:
        want = set(have)
        for t in have:                            # the term a plural, a form or a writing belongs to comes with it
            x = p["results"][t]
            want |= {x.get(k) for k in ("plural_of", "form_of", "alt_of") if x.get(k)}
            want |= {v for v in (s.plurals.get(t), s.forms.get(t)) if v}
        s.effort.order = [t for t in L.order if t in want and t in L.rows]
        s.effort.rows = {t: dict(L.rows[t]) for t in s.effort.order}
        s.effort.history = [list(h) for h in L.history if len(h) > 2 and h[2] in s.effort.rows]
        if s.effort.rows:
            s._save_list_now(s.effort, backup=False)
    s.apply_effort()
    s.save_now()
    return len(have)


# ------------------------------------------------------------------ Not a term, for the whole program (call a)
def _nots(root):
    d = W.read_json(os.path.join(root, FOLDER, NOTS), None)
    return {t: list(v) for t, v in (d.get("terms") or {}).items()} if isinstance(d, dict) else None


def nots(ws, shared_list=""):
    """{term: [the documents that said so]}. Read the first time, the earlier shared list's Not a term rows start it."""
    got = _nots(ws.root)
    if got is None:
        L = E.EffortList(shared_list).load() if shared_list and E.present(shared_list) else None
        got = {t: ["shared"] for t, r in (L.rows if L is not None else {}).items() if r.get("Status") == E.NOT}
        if got:
            _keep_nots(ws, got)
    return got


def _keep_nots(ws, terms):
    W.write_json(os.path.join(ws.root, FOLDER, NOTS), {"format": FORMAT, "terms": terms})


def note(session, terms, on):
    """A term called Not a term in the open document (on), or no longer. Taking back one the program gave this document
    takes it back everywhere; taking back this document's own leaves another document's."""
    doc = getattr(session, "doc", None)
    if doc is None or not terms:
        return 0
    ws = session.ws
    got, mine = nots(ws, session.home[0]), set(ws.get(MARKED, []) or [])
    n = 0
    for t in terms:
        by = list(got.get(t) or [])
        now = by + [doc["id"]] if on and doc["id"] not in by else by if on else \
            [] if t in mine or by == ["shared"] else [x for x in by if x != doc["id"]]
        if now != by:
            n += 1
            got.pop(t, None)
            if now:
                got[t] = now
    if mine & set(terms):
        ws.set(MARKED, sorted(mine - set(terms)))
    if n:
        _keep_nots(ws, got)
    return n


# ------------------------------------------------------------------ what the other documents decided (call b)
_READ = {}                                        # {a list's file: (its time and size, [(term, meaning, when)])}


def _when(L, term):
    """When the term was last decided: its newest line in the list's history that is not a scan's."""
    return max((h[0] for h in L.history if len(h) > 3 and h[2] == term and not str(h[3]).startswith(E.SCAN_GONE)), default="")


def _decided(path):
    p = E.store(path)
    try:
        st = os.stat(p)
        key = (st.st_mtime_ns, st.st_size)
    except OSError:
        return []
    if _READ.get(p, (None,))[0] != key:
        import acrsay as SAY
        try:
            L = E.EffortList(path).load()
        except Exception:  # noqa: BLE001  a list that cannot be read offers nothing
            diag.swallowed()
            return []
        _READ[p] = (key, [(t, m, _when(L, t)) for t, r in L.rows.items() if r.get("Status") != E.NOT
                          for m in SAY.meanings(r.get("Definition", "")) if m.strip()])
    return _READ[p][1]


def meanings(session):
    """{term: [{"definition", "why", "when"}]}: decided in the program's other documents, the newest decided first, and
    in its earlier shared list."""
    doc = getattr(session, "doc", None)
    if doc is None:
        return {}
    rows = []
    for d in docs(session.ws):
        if d["id"] != doc["id"]:
            root = folder(session.ws, d["id"])
            rows += [(when, t, m, f"Decided in {d['name']}") for t, m, when in _decided(list_path(root, d["name"]))]
    rows += [(when, t, m, "In the program's earlier list") for t, m, when in _decided(session.home[0])]
    out = {}
    for when, t, m, why in sorted(rows, key=lambda r: r[0], reverse=True):
        out.setdefault(t, []).append({"definition": m, "why": why, "when": when})
    return out


def sync(session):
    """Lay the program's Not a term and the other documents' meanings on this document's finds: when it opens, and after
    each reading. Returns True when its list changed."""
    if getattr(session, "doc", None) is None:
        return False
    known = getattr(session, "program_meanings", None)
    if known is None:
        known = session.program_meanings = meanings(session)
    for t, d in session.results.items():
        if known.get(t):
            d["program_meanings"] = known[t]
        else:
            d.pop("program_meanings", None)
    ws, L = session.ws, session.effort
    got, mine = nots(ws, session.home[0]), set(ws.get(MARKED, []) or [])
    new = [t for t in session.results if t in got and t not in L.rows]
    gone = [t for t in mine if t not in got]
    if not new and not gone:
        return False
    for t in new:
        L.add_or_update(t, change_note="Not a term in this program", Status=E.NOT)
    for t in gone:
        if (L.rows.get(t) or {}).get("Status") == E.NOT:
            L.remove(t)
    ws.set(MARKED, sorted((mine | set(new)) - set(gone)))
    session._save_effort_list()
    session.apply_effort()
    session.save()
    return True


# ------------------------------------------------------------------ the program's lists as one
class Merged(E.EffortList):
    def save(self):
        raise RuntimeError("the program's lists read as one are never saved")


def merged(path, name=""):
    """Every document's list and the earlier shared one as one list to read: a term's newest meaning; Not a term only
    where no document lists it. An effort's list is read as it is."""
    root = W.data_dir_for(path) if path else ""
    ws = SimpleNamespace(root=root, p=lambda *a: os.path.join(root, *a))
    if not root or not holds(ws) or not os.path.isdir(os.path.join(root, FOLDER)):
        return E.EffortList(path, name).load()
    out = Merged(path, name).load()
    best = {t: (_rank(r), _when(out, t)) for t, r in out.rows.items()}
    for d in docs(ws):
        try:
            L = E.EffortList(list_path(folder(ws, d["id"]), d["name"])).load()
        except Exception:  # noqa: BLE001
            diag.swallowed()
            continue
        for t in L.order:
            k = (_rank(L.rows[t]), _when(L, t))
            if t not in best or k >= best[t]:
                if t not in best:
                    out.order.append(t)
                best[t], out.rows[t] = k, copy.copy(L.rows[t])
    return out


def _rank(r):
    return 0 if r.get("Status") == E.NOT else 2 if (r.get("Definition") or "").strip() else 1
