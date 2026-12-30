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
lay_job(...)                      an Acronym Finder job into its documents' own lists (acrcarry.carry)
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
        "acronym_figure_use", "draft_names_list", "program_not_terms", "acr_held_places", "acr_held_started", "acr_held_count",   # 4.348.0: acrdoubt
        "acr_ordinary_kept")                       # 4.365.0: acrordinary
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


def folders(root):
    """The effort's or program's app data folder, then each program document's own."""
    top = os.path.join(root, FOLDER)
    try:
        return [root] + [os.path.join(top, n) for n in sorted(os.listdir(top)) if n != NONE and "_coming" not in n and os.path.isdir(os.path.join(top, n))]
    except OSError:
        return [root]


def find(rows, doc_id):
    return next((d for d in rows if doc_id and doc_id in d["ids"]), None)


def of_path(rows, path):
    """The program document a file is (any of its versions, by its file name)."""
    n = os.path.normcase(os.path.basename(str(path or "")))
    return next((d for d in rows if any(os.path.normcase(f) == n for f in d["files"])), None)


def of_sha(ws, lib, sha):
    """The program document a file with this content is kept as."""
    got = lib.find_sha(sha) if lib is not None else None
    return find(docs(ws), got[0]["id"]) if got is not None else None


def readings_part(ws, lib, d):
    """What goes to the Trash with a program document deleted whole: its readings only (they are kept by its name). Its
    folder, with its finds and its list, stays and is its own again when it is put back; when another document of the
    same name is still there, the folder is that one's now."""
    import acrdocpart as P
    others = [x for x in lib.all if x["id"] != d["id"] and x.get("name") == d.get("name")]
    if others:
        mine, theirs = folder(ws, d["id"]), folder(ws, others[0]["id"])
        if os.path.isdir(mine) and not any(os.path.isdir(folder(ws, x["id"])) for x in others):
            os.rename(mine, theirs)
        return None
    return P.part(None, ws, [], d.get("name") or "", d["id"])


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
    if d is not None:                             # 4.329.1: work left under the number it had before, copied
        __import__("programback").bring_back(ws, d)
    was = W.read_json(slot, None)
    s = S.AcronymSession(DocWorkspace(ws, root, name), list_path(root, name), efforts, settings)
    s.doc, s.home = d, tuple(home)
    s.effort.first_use = ((efforts.get(home[1]) if efforts is not None else None) or {}).get("first_use") or s.effort.first_use
    s.restore()
    if d is None:
        return s
    if not isinstance(was, dict):
        adopt(ws, home[0], s, d)
    elif was.get("name") != name:                 # renamed on Documents: its finds, readings and list go by the new name
        import draftrename as DR
        DR.rename(s.ws, s, was.get("name") or "", name, home[0])
        if s.effort.rows:
            s.effort.name = name
            s._save_list_now(s.effort, backup=False)
    if not isinstance(was, dict) or was.get("name") != name:
        W.write_json(slot, dict(was if isinstance(was, dict) else {}, format=FORMAT, name=name))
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


# ------------------------------------------------------------------ an Acronym Finder job
def program_at(root):
    return holds(SimpleNamespace(root=root, p=lambda *a: os.path.join(root, *a)))


def check_lists(root):
    """Raises effort.ListLocked when a document's list is open in Excel, before anything is changed."""
    for f in folders(root)[1:]:
        p = E.store(list_path(f, ""))
        if os.path.isfile(p):
            try:
                open(p, "r+b").close()
            except OSError:
                raise E.ListLocked(p) from None


def _job_part(folder, stage, mine, every, first):
    """The job's kept work for one of its documents, written to stage: the finds with a place in it (mine: its file
    names), what was decided about them, and, for the first document, the finds with no place in any. Returns (the terms, the
    terms with the ones they belong to)."""
    import acrdocpart as P
    of = lambda x, names: any(str(x).startswith(n) for n in names)     # noqa: E731
    ours = lambda x: of(x, mine) or (first and not of(x, every))       # noqa: E731
    s = W.read_json(os.path.join(folder, "session.json"), {}) or {}
    res = {}
    for t, d in (s.get("results") or {}).items():
        if not isinstance(d, dict):
            continue
        locs = list(d.get("locations") or [])
        keep = [x for x in locs if ours(x)]
        if keep or (first and not locs):
            res[t] = dict(d, locations=keep, count=d.get("count") if len(keep) == len(locs) else len(keep))
    out = {"results": res, "last_scan": {"paths": [], "folder": None}}
    for k in P.TERM_KEYS:
        out[k] = {t: v for t, v in (s.get(k) or {}).items() if t in res}
    for k in P.PLACE_KEYS:
        out[k] = {a: v for a, v in (s.get(k) or {}).items() if a in res or ours(a)}
    W.write_json(os.path.join(stage, "session.json"), out)
    W.write_json(os.path.join(stage, "choices.json"),
                 {t: v for t, v in (W.read_json(os.path.join(folder, "choices.json"), {}) or {}).items() if t in res})
    left = W.read_json(os.path.join(folder, "excluded_instances.json"), {}) or {}
    W.write_json(os.path.join(stage, "excluded_instances.json"), {t: [x for x in v if ours(x)] for t, v in left.items()
                                                                  if t in res and isinstance(v, list)})
    st = W.read_json(os.path.join(folder, "settings.json"), {}) or {}
    W.write_json(os.path.join(stage, "settings.json"), {k: {t: v for t, v in st[k].items() if t in res} for k in P.SETTINGS
                                                        if isinstance(st.get(k), dict)})
    base = {x.get(k) for x in res.values() for k in ("plural_of", "form_of", "alt_of")}      # the term a plural or a form is of
    base |= {v for k in ("plurals", "forms") for v in out[k].values() if isinstance(v, str)}
    return set(res), set(res) | (base - {None, ""})


def lay_job(registry, target, folder_, listed, source, files, where, out):
    """acrcarry.carry into a program: the job's part for each of its documents goes into that document's own finds and
    list, and the program opens on the first of them. files {the job's file name: ours}, where {ours: its path}; out is
    carry's answer, filled in here (list, finds, review)."""
    import tempfile
    import acrcarry as AC
    import effortmerge as EM
    info = registry.get(target)
    ws = W.Workspace(W.data_dir_for(info["path"]), target)
    rows, by = docs(ws), {}
    for theirs, ours in files.items():
        d = of_path(rows, ours)
        if d is not None:
            by.setdefault(d["id"], (d, []))[1].append(theirs)
    J = E.EffortList(listed).load() if E.present(listed) else None
    out["finds"], placed = {"added": 0, "joined": 0}, set()
    every = list(files)
    for i, (d, mine) in enumerate(by.values()):
        s = open_session(ws, (info["path"], target), registry, {}, d["id"])     # its folder, with what it had before
        s.save(); s.flush()
        with tempfile.TemporaryDirectory() as stage:
            terms, listed_too = _job_part(folder_, stage, mine, every, i == 0)
            if i == 0 and os.path.isfile(os.path.join(folder_, "picture_readings.json")):
                import shutil
                shutil.copyfile(os.path.join(folder_, "picture_readings.json"), os.path.join(stage, "picture_readings.json"))
            n = AC.lay_session(stage, s.ws.doc_root, {a: files[a] for a in mine},
                               {files[a]: where[files[a]] for a in mine if files[a] in where}, pics_to=ws.root)
        out["finds"] = {k: out["finds"][k] + n[k] for k in out["finds"]}
        placed |= terms
        if J is not None:
            _give_list(s, J, [t for t in J.order if t in listed_too], source, out, EM)
    if J is not None and by:                      # listed with no find left in any document: with the first
        d = next(iter(by.values()))[0]
        rest = [t for t in J.order if t not in placed]
        _give_list(open_session(ws, (info["path"], target), registry, {}, d["id"]), J, rest, source, out, EM)
    if by:
        set_pick(ws, next(iter(by)))
        _keep_job_nots(ws, info["path"], J, next(iter(by)))
    return out


def _give_list(s, J, terms, source, out, EM):
    if not terms:
        return
    T = E.EffortList(s.effort.path, s.doc["name"]).load()
    n = EM.merge_rows(T, [J.rows[t] for t in terms], f"Acronym Finder: {source}")
    review = n.pop("review")
    out["review"] += review
    out["list"] = {k: out["list"].get(k, 0) + v for k, v in n.items()}
    if n["added"] or n["filled"] or review:
        T.pending = True
        T.save()


def _keep_job_nots(ws, shared, J, doc_id):
    new = [t for t, r in (J.rows if J is not None else {}).items() if r.get("Status") == E.NOT]
    got = nots(ws, shared)
    add = [t for t in new if t not in got]
    if add:
        _keep_nots(ws, dict(got, **{t: [doc_id] for t in add}))


# ------------------------------------------------------------------ the program's lists as one
def export_lists(session, folder_):
    """Export everything: the effort's lists, or in a program each document's own (a document with no list has none)."""
    if getattr(session, "home", None) is None:
        return session.export_effort_lists(folder=folder_) or []
    ws, made = W.Workspace(session.ws.root, session.home[1]), []
    for d in docs(ws):
        s = session if session.doc is not None and session.doc["id"] == d["id"] else \
            open_session(ws, session.home, session.efforts, session.settings, d["id"])
        if s.effort.order:
            made += s.export_effort_lists(folder=folder_) or []
    return made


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
