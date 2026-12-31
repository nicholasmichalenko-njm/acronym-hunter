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
import effortbooktabs as TB
import effortbookacr as BA
import effortbookov as OV
import effortbookhold as EH
from effortbookfile import FORMAT, book_path, held  # noqa: F401  (the names other modules use)

KEY = "effort_record_book"                           # in the effort's settings: stamp, sha, waiting, refused, declined
BASE = "effort_record_base.json"
WHAT = "The effort's workbook"
README_SAYS = 5                                      # 2: the Read me names the tabs of 4.182.0 (added once to an older one); 3: and of 4.183.0; 4: and of 4.187.0; 5: a row deleted waits (4.187.2)
TABS = TB.TABS + BA.TABS + OV.TABS                   # 4.183.0 (ER3): and the Acronyms and Decisions tabs; 4.187.0 (ER6): Overview's
KEYS = TB.KEYS + BA.KEYS + OV.KEYS
_replace = os.replace
_QUIET = {}                                          # {the effort's data folder: the files' stamps when nothing was to be done}


# ------------------------------------------------------------------ the effort as the workbook holds it
def state_of(rec, shown=None, acr=None):
    """{"facts": {fact: text}, "order": [fact], "events": [entry]}: the part of the effort the workbook holds. shown:
    {"Customer": text, "Solicitation number": text} from the effort's list (left out when not given). acr: what
    effortbookacr.source gave; the Acronyms and Decisions rows are left out without it."""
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
    out = {"facts": facts, "order": order, "events": events}
    ctx = _ctx(rec, acr=acr)
    for tab in TB.TABS + OV.TABS:                         # 4.182.0 (ER2): tasks, meetings, topics, notes; 4.187.0 (ER6): Overview's
        out[tab.key] = tab.items(rec, ctx)
    if acr is not None and acr.get("list") is not None:   # 4.183.0 (ER3): the effort's acronyms and the decisions on a place
        out["acr"] = acr
        for tab in BA.TABS:
            out[tab.key] = tab.items(rec, ctx)
    return EH.strip(rec, out)                            # 4.187.2 (OV4): a row held is not the workbook's


def _ctx(rec, by="", acr=None):
    return dict(TB.context([(s["id"], s["name"]) for s in rec.stages], by=by), acr=acr)


def _sig(e):
    return tuple(str(e.get(f) or "") for f in EC.ENTRY_FIELDS)


def _key(e):
    return EC._ekey(e["kind"], e["date"], e["title"])


def _same(a, b):
    return a is not None and b is not None and a["facts"] == b["facts"] and \
        {e["id"]: _sig(e) for e in a["events"]} == {e["id"]: _sig(e) for e in b["events"]} and \
        all((b.get(t.key) is None and t in BA.TABS) or (a.get(t.key) is not None and b.get(t.key) is not None
            and {x["id"]: t.full(x) for x in a[t.key]} == {x["id"]: t.full(x) for x in b[t.key]}) for t in TABS)


# ------------------------------------------------------------------ the merge
def merge(base, mine, theirs, declined=None, stages=(), read_shown=False):
    """(merged state, report {"taken", "both"}, waiting [{"fact", "now", "typed"}], the workbook's rows as entries with
    the ids they are known by). base may be None. declined: {fact: the typed value the proposal manager turned down}.
    read_shown (4.187.0, ER6): Customer and Solicitation number are read as other facts are (they go into the effort's
    list); without it they are shown only, as before."""
    declined = declined or {}
    rep, waiting = {"taken": 0, "both": []}, []
    facts = dict(mine["facts"])
    bf = (base or {}).get("facts") if base is not None else None
    for k in mine["order"]:
        t = theirs["facts"].get(k)
        if t is None or (F.kind(k, stages) == "shown" and not read_shown):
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

    usable = [dict(r["event"]) for r in theirs["rows"] if r["event"] is not None]
    events, T_ = _rows(mine["events"], base["events"] if base is not None else None, usable, theirs.get("kept_ids"),
                       _sig, _key, lambda e: f"{F.CALENDAR}: {e['title']}, {e['date']}", rep)
    out = {"facts": facts, "order": list(mine["order"]), "events": events}
    if mine.get("acr") is not None:
        out["acr"] = mine["acr"]
    for tab in TABS:                                      # 4.182.0 (ER2): the other tabs, a row at a time, the same way
        got = (theirs.get("tabs") or {}).get(tab.key)
        if mine.get(tab.key) is None:
            continue
        if not got or not got["has"]:                    # the workbook has no such tab yet: nothing is said about its rows
            out[tab.key] = list(mine[tab.key])
            continue
        if tab.key == "topics":
            known = {x["id"]: x["meeting"] for x in mine["topics"]}
            lost = {"refused": theirs["refused"], "kept_ids": got["kept_ids"]}
            for r, typed in TB.place_topics(got["rows"], out["meetings"] if "meetings" in out else [], known):
                TB.refuse(lost, tab, r["row"], r["id"], r["raw"], [("Meeting", typed, "a meeting on the Meetings tab: its title, "
                                                                   "or its date and title")])
        b = (base or {}).get(tab.key) if base is not None else None
        out[tab.key], got["T"] = _rows(mine[tab.key], b, [dict(r["item"]) for r in got["rows"] if r["item"] is not None],
                                       got["kept_ids"], tab.sig, tab.match, lambda x, tab=tab: f"{tab.name}: {tab.label(x)}", rep)
    return out, rep, waiting, T_


def _rows(mine, base, theirs, kept, sig, key, label, rep):
    """One tab's rows, three ways. mine and base: the app's rows now and as last agreed (base None when there is no
    agreed reading: nothing is removed then); theirs: the workbook's usable rows, each with the ID typed beside it
    ("" for none). Returns (the merged rows, the workbook's rows with the ids they are now known by)."""
    M = {e["id"]: e for e in mine}
    B = {e["id"]: e for e in base} if base is not None else {}
    has_base = base is not None
    T_, seen = [], set()
    for e in theirs:
        if not e["id"] or e["id"] in seen:               # typed without an ID, or pasted with another row's
            e["id"] = ""
        else:
            seen.add(e["id"])
        T_.append(e)
    kept = set(kept or ())
    free = [i for i in M if i not in seen and i not in kept]
    for e in T_:
        if e["id"] and (e["id"] in M or e["id"] in B):
            continue
        hit = next((i for i in free if key(M[i]) == key(e) and (not e["id"] or i not in B)), None)
        if hit is not None:
            free.remove(hit)
            if e["id"]:                                  # the same entry, given its ID on another PC: that ID stands
                M[e["id"]] = dict(M.pop(hit), id=e["id"])
            else:
                e["id"] = hit
        elif not e["id"]:
            e["id"] = F.new_id()
    out, tids = [], set()
    for t in T_:
        i = t["id"]
        tids.add(i)
        m, b = M.get(i), B.get(i)
        if m is None:
            if b is None:
                out.append(t)
                rep["taken"] += 1
            elif sig(b) != sig(t):                       # removed in the app, changed in the workbook: kept, and said
                out.append(t)
                rep["both"].append(label(t))
        elif sig(m) == sig(t):
            out.append(m)
        elif b is not None and sig(b) == sig(m):
            out.append(t)
            rep["taken"] += 1
        elif b is not None and sig(b) == sig(t):
            out.append(m)
        else:
            out.append(t)
            rep["both"].append(label(t))
    for i, m in M.items():
        if i in tids:
            continue
        b = B.get(i)
        if i in kept or b is None or not has_base:
            out.append(m)                                # its row cannot be used now, or the app added it
        elif sig(b) != sig(m):
            out.append(m)                                # taken out of the workbook, changed in the app: kept, and said
            rep["both"].append(label(m))
        else:
            rep["taken"] += 1                            # taken out of the workbook, untouched here: it goes
    return out, T_


# ------------------------------------------------------------------ into the record
def apply(rec, mine, merged, who=None, source="", reason="", by="", put_shown=None):
    """What the merge changed, written into the effort's record with one line on its timeline. Returns the changes in
    words ([] when there were none). Raises effortrec.GateClosed when a stage's hard gate holds the move.
    put_shown({fact: value}) (4.187.0, ER6) puts a changed Customer or Solicitation number into the effort's list; it
    raises when the list cannot be saved, before anything else is changed."""
    import branding as BR
    import effortrec as R
    import tzones as TZ
    mf, nf = mine["facts"], merged["facts"]
    said = []
    vals = {k: nf[k] for k in F.SHOWN if k in nf and k in mf and nf[k] != mf[k]}
    num = {F.OPP: nf[F.OPP]} if nf[F.OPP] != mf[F.OPP] else {}      # 4.378.0 (D103): the A number is the same number
    if (vals or num) and put_shown is not None:          # first: a list that cannot be saved stops everything
        put_shown(dict(vals, **num))
        store = rec.data.setdefault("customer_facts", {})
        for k, v in vals.items():
            store[k] = {"value": v, "how": "typed" if v else "", "by": by or who or "", "on": datetime.date.today().isoformat(), "source": {}}
            said.append(f"{k.lower()} {v or '(none)'}")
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
    acr = mine.get("acr")
    BA._LIST.clear()                                     # the list may change from here: it is read again at the next tick
    ctx = _ctx(rec, by, acr)
    for tab in TABS:                                      # 4.182.0 (ER2); meetings before their topics
        if mine.get(tab.key) is not None and merged.get(tab.key) is not None:
            said += tab.into(rec, mine[tab.key], merged[tab.key], who, ctx)
    if acr is not None and acr.get("dirty"):             # 4.183.0 (ER3): the app's copy of the list, before the record says so
        acr["list"].save()
        acr["dirty"] = False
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
    if not (isinstance(d, dict) and isinstance(d.get("facts"), dict) and isinstance(d.get("events"), list)):
        return None
    for k in KEYS:                                        # a base kept before 4.182.0 holds no such rows: nothing is removed
        if not isinstance(d.get(k), list):
            d[k] = None
    return d


def _keep_base(ws, state):
    import workspace as W
    was = {} if all(state.get(k) is not None for k in KEYS) else (_base(ws) or {})   # a tab that waited keeps its base
    rows = {k: (state[k] if state.get(k) is not None else was.get(k)) for k in KEYS}
    try:
        W.write_json(ws.p(BASE), dict({"format": 1, "facts": state["facts"], "events": state["events"]},
                                      **{k: v for k, v in rows.items() if v is not None}))
    except OSError:
        diag.swallowed()


def waiting(ws):
    """What was typed in Excel and waits for the proposal manager: [{"fact", "now", "typed", "by", "since"}]."""
    return list((ws.get(KEY) or {}).get("waiting") or []) if ws is not None else []


def refused(ws):
    """The cells the last reading could not use (the shape bookguard lists)."""
    return list((ws.get(KEY) or {}).get("refused") or []) if ws is not None else []


def waiting_names(ws, most=3):
    """OP2 (4.261.0): what waits for the proposal manager, named: "Proposal due, Current stage and 11 more" ('' when
    nothing waits)."""
    names = list(dict.fromkeys(w["fact"] for w in waiting(ws)))
    if not names:
        return ""
    if len(names) <= most:
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return ", ".join(names[:most]) + f" and {len(names) - most} more"


def held_by_excel(ws):
    """OP3 (4.261.0): True while the app has changes for the workbook and Excel holds it open, so nothing can be written
    (the last try was refused; it is tried again at each tick and this goes False once it is written)."""
    return bool((ws.get(KEY) or {}).get("told_open")) if ws is not None else False


OPEN_WORDS = f"{WHAT} is open in Excel: your changes are written when it closes."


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
    if {e["id"]: _sig(e) for e in T} != {e["id"]: _sig(e) for e in merged["events"] if e["id"] not in kept}:
        return True
    for tab in TABS:
        got = (theirs.get("tabs") or {}).get(tab.key) or {}
        if merged.get(tab.key) is None:
            continue
        if not got.get("has"):
            return True
        rows = [r for r in got["rows"] if r["item"] is not None]
        if any(r["id"] != x["id"] for r, x in zip(rows, got.get("T") or ())):
            return True
        if {x["id"]: tab.full(x) for x in got.get("T") or ()} != \
                {x["id"]: tab.full(x) for x in merged[tab.key] if x["id"] not in got["kept_ids"]}:
            return True
    return False


def _write(ws, st, p, state, name, stages, wait, said, cust=None):
    seen = _stamp(p)
    try:
        F.write(p, state, name, stages, typed={w["fact"] for w in wait},
                made_by=("Stationkeeper " + str(getattr(diag, "VERSION", "") or "")).strip(),
                replace=lambda a, b: _replace(a, b), readme_more=st.get("readme") != README_SAYS, customer=cust)
    except PermissionError:
        if not st.get("told_open"):
            said.append(OPEN_WORDS)
        st.update(rewrite=True, told_open=True)
        ws.set(KEY, st)
        return "waiting"
    except Exception:  # noqa: BLE001  never a half-written workbook: the temporary file is the only thing touched
        diag.swallowed()
        st["rewrite"] = True
        ws.set(KEY, st)
        return "unread"
    st.update(stamp=_stamp(p), sha=_sha(p), rewrite=False, told_open=False, declined={}, unread=None, readme=README_SAYS)
    if cust is not None:                                 # the customer's tabs now in the workbook; nothing more to take out
        st["cust_seen"] = sorted(set(st.get("cust_seen") or []) | {x["tab"] for x in cust["write"]})
        st["cust_drop"] = []
    ws.set(KEY, st)
    _keep_base(ws, state)
    if seen is None:
        diag.activity("effort_record_book_made")
    else:
        diag.activity("effort_record_book_written")
    return "written"


# ------------------------------------------------------------------ the tick
def tick(ws, effort_path, effort_name, who=None, shown=None, force=False, put_shown=None):
    """Bring the workbook and the effort's record together. put_shown (4.187.0, ER6): how a Customer or Solicitation
    number typed on the Effort tab goes into the effort's list (without it they are shown only). Returns None when nothing was to be done, else
    {"state": "written" | "read" | "waiting" (Excel has it open) | "unread", "said": [lines for the person],
    "changed": what changed in the effort, "waiting": [...], "refused": [...]}."""
    import effortrec as R
    import bookguard as BG
    import bookmerge as BM
    if ws is None or not effort_path:
        return None
    p = book_path(effort_path, effort_name)
    quiet = (str(_stamp(p)), str(_stamp(os.path.join(ws.root, "record.json"))), repr(sorted(shown.items())) if shown else "",
             BA.stamps(ws, effort_path))
    if not force and _QUIET.get(ws.root) == quiet:
        return None                                      # neither file changed since a tick that found nothing to do
    st = dict(ws.get(KEY) or {})
    rec = R.Record(ws.root)
    stages = [s["name"] for s in rec.stages]
    acr = BA.source(ws, effort_path, st)                 # 4.183.0 (ER3): an older Effort List is carried over here, once
    mine = state_of(rec, shown, acr)
    said = list(acr["said"])
    if not os.path.isfile(p):
        st.update(waiting=[], refused=[])
        lists, moved_, _s, cust = BA.customer(ws, st, None)
        if moved_:
            ws.set("client_lists", lists)
        state = _write(ws, st, p, mine, effort_name, stages, [], said, cust)
        return {"state": state, "said": said, "changed": [], "waiting": [], "refused": [], "lists": False}
    base = _base(ws)
    now = _stamp(p)
    sha = None
    moved = now != st.get("stamp")
    if moved:
        sha = _sha(p)
        moved = sha != st.get("sha")
    dirty = not _same(base, mine) or bool(st.get("declined")) or bool(st.get("rewrite")) \
        or any(not x.get("tab") for x in ws.get("client_lists", []) or [])
    if said:
        ws.set(KEY, st)                                  # what was said once is not said again
    if not moved and not dirty and not force:
        if now != st.get("stamp"):
            st["stamp"] = now
            ws.set(KEY, st)
        if os.path.isfile(os.path.join(ws.root, "record.json")):
            _QUIET.clear()
            _QUIET[ws.root] = quiet
        return {"state": "read", "said": said, "changed": [], "waiting": waiting(ws), "refused": refused(ws), "lists": False} if said else None
    theirs = F.read(p, stages)
    if theirs["problems"]:
        if st.get("unread") != now:
            said += [f"{WHAT} could not be used, so it is not written over and your changes wait: {x}" for x in theirs["problems"]]
            st["unread"] = now
            ws.set(KEY, st)
        return {"state": "unread", "said": said, "changed": [], "waiting": waiting(ws), "refused": refused(ws)}
    merged, rep, wait, T = merge(base, mine, theirs, st.get("declined"), stages, read_shown=put_shown is not None and shown is not None)
    by = theirs.get("saved_by") or ""
    lists, lists_changed, cust_said, cust = BA.customer(ws, st, theirs.get("customer"))
    try:
        back = EH.release(rec, merged)                   # a held row typed back in Excel with its ID is the effort's own again
        if back:
            mine = state_of(rec, shown, acr)
        on_hold = EH.hold(rec, mine, merged, TABS, by=by)    # 4.187.2 (OV4): rows deleted in Excel wait for the PM
        if on_hold:
            EH.strip(rec, mine), EH.strip(rec, merged)
        changed = apply(rec, mine, merged, who=who, source="Read from the effort's workbook" + (f" (last saved by {by})" if by else ""),
                        reason="Moved in the effort's workbook, on another PC", by=by, put_shown=put_shown)
        if on_hold or back:
            on_hold += [f"{back} row{'s' if back != 1 else ''} deleted earlier typed back, no longer held"] if back else []
            rec.log("effort", "Read from the effort's workbook" + (f" (last saved by {by})" if by else "") + ": " + "; ".join(on_hold), who=who)
            rec.save()
            changed = changed + on_hold
        if changed:                                      # what the record now holds is what is written (an ID, a time filled in)
            now_ = state_of(rec, shown, acr)
            merged.update({k: now_[k] for k in ("events",) + KEYS if k in now_})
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
    st.update(waiting=wait, refused=theirs["refused"], stamp=now, sha=sha or _sha(p), unread=None,
              cust_seen=sorted(theirs.get("customer") or {}), cust_drop=list(cust["drop"]))
    ws.set(KEY, st)
    if lists_changed:
        ws.set("client_lists", lists)
        said += cust_said
    agreed = {"facts": {}, "events": T}                  # the effort as the workbook itself says it, for the next merge
    for tab in TABS:
        got = theirs["tabs"][tab.key]
        agreed[tab.key] = got["T"] if got["has"] and "T" in got else (base or {}).get(tab.key)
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
    if _wants(theirs, merged, wait, st.get("declined"), T, stages) or cust["write"] or cust["drop"]:
        if _stamp(p) != now:
            state = "waiting"                            # it changed again while it was read: the next tick reads it
        else:
            state = _write(ws, st, p, merged, effort_name, stages, wait, said, cust)
    diag.activity("effort_record_book_read", rows=rep["taken"], warnings=len(rep["both"]), items=len(wait),
                  errors=len(theirs["refused"]))
    return {"state": state, "said": said, "changed": changed, "waiting": wait, "refused": theirs["refused"], "lists": lists_changed}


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
