"""4.177.0 (ER1): the effort's own workbook is the effort's record, read and written live
(claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"; Nicholas's words of 2026-12-11:
"Im envisioning the app as the UI or the skin for the info that lives in Excel").

tick() runs when an effort opens and every few seconds after. It writes the workbook the first time; after that it
reads the workbook when it changed and writes it when the app changed the effort, merging three ways as bookmerge does
for the standards workbooks:
- base: the effort as the app and the workbook last agreed (a small file in the effort's app data folder);
- mine: the effort as the app holds it now (record.json, which is the app's copy of the workbook);
- theirs: the workbook as it is.
A calendar row or a fact only they changed is taken; one only the app changed is kept and written; one changed in
both places keeps the workbook's values and is said; a row goes only when one side removed it and the other left it
as it was. Calendar rows are matched by their hidden ID; a row typed without one is matched by its kind, date and
wording, or is new and gets an ID. With no base nothing is removed.

Held for the proposal manager (Nicholas's card answer, 2026-12-11 11:37 MT): the due date, its time and zone, the
current stage, a stage's planned dates and the proposal manager. The workbook says what is in effect in its own
column, In effect, which only the app fills; a PC takes a held fact from In effect, so a change accepted on one PC
reaches the others. A Value that differs from In effect was typed by a person: it changes nothing, is listed as
waiting with who last saved the workbook, and its cell is left as typed until the proposal manager accepts it
(accept) or keeps what is in effect (keep, which puts the cell back). A change made in the app is the proposal
manager's own act and is never held.

Standard library and openpyxl. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, hashlib, os

import diag
import effortcal as EC
import effortbookfile as F
from effortbookfile import FORMAT, book_path, held  # noqa: F401  (the names other modules use)

KEY = "effort_record_book"                           # in the effort's settings: stamp, sha, waiting, refused, declined
BASE = "effort_record_base.json"
WHAT = "The effort's workbook"
_replace = os.replace
_QUIET = {}                                          # {the effort's data folder: the files' stamps when nothing was to be done}


# ------------------------------------------------------------------ the effort as the workbook holds it
def state_of(rec, shown=None):
    """{"facts": {fact: text}, "order": [fact], "events": [entry]}: the part of the effort the workbook holds. shown:
    {"Customer": text, "Solicitation number": text} from the effort's list (left out when not given)."""
    import branding as BR
    due = rec.data.get("due") or ""
    cur = rec.stage()
    facts = {F.DUE_DATE: due[:10], F.DUE_TIME: due[11:16] if len(due) > 10 else "", F.ZONE: EC._zone(rec.data.get("zone", "")),
             F.PM: BR.identity(rec)["pm"], F.OPP: EC._norm(rec.data.get("opportunity", ""), 200)}
    order = [F.DUE_DATE, F.DUE_TIME, F.ZONE, F.PM, F.OPP]
    for k in F.SHOWN:
        if shown is not None and k in shown:
            facts[k] = EC._norm(shown[k], 200)
            order.append(k)
    facts[F.STAGE] = cur["name"] if cur else ""
    order.append(F.STAGE)
    seen = set()
    for s in rec.stages:
        if s["name"] in seen:
            continue                                     # two stages of one name: the first one's dates are the facts
        seen.add(s["name"])
        for tail, field in ((F.PLAN_START, "planned"), (F.PLAN_END, "planned_end")):
            facts[s["name"] + tail] = (s.get(field) or "")[:10]
            order.append(s["name"] + tail)
    events = [dict({f: str(e.get(f) or "") for f in EC.ENTRY_FIELDS}, id=e["id"]) for e in rec.data.get("events", [])
              if e.get("id") and e.get("date")]
    return {"facts": facts, "order": order, "events": events}


def _sig(e):
    return tuple(str(e.get(f) or "") for f in EC.ENTRY_FIELDS)


def _key(e):
    return EC._ekey(e["kind"], e["date"], e["title"])


def _same(a, b):
    return a is not None and b is not None and a["facts"] == b["facts"] and \
        {e["id"]: _sig(e) for e in a["events"]} == {e["id"]: _sig(e) for e in b["events"]}


# ------------------------------------------------------------------ the merge
def merge(base, mine, theirs, declined=None, stages=()):
    """(merged state, report {"taken", "both"}, waiting [{"fact", "now", "typed"}], the workbook's rows as entries with
    the ids they are known by). base may be None. declined: {fact: the typed value the proposal manager turned down}."""
    declined = declined or {}
    rep, waiting = {"taken": 0, "both": []}, []
    facts = dict(mine["facts"])
    bf = (base or {}).get("facts") if base is not None else None
    for k in mine["order"]:
        t = theirs["facts"].get(k)
        if t is None or F.kind(k, stages) == "shown":
            continue
        m, b = mine["facts"][k], (bf.get(k) if bf is not None else None)
        v = t["value"]
        if F.held(k):
            e = t["effect"]
            if e is not None and e != m:
                if b is None:
                    if e != "":
                        facts[k] = e
                        rep["taken"] += 1
                elif b == m:
                    facts[k] = e
                    rep["taken"] += 1
                elif b != e:
                    facts[k] = e
                    rep["both"].append(f"{F.EFFORT}: {k}")
            if v is not None and v != facts[k] and (e is None or v != e) and declined.get(k) != v:
                waiting.append({"fact": k, "now": facts[k], "typed": v})
        elif v is not None and v != m:
            if b is None:
                if v != "":
                    facts[k] = v
                    rep["taken"] += 1
            elif b == m:
                facts[k] = v
                rep["taken"] += 1
            elif b != v:
                facts[k] = v
                rep["both"].append(f"{F.EFFORT}: {k}")

    M = {e["id"]: e for e in mine["events"]}
    B = {e["id"]: e for e in base["events"]} if base is not None else {}
    has_base = base is not None
    T, seen = [], set()
    for r in theirs["rows"]:
        if r["event"] is None:
            continue
        e = dict(r["event"])
        if not e["id"] or e["id"] in seen:               # typed without an ID, or pasted with another row's
            e["id"] = ""
        else:
            seen.add(e["id"])
        T.append(e)
    kept = set(theirs.get("kept_ids") or ())
    free = [i for i in M if i not in seen and i not in kept]
    for e in T:
        if e["id"] and (e["id"] in M or e["id"] in B):
            continue
        hit = next((i for i in free if _key(M[i]) == _key(e) and (not e["id"] or i not in B)), None)
        if hit is not None:
            free.remove(hit)
            if e["id"]:                                  # the same entry, given its ID on another PC: that ID stands
                M[e["id"]] = dict(M.pop(hit), id=e["id"])
            else:
                e["id"] = hit
        elif not e["id"]:
            e["id"] = F.new_id()
    events, tids = [], set()
    for t in T:
        i = t["id"]
        tids.add(i)
        m, b = M.get(i), B.get(i)
        label = f"{F.CALENDAR}: {t['title']}, {t['date']}"
        if m is None:
            if b is None:
                events.append(t)
                rep["taken"] += 1
            elif _sig(b) != _sig(t):                     # removed in the app, changed in the workbook: kept, and said
                events.append(t)
                rep["both"].append(label)
        elif _sig(m) == _sig(t):
            events.append(m)
        elif b is not None and _sig(b) == _sig(m):
            events.append(t)
            rep["taken"] += 1
        elif b is not None and _sig(b) == _sig(t):
            events.append(m)
        else:
            events.append(t)
            rep["both"].append(label)
    for i, m in M.items():
        if i in tids:
            continue
        b = B.get(i)
        if i in kept or b is None or not has_base:
            events.append(m)                             # its row cannot be used now, or the app added it
        elif _sig(b) != _sig(m):
            events.append(m)                             # taken out of the workbook, changed in the app: kept, and said
            rep["both"].append(f"{F.CALENDAR}: {m['title']}, {m['date']}")
        else:
            rep["taken"] += 1                            # taken out of the workbook, untouched here: it goes
    return {"facts": facts, "order": list(mine["order"]), "events": events}, rep, waiting, T


# ------------------------------------------------------------------ into the record
def apply(rec, mine, merged, who=None, source="", reason=""):
    """What the merge changed, written into the effort's record with one line on its timeline. Returns the changes in
    words ([] when there were none). Raises effortrec.GateClosed when a stage's hard gate holds the move."""
    import branding as BR
    import effortrec as R
    import tzones as TZ
    mf, nf = mine["facts"], merged["facts"]
    said = []
    stage = nf.get(F.STAGE)
    if stage and stage != mf.get(F.STAGE):               # first: a held gate stops everything before anything is saved
        s = next((s for s in rec.stages if s["name"] == stage), None)
        if s is not None and rec.move_to(s["id"], who=who, reason=reason):
            said.append(f"moved to {stage}")
    if any(nf[k] != mf[k] for k in (F.DUE_DATE, F.DUE_TIME, F.ZONE)):
        iso = nf[F.DUE_DATE] + ("T" + nf[F.DUE_TIME] if nf[F.DUE_DATE] and nf[F.DUE_TIME] else "")
        zone = nf[F.ZONE]
        rec.data["due"], rec.data["zone"] = iso, zone
        rec.data["zone_key"] = zone if TZ.valid(zone) else TZ.guess(zone)
        said.append("Due date set to " + R.due_text(iso, zone) if iso else "Due date cleared")
    if nf[F.PM] != mf[F.PM]:
        ident = dict(rec.data.get("identity") or {})
        ident["pm"] = nf[F.PM]
        rec.data["identity"] = ident
        said.append(f"proposal manager {BR.identity(rec)['pm'] or '(none)'}")
    if nf[F.OPP] != mf[F.OPP]:
        rec.data["opportunity"] = nf[F.OPP]
        said.append(f"opportunity number {nf[F.OPP] or '(none)'}")
    done = set()
    for s in rec.stages:
        if s["name"] in done:
            continue
        done.add(s["name"])
        for tail, field, word in ((F.PLAN_START, "planned", "starts"), (F.PLAN_END, "planned_end", "ends")):
            k = s["name"] + tail
            if k in nf and nf[k] != mf.get(k):
                s[field] = nf[k]
                said.append(f"{s['name']} {word} {nf[k] or '(no date)'}")
    old = {e["id"]: e for e in rec.data.get("events", [])}
    was = {e["id"]: _sig(e) for e in mine["events"]}
    now = {e["id"]: _sig(e) for e in merged["events"]}
    if was != now:
        add = len([i for i in now if i not in was])
        gone = len([i for i in was if i not in now])
        chg = len([i for i in now if i in was and now[i] != was[i]])
        out = []
        for e in merged["events"]:
            d = dict(old.get(e["id"]) or {"source": "workbook"})
            d.update({f: e.get(f, "") for f in EC.ENTRY_FIELDS}, id=e["id"])
            out.append(d)
        skipped = [e for e in rec.data.get("events", []) if e.get("id") not in was]   # entries the workbook never holds
        rec.data["events"] = sorted(out + skipped, key=lambda x: (x.get("date", ""), x.get("start", "")))
        said.append("calendar: " + ", ".join(f"{n} {w}" for n, w in ((add, "added"), (chg, "changed"), (gone, "removed")) if n))
    if said:
        rec.log("effort", (source or "Read from the effort's workbook") + ": " + "; ".join(said), who=who)
        rec.save()
    return said


# ------------------------------------------------------------------ what the app remembers about the workbook
def _stamp(p):
    try:
        st = os.stat(p)
        return [st.st_mtime_ns, st.st_size]
    except OSError:
        return None


def _sha(p):
    h = hashlib.sha256()
    try:
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
    except OSError:
        return ""
    return h.hexdigest()


def _base(ws):
    import workspace as W
    d = W.read_json(ws.p(BASE), None)
    return d if isinstance(d, dict) and isinstance(d.get("facts"), dict) and isinstance(d.get("events"), list) else None


def _keep_base(ws, state):
    import workspace as W
    try:
        W.write_json(ws.p(BASE), {"format": 1, "facts": state["facts"], "events": state["events"]})
    except OSError:
        diag.swallowed()


def waiting(ws):
    """What was typed in Excel and waits for the proposal manager: [{"fact", "now", "typed", "by", "since"}]."""
    return list((ws.get(KEY) or {}).get("waiting") or []) if ws is not None else []


def refused(ws):
    """The cells the last reading could not use (the shape bookguard lists)."""
    return list((ws.get(KEY) or {}).get("refused") or []) if ws is not None else []


def waiting_line(w):
    """One waiting change, in words."""
    typed = w["typed"] or "(cleared)"
    by = f", last saved by {w['by']}" if w.get("by") else ""
    return f"{w['fact']} ({typed}{by})"


def _wants(theirs, merged, wait, declined, T, stages):
    """True when the workbook is not as the app would write it."""
    if declined or not theirs.get("has_effort") or not theirs.get("has_calendar") or not theirs.get("has_allowed") \
            or theirs.get("kind") != F.KIND or theirs.get("format") != FORMAT:
        return True
    held_back = {w["fact"]: w["typed"] for w in wait}
    for k in merged["order"]:
        t = theirs["facts"].get(k)
        truth = merged["facts"][k]
        if t is None:
            return True
        if F.kind(k, stages) == "shown":
            if t["value"] != truth:
                return True
            continue
        if t["value"] is not None and t["value"] != held_back.get(k, truth):
            return True
        if t["effect"] != truth:
            return True
    rows = [r for r in theirs["rows"] if r["event"] is not None]
    if any(r["id"] != e["id"] for r, e in zip(rows, T)):
        return True                                      # a row with no ID of its own yet
    kept = set(theirs.get("kept_ids") or ())
    return {e["id"]: _sig(e) for e in T} != {e["id"]: _sig(e) for e in merged["events"] if e["id"] not in kept}


def _write(ws, st, p, state, name, stages, wait, said):
    seen = _stamp(p)
    try:
        F.write(p, state, name, stages, typed={w["fact"] for w in wait},
                made_by=("Stationkeeper " + str(getattr(diag, "VERSION", "") or "")).strip(),
                replace=lambda a, b: _replace(a, b))
    except PermissionError:
        if not st.get("told_open"):
            said.append(f"{WHAT} is open in Excel: your changes are written when it closes.")
        st.update(rewrite=True, told_open=True)
        ws.set(KEY, st)
        return "waiting"
    except Exception:  # noqa: BLE001  never a half-written workbook: the temporary file is the only thing touched
        diag.swallowed()
        st["rewrite"] = True
        ws.set(KEY, st)
        return "unread"
    st.update(stamp=_stamp(p), sha=_sha(p), rewrite=False, told_open=False, declined={}, unread=None)
    ws.set(KEY, st)
    _keep_base(ws, state)
    if seen is None:
        diag.activity("effort_record_book_made")
    else:
        diag.activity("effort_record_book_written")
    return "written"


# ------------------------------------------------------------------ the tick
def tick(ws, effort_path, effort_name, who=None, shown=None, force=False):
    """Bring the workbook and the effort's record together. Returns None when nothing was to be done, else
    {"state": "written" | "read" | "waiting" (Excel has it open) | "unread", "said": [lines for the person],
    "changed": what changed in the effort, "waiting": [...], "refused": [...]}."""
    import effortrec as R
    import bookguard as BG
    import bookmerge as BM
    if ws is None or not effort_path:
        return None
    p = book_path(effort_path, effort_name)
    quiet = (str(_stamp(p)), str(_stamp(os.path.join(ws.root, "record.json"))), repr(sorted(shown.items())) if shown else "")
    if not force and _QUIET.get(ws.root) == quiet:
        return None                                      # neither file changed since a tick that found nothing to do
    st = dict(ws.get(KEY) or {})
    rec = R.Record(ws.root)
    stages = [s["name"] for s in rec.stages]
    mine = state_of(rec, shown)
    said = []
    if not os.path.isfile(p):
        st.update(waiting=[], refused=[])
        state = _write(ws, st, p, mine, effort_name, stages, [], said)
        return {"state": state, "said": said, "changed": [], "waiting": [], "refused": []}
    base = _base(ws)
    now = _stamp(p)
    sha = None
    moved = now != st.get("stamp")
    if moved:
        sha = _sha(p)
        moved = sha != st.get("sha")
    dirty = not _same(base, mine) or bool(st.get("declined")) or bool(st.get("rewrite"))
    if not moved and not dirty and not force:
        if now != st.get("stamp"):
            st["stamp"] = now
            ws.set(KEY, st)
        if os.path.isfile(os.path.join(ws.root, "record.json")):
            _QUIET.clear()
            _QUIET[ws.root] = quiet
        return None
    theirs = F.read(p, stages)
    if theirs["problems"]:
        if st.get("unread") != now:
            said += [f"{WHAT} could not be used, so it is not written over and your changes wait: {x}" for x in theirs["problems"]]
            st["unread"] = now
            ws.set(KEY, st)
        return {"state": "unread", "said": said, "changed": [], "waiting": waiting(ws), "refused": refused(ws)}
    merged, rep, wait, T = merge(base, mine, theirs, st.get("declined"), stages)
    by = theirs.get("saved_by") or ""
    try:
        changed = apply(rec, mine, merged, who=who, source="Read from the effort's workbook" + (f" (last saved by {by})" if by else ""),
                        reason="Moved in the effort's workbook, on another PC")
    except Exception:  # noqa: BLE001  the record is as it was; the workbook is not written over
        diag.swallowed()
        if st.get("unkept") != now:                      # said once for each saving of the workbook, not at every tick
            said.append(f"{WHAT} was read, and what it holds could not be kept. Nothing was changed.")
            st["unkept"] = now
            ws.set(KEY, st)
        return {"state": "unread", "said": said, "changed": [], "waiting": waiting(ws), "refused": refused(ws)}
    was = {(w["fact"], w["typed"]): w for w in st.get("waiting") or []}
    stamp = datetime.datetime.now().isoformat(timespec="minutes")
    for w in wait:
        o = was.get((w["fact"], w["typed"])) or {}
        w["by"], w["since"] = o.get("by", by), o.get("since", stamp)
    fresh = [w for w in wait if (w["fact"], w["typed"]) not in was]
    new_refused = [r for r in theirs["refused"] if r not in (st.get("refused") or [])]
    st.update(waiting=wait, refused=theirs["refused"], stamp=now, sha=sha or _sha(p), unread=None)
    ws.set(KEY, st)
    agreed = {"facts": {}, "events": T}                  # the effort as the workbook itself says it, for the next merge
    for k in merged["order"]:
        t = theirs["facts"].get(k)
        v = None if t is None else (t["effect"] if F.held(k) else t["value"])
        agreed["facts"][k] = merged["facts"][k] if v is None or F.kind(k, stages) == "shown" else v
    _keep_base(ws, agreed)
    if changed:
        said.append(f"Read from the effort's workbook: {'; '.join(changed)}.")
    said += BM.said(WHAT, {"taken": 0, "both": rep["both"]})
    if fresh:
        said.append("Typed in the effort's workbook and waiting for the proposal manager: "
                    + "; ".join(waiting_line(w) for w in fresh[:3]) + (f" and {len(fresh) - 3} more" if len(fresh) > 3 else "") + ".")
    if new_refused:
        said += BG.said(theirs["refused"], WHAT)
    state = "read"
    if _wants(theirs, merged, wait, st.get("declined"), T, stages):
        if _stamp(p) != now:
            state = "waiting"                            # it changed again while it was read: the next tick reads it
        else:
            state = _write(ws, st, p, merged, effort_name, stages, wait, said)
    diag.activity("effort_record_book_read", rows=rep["taken"], warnings=len(rep["both"]), items=len(wait),
                  errors=len(theirs["refused"]))
    return {"state": state, "said": said, "changed": changed, "waiting": wait, "refused": theirs["refused"]}


# ------------------------------------------------------------------ the proposal manager's answer
def _one(ws, fact):
    return next((w for w in waiting(ws) if w["fact"] == fact), None)


def accept(ws, effort_path, effort_name, fact, who=None):
    """The proposal manager accepts what was typed: the effort takes it and In effect follows. True, or the reason
    it could not be done (a stage whose hard gate holds the move)."""
    import effortrec as R
    w = _one(ws, fact)
    if w is None:
        return "Nothing is waiting for that."
    rec = R.Record(ws.root)
    mine = state_of(rec)
    merged = {"facts": dict(mine["facts"], **{fact: w["typed"]}), "order": mine["order"], "events": mine["events"]}
    by = f" by {w['by']}" if w.get("by") else ""
    try:
        apply(rec, mine, merged, who=who, source=f"Typed in the effort's workbook{by}, accepted")
    except R.GateClosed as e:
        return str(e) + " Move the stage on the Effort Record page to give the reason."
    st = dict(ws.get(KEY) or {})
    st["waiting"] = [x for x in st.get("waiting") or [] if x["fact"] != fact]
    st["rewrite"] = True
    ws.set(KEY, st)
    diag.activity("effort_record_book_accepted")
    tick(ws, effort_path, effort_name, who=who, force=True)
    return True


def keep(ws, effort_path, effort_name, fact, who=None):
    """The proposal manager keeps what is in effect: the typed cell is put back to it."""
    import effortrec as R
    w = _one(ws, fact)
    if w is None:
        return "Nothing is waiting for that."
    st = dict(ws.get(KEY) or {})
    st["declined"] = dict(st.get("declined") or {}, **{fact: w["typed"]})
    st["waiting"] = [x for x in st.get("waiting") or [] if x["fact"] != fact]
    ws.set(KEY, st)
    by = f" by {w['by']}" if w.get("by") else ""
    R.Record(ws.root).log("effort", f"Typed in the effort's workbook{by}, not accepted: {fact} stays {w['now'] or '(not set)'}",
                          who=who, save=True)
    diag.activity("effort_record_book_kept")
    tick(ws, effort_path, effort_name, who=who, force=True)
    return True
