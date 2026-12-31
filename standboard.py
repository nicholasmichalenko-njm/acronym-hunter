"""Where things stand (4.302.0, BD-C; claude/stationkeeper-where-things-stand-direction.md): every job of the effort with its state,
its count and where its button goes, by job and by document, from the same record the line in each tool reads (donelist.py),
so the two cannot disagree. It takes the place of the next step and the six steps. Nothing here locks anything (call d).

board(ws, effort_path, M, L, reqs) -> {"jobs": [row], "docs": [row]}; a job with nothing to do on this effort has no row
    row {"key", "name", "says", "state", "part" (0 to 1), "go": {"page", "doc", "path"}, "pages", "over", "kids": [row], "level"}
    a kid's key is "job|document" in both views, so the place a person stopped is found in either
percent(row): the row's bar and its number (4.325.0)
last_says(last, label, what): "Draft 1 was 100%. Draft 2 is not checked yet", a new draft's row until its tool is run (4.329.0)
next_key(board, stop, may) -> the key the one orange button is on, or ""
worked(ws, who, place), stopped(ws, who): what each person worked on last {"job", "doc", "at", "file", "page", "term"}
put(board, status, doc): one job's new status, on both views (the line in a tool was read again)
Rules only (No AI); no Qt; nothing leaves the PC."""
import datetime

import donelist as DL

PAGE = {"documents": "library", "shred": "assign", "matrix": "matrix", "setup": "setups", "acronyms": "acronyms", "techedit": "techedit",
        "formatting": "audit", "graphics": "graphicsreview", "redline": "redline", "submit": "deliverables"}
ENTRY = {"library": ("documents",), "assign": ("shred", "matrix", "setup"), "acronyms": ("acronyms",), "techedit": ("techedit",),
         "graphicsreview": ("graphics",), "drafts": ("formatting",), "redline": ("redline",), "deliverables": ("submit",)}   # the menu's entries
LINE_PAGE = {("documents", "changes"): "compare", ("shred", "questions"): "custqa", ("acronyms", "meaning"): "acrlist", ("acronyms", "exported"): "acrlist",
             ("acronyms", "firstuse"): "draftacr", ("submit", "check"): "finalcheck"}   # 4.313.0 (G11): a line done on a page of its own
BUTTON = {DL.NOT_STARTED: "Start", DL.IN_PROGRESS: "Continue", DL.LOOK_AGAIN: "Look Again", DL.WAITING: "Open", DL.COMPLETE: "Open"}
WHOLE, WHOLE_NAME = "effort", "The whole effort"
NO_DRAFT = "No draft yet"
STOP = "stopped_at"                                       # workspace key: {person: where they worked last}


def _row(key, name, state, says, part, page, level="job", **more):
    return {"key": key, "name": name, "says": says, "state": state, "part": part, "go": {"page": page, "doc": "", "path": ""},
            "pages": "", "over": False, "kids": [], "level": level, "button": BUTTON[state], **more}


def _next(s):
    """The first line not done: what to do next on the job."""
    return next((x for x in s["lines"] if x["counts"] and not x["done"] and not x["wait"]), None)


def _left(s):
    x = _next(s)
    if x is None or s["state"] == DL.NOT_STARTED:
        return ""
    tail = f" ({x['detail']})" if x.get("detail") and not x["eye"] else ""
    return f" Next: {x['words']}{tail}."


def says_of(s):
    return f"{s['done']} of {s['of']} done{s.get('answered', '')}." + _left(s)


def percent(r):
    """0 to 100. Work counted is never 0 (begun with nothing finished yet is), and only Complete is 100: with every piece decided and a tick still owed it says 99."""
    if r["state"] == DL.COMPLETE:
        return 100
    if r["state"] == DL.NOT_STARTED or not r["part"]:
        return 0
    return min(99, max(1, round(100 * r["part"])))


def last_says(last, label, what="checked"):
    return f"{last['label']} was {percent(last)}%. {label or 'This draft'} is not {what} yet"


def job_row(s, key=None, name=None, level="job"):
    last = dict(s["last"], now=s["label"]) if s.get("last") else None
    says = last_says(last, s["label"]) if last else says_of(s)
    if s.get("word"):                                                     # 4.341.0 (TW-3): before what is next, or a long line hides it
        done, sep, then = says.partition(" Next: ")
        says = f"{done}{'' if done.endswith(('.', '!', '?')) else '.'} {s['word']}{sep}{then}"
    row = _row(key or s["job"], name or s["name"], s["state"], says, s["part"], PAGE[s["job"]], level, last=last)
    line = (_next(s) or {}).get("line", "") if _left(s) else ""            # 4.313.0 (G11): the button opens what the line names
    row["go"].update(page=LINE_PAGE.get((s["job"], line), row["go"]["page"]), line=line)
    return row


def roll(kids):
    """(state, part) of a row from the rows under it."""
    st = [k["state"] for k in kids]
    part = sum(k["part"] for k in kids) / len(kids) if kids else 0.0
    rest = [x for x in st if x != DL.COMPLETE]
    if not kids or all(x == DL.NOT_STARTED for x in st):
        return DL.NOT_STARTED, part
    if not rest:
        return DL.COMPLETE, part
    if DL.LOOK_AGAIN in rest:
        return DL.LOOK_AGAIN, part
    return (DL.WAITING if all(x == DL.WAITING for x in rest) else DL.IN_PROGRESS), part


def _rolled(row, kids, one, many):
    row["kids"] = kids
    row["state"], row["part"] = roll(kids)
    n = sum(k["state"] == DL.COMPLETE for k in kids)
    row["says"] = f"{n} of {len(kids)} {one if len(kids) == 1 else many} complete"
    row["button"] = "Start" if row["state"] == DL.NOT_STARTED else "Open"
    return row


# ------------------------------------------------------------------ reading it
def _drafts(ws, M):
    import draftvols as DV
    import workrecord as WR
    out = []
    for r in DV.drafts(ws, M):
        r = dict(r, file=r.get("file") or r.get("deck"))   # 4.371.0: a deck is a draft too
        if r["file"]:
            pl = WR.where(ws, r["file"])
            label = pl["label"] if pl["label"] != pl["file"] else ""
            out.append(dict(r, place=pl, id=pl["doc"], shown=r["volume"] + (f", {label}" if label else "")))
        elif r["volume"] not in (DV.LOOSE, getattr(DV, "PROGRAM", None)):
            out.append(dict(r, place=None, id="volume:" + r["volume"], shown=r["volume"]))
    return out


def _acronym_part(got):
    """(its three lines, how many are done, how much is done 0 to 1)"""
    lines = [("scanned", got["scanned"]), ("decided", got["decided"]), ("firstuse", got["firstuse"])]
    part = sum((1.0 if not x[0] else max(0.0, (x[1] - x[0]) / x[1]) if x[1] else 0.0) for _k, x in lines if x) / 3
    return lines, sum(1 for _k, x in lines if x and not x[0]), part


def _acronym_kid(r, got):
    """One draft's acronyms: scanned, its finds decided, its first use answered. got: donefacts.draft_acronyms()[volume]."""
    lines, n, part = _acronym_part(got)
    label, last = (r.get("place") or {}).get("label") or "", None
    if got.get("last"):
        _l, done, share = _acronym_part(got["last"])
        last = {"label": got["was"], "state": DL.COMPLETE if done == 3 else DL.IN_PROGRESS, "part": share, "now": label}
    if not got["scanned"][0] and n == 3:
        state = DL.COMPLETE
    elif got["was"]:                                       # an earlier draft was read: this one only needs what is new
        state = DL.LOOK_AGAIN if got["scanned"][0] else DL.IN_PROGRESS
    else:
        state = DL.IN_PROGRESS if not got["scanned"][0] else DL.NOT_STARTED
    if got["scanned"][0]:
        says = last_says(last, label, "scanned") if last else "Not scanned yet"
    else:
        bits = []
        for k, x in lines[1:]:
            what = {"decided": "finds decided", "firstuse": "first uses answered"}[k]
            bits.append(f"{x[1] - x[0]} of {x[1]} {what}" if x and x[1] else f"No {what.rsplit(' ', 1)[0]} left" if x else f"{what.capitalize()}: not known yet")
        says = ". ".join(bits)
    k = _row(f"acronyms|{r['id']}", r["shown"], state, says, part, PAGE["acronyms"], "doc", last=last)
    k["go"].update(doc=r["id"], path=r["file"], volume=r["volume"])
    return k


def _pieces(row, reqs):
    """Shred's row also says how many pieces of the customer's text are decided."""
    if reqs and reqs.get("sentences"):
        row["says"] = f"{reqs['decided']} of {reqs['sentences']} pieces decided. " + row["says"]
        if row["state"] == DL.NOT_STARTED and reqs["decided"]:
            row.update(state=DL.IN_PROGRESS, button=BUTTON[DL.IN_PROGRESS])
    return row


def _shred_kid(p, n):
    """One document of Shred: its tick, and its pieces decided. n: (decided, total), None when the matrix is not open."""
    done, total = n or (0, 0)
    state = DL.COMPLETE if p["done"] else DL.LOOK_AGAIN if p["again"] else DL.IN_PROGRESS if done else DL.NOT_STARTED
    says = f"Read to the end. {p['detail']}" if p["done"] else p["detail"] if p["again"] else "Not extracted yet" if n and not total else "Not read to the end yet"
    k = _row(f"shred|{p['key']}", p["name"], state, (f"{done} of {total} pieces decided. " if total else "") + says,
             1.0 if p["done"] else done / total if total else 0.0, PAGE["shred"], "doc")
    k["go"].update(doc=p["key"], name=p["name"])
    return k


def _shred_row(s, reqs, pieces):
    """Shred: its documents, each by its share of the pieces; one not extracted yet weighs as much as the others do."""
    row, pieces = job_row(s), pieces or {}
    parts = next((x.get("parts") or [] for x in s["lines"] if x["line"] == "read" and x["counts"]), [])
    row["kids"] = kids = [_shred_kid(p, pieces.get(p["key"])) for p in parts]
    sizes = [(pieces.get(p["key"]) or (0, 0))[1] for p in parts]
    known = [n for n in sizes if n]
    if row["state"] != DL.COMPLETE and kids:
        usual = sum(known) / len(known) if known else 1
        sizes = [n or usual for n in sizes]
        row["part"] = sum(k["part"] * n for k, n in zip(kids, sizes)) / sum(sizes)
    elif row["state"] != DL.COMPLETE and reqs and reqs.get("sentences"):
        row["part"] = reqs["decided"] / reqs["sentences"]
    return _pieces(row, reqs)


def _in_word(effort_path, job, r):
    """4.341.0 (TW-3): what the Technical Edit window did in Word on this draft since it was read."""
    import effortdata as ED
    import techword as TW
    return TW.facts(ED.folder(effort_path), job, r["file"], r["place"]) if effort_path else {}


def board(ws, effort_path="", M=None, L=None, reqs=None):
    import diag
    import donefacts as DF
    import pagecounts as PC
    import workrecord as WR
    rec, out = WR.Record(ws), DL.left_out(ws)
    try:
        drafts = _drafts(ws, M)
    except Exception:  # noqa: BLE001  Documents could not be read: the jobs still show
        diag.swallowed()
        drafts = []
    have = [r for r in drafts if r["place"]]
    try:
        rules = DF.customer_rows(ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        rules = []
    try:
        pieces = DF.shred_pieces(ws, M)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        pieces = None
    word = [r for r in have if not r.get("deck")]          # 4.371.0: Copy Review reads a deck; the rest of a draft's jobs are Word's
    acr, jobs = DF.draft_acronyms(ws, effort_path, M, word), []
    for job, name, _lines in DL.JOBS:
        if job in DL.BY_DRAFT:
            kids, mine = [], have if job == "techedit" else word
            if have and not mine:
                continue
            for r in mine:
                f = dict(DF.by_draft(job, ws, rec, r["place"], r["file"], rules), **_in_word(effort_path, job, r))
                k = job_row(DL.status(job, f, rec, r["place"], out), f"{job}|{r['id']}", r["shown"], "doc")
                k["go"].update(doc=r["id"], path=r["file"])
                kids.append(k)
            row = _row(job, name, DL.NOT_STARTED, NO_DRAFT, 0.0, PAGE[job])
            jobs.append(_rolled(row, kids, "draft", "drafts") if kids else dict(row, button="Add a Draft", go={"page": "library", "doc": "", "path": ""}))
            continue
        f = DF.facts(job, ws, effort_path, M, L)
        s = DL.status(job, f, rec, None, out)
        if not s["of"]:                                     # nothing to redline, or every line left out: no row
            continue
        row = _shred_row(s, reqs, pieces) if job == "shred" else job_row(s)
        if job == "acronyms":
            row["kids"] = [_acronym_kid(r, acr[r["volume"]]) for r in word if r["volume"] in acr]
        jobs.append(row)
    b = {"jobs": jobs, "docs": [], "drafts": [{k: r.get(k) for k in ("id", "shown", "file", "volume")} for r in drafts], "pages": {}, "reqs": reqs, "pieces": pieces}
    for r in word:
        try:
            b["pages"][r["id"]] = PC.of(ws, effort_path, r["file"], rules)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    _by_document(b)
    return b


def _last_of(kids):
    """Where the last draft stood over all its jobs, while none is begun on the new one; None when the jobs name different drafts."""
    lasts = [k.get("last") for k in kids]
    names = {(x["label"], x["now"]) for x in lasts if x}
    if len(names) != 1 or any(not x and k["state"] != DL.NOT_STARTED for x, k in zip(lasts, kids)):
        return None
    done = all(x and x["state"] == DL.COMPLETE for x in lasts)
    label, now = names.pop()
    return {"label": label, "now": now, "state": DL.COMPLETE if done else DL.IN_PROGRESS, "part": sum(x["part"] for x in lasts if x) / len(kids)}


def _by_document(b):
    """The same rows the other way: each draft with its jobs, each customer document Shred reads, then the whole effort."""
    kids, name, docs = {}, {j: n for j, n, _l in DL.JOBS}, []
    for row in b["jobs"]:
        for k in row["kids"]:
            kids.setdefault(k["go"]["doc"], []).append((row["key"], k))
    for r in b["drafts"]:
        row = _row(r["id"], r["shown"], DL.NOT_STARTED, NO_DRAFT, 0.0, "library", "doc", button="Add a Draft")
        mine = [dict(k, name=name[j], level="job") for j, k in kids.pop(r["id"], []) if j != "shred"]
        if mine:
            _rolled(row, mine, "job", "jobs")
            last = _last_of(mine)
            if last:
                row["says"] = last_says(last, last["now"])
            first = next((k for k in mine if k["state"] != DL.COMPLETE), mine[0])
            row["go"] = dict(first["go"])
        pg = b["pages"].get(r["id"])
        if pg:
            row.update(pages=pg["says"], over=bool(pg["over"]))
            for j in b["jobs"]:
                for k in j["kids"] if j["key"] == "formatting" else []:
                    if k["go"]["doc"] == r["id"]:
                        k.update(pages=pg["says"], over=bool(pg["over"]))
        docs.append(row)
    for got in kids.values():
        for _j, k in got:
            docs.append(dict(k))
    rest = [dict(j, kids=[]) for j in b["jobs"] if j["key"] not in DL.BY_DRAFT and not j.get("partly")]
    if not rest:                                           # every line of theirs left out
        b["docs"] = docs
        return b
    whole = _rolled(_row(WHOLE, WHOLE_NAME, DL.NOT_STARTED, "", 0.0, "library", "doc"), rest, "job", "jobs")
    whole["go"] = dict(next((k for k in rest if k["state"] != DL.COMPLETE), rest[0])["go"])
    b["docs"] = docs + [whole]
    return b


def pick(b, keep):
    """The board with only the rows keep(key) says yes to (4.314.0, BD-D: Mine). A job kept only for some of its documents is
    marked partly: it holds those, and what a person works on is them, not the job."""
    jobs = []
    for r in b["jobs"]:
        kids = [dict(k) for k in r["kids"] if keep(k["key"])]
        if keep(r["key"]) and (len(kids) == len(r["kids"]) or r["key"] not in DL.BY_DRAFT):
            jobs.append(dict(r, kids=kids))
        elif kids:
            jobs.append(_rolled(dict(r, partly=True), kids, "document" if r["key"] == "shred" else "draft", "documents" if r["key"] == "shred" else "drafts"))
    have = {k["go"]["doc"] for r in jobs for k in r["kids"]}
    return _by_document(dict(b, jobs=jobs, drafts=[d for d in b["drafts"] if d["id"] in have or not d["file"] and keep("documents")]))


def put(b, s, doc=""):
    """One job's status as the line in its tool just read it."""
    for row in b["jobs"]:
        if row["key"] != s["job"]:
            continue
        if s["job"] in DL.BY_DRAFT:
            k = next((k for k in row["kids"] if k["go"]["doc"] == doc), None)
            if k is None:
                return b
            new = job_row(s, k["key"], k["name"], "doc")
            k.update({x: new[x] for x in ("state", "says", "part", "button", "last")})
            _rolled(row, row["kids"], "draft", "drafts")
        else:
            new = _shred_row(s, b["reqs"], b.get("pieces")) if s["job"] == "shred" else dict(job_row(s), kids=row["kids"])
            row.update({x: new[x] for x in ("state", "says", "part", "button", "go", "kids")})
    return _by_document(b)


def of_entry(b, entry):
    """The menu's words for one of its entries: "In progress: 3 of 5 done", a line for each job when it holds several."""
    by = {r["key"]: r for r in (b or {}).get("jobs") or []}
    rows = [by[j] for j in ENTRY.get(entry, ()) if j in by]
    if len(rows) == 1:
        return f"{rows[0]['state']}: {_short(rows[0])}"
    return "\n".join(f"{r['name']}: {r['state']}, {_short(r)}" for r in rows)


def _short(r):
    return r["says"].split(" Next: ")[0].rstrip(".")


# ------------------------------------------------------------------ where the person stopped
def leaves(b):
    """Every row a person works on, in the jobs' order: a job done draft by draft gives its drafts."""
    out = []
    for r in (b or {}).get("jobs") or []:
        out += r["kids"] if (r["key"] in DL.BY_DRAFT or r.get("partly")) and r["kids"] else [r]
    return out


def every(b):
    """{key: row}; a row in both views is the jobs' own, with the rows under it."""
    return {r["key"]: r for top in (b["docs"], b["jobs"]) for x in top for r in x["kids"] + [x]}


def next_key(b, stop=None, may=lambda page: True):
    rows, ok = every(b), lambda r: r["state"] not in (DL.COMPLETE, DL.WAITING) and may(r["go"]["page"])
    if stop:
        for key in (f"{stop.get('job')}|{stop.get('doc')}" if stop.get("doc") else "", stop.get("job") or ""):
            r = rows.get(key)
            if r is not None and ok(r) and not (r["kids"] and (r["key"] in DL.BY_DRAFT or r.get("partly"))):
                return key
    todo = [r for r in leaves(b) if ok(r)]
    begun = next((r for r in todo if r["state"] in (DL.IN_PROGRESS, DL.LOOK_AGAIN)), None)
    r = begun or (todo[0] if todo else None)
    return r["key"] if r else ""


def worked(ws, who, place):
    """Keeps where this person worked last on the effort."""
    got = ws.get(STOP, {})
    got = dict(got) if isinstance(got, dict) else {}
    got[who] = dict(place, at=datetime.datetime.now().isoformat(timespec="seconds"))
    ws.set(STOP, got)


def stopped(ws, who):
    got = ws.get(STOP, {}) if ws is not None else {}
    got = got.get(who) if isinstance(got, dict) else None
    return got if isinstance(got, dict) and got.get("job") in PAGE else None


def stop_says(stop, today=None):
    """"You stopped here today on page 14"."""
    try:
        d = datetime.datetime.fromisoformat(str(stop.get("at")))
    except ValueError:
        return ""
    when = "today" if d.date() == (today or datetime.date.today()) else f"{d:%b} {d.day}"
    where = f" on page {stop['page']}" if stop.get("page") else f" at {stop['term']}" if stop.get("term") else ""
    return f"You stopped here {when}{where}."
