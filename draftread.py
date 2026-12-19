"""Filing a draft reads it (4.176.0, step DC1 of the Acronyms drafts design; his card P1, 2026-12-11 11:14 MT: "Read it
at once, one way in").

Every way a Draft-typed Word file lands on Documents ends the same way: the draft's newest version is waiting to be
read, and the reader (skqt/draftreader.py) reads it off the window's thread. Which version of each draft was read is
kept with the effort (workspace "draft_reads": {document id: {"version", "at", "volume", "n"}}), so a draft is read
once, and an effort that closed while a draft was read reads it when it is next open.

number(d, version id) -> the draft's number among its document's versions, as Documents counts them (Draft 3)
name(job) -> "Draft 3 of Technical Volume"
waiting(ws, M, skip=None, have=None) -> [job]: the drafts whose newest Word file has not been read. job: {"doc", "version",
    "volume", "file", "n", "first"}; first: the file of a first check the Acronym Finder made, to be made again
    (acrfirstcheck), or ""
read_one(job, entries, reads, acronyms, stop=None) -> (report, the first check's report or None): the reading itself,
    text and figures, as Read again reads. Touches nothing of the effort, so it can run on a worker thread
mark(ws, job) / read_of(ws, doc id) / last(ws) -> the newest reading kept
when(at) -> "today 11:02", or its date and time
changed(ws, volume, ...) -> "4 new, 2 gone, 1 meaning differs", "" when nothing changed, None for a first draft
4.178.0 (DC2): the reading is kept against that version (acrchecks.add with doc and version), one reading per draft.
A program's documents are read by Read again, as before. Rules only (No AI); nothing leaves the PC."""
import datetime
import os

KEY = "draft_reads"


class Stopped(Exception):
    """The effort closed while its draft was read: the reading is dropped."""


def number(d, vid):
    ids = [v.get("id") for v in (d or {}).get("versions") or []]
    return ids.index(vid) + 1 if vid in ids else len(ids)


def name(job):
    return f"Draft {job.get('n') or 1} of {job.get('volume') or 'the draft'}"


def read_of(ws, doc_id):
    got = (ws.get(KEY, {}) or {}).get(doc_id) if ws is not None else None
    return dict(got) if isinstance(got, dict) else {}


def mark(ws, job, at=None):
    """The draft's version is read: kept with the effort."""
    if ws is None or not job.get("doc"):
        return None
    got = dict(ws.get(KEY, {}) or {})
    got.pop(job["doc"], None)                             # kept in the order read: the last one read is the last one here
    got[job["doc"]] = {"version": job.get("version", ""), "volume": job.get("volume", ""), "n": job.get("n") or 1,
                       "at": at or datetime.datetime.now().isoformat(timespec="seconds")}
    ws.set(KEY, got)
    return got[job["doc"]]


def last(ws):
    """The reading made last: its mark with "doc", or None."""
    got = [dict(m, doc=k) for k, m in (ws.get(KEY, {}) or {}).items() if isinstance(m, dict) and m.get("at")] if ws is not None else []
    return max(enumerate(got), key=lambda x: (str(x[1]["at"]), x[0]))[1] if got else None


def when(at):
    try:
        t = datetime.datetime.fromisoformat(str(at))
    except ValueError:
        return ""
    return ("today " + t.strftime("%H:%M")) if t.date() == datetime.date.today() else t.strftime("%Y-%m-%d %H:%M")


def jobs(ws, M, lib=None):
    """Every draft on Documents with a Word file on this PC, as a job (read or not)."""
    import draftvols as DV
    import programs as PG
    if ws is None or PG.holds(ws):
        return []
    lib = lib or DV._library(ws)
    if lib is None:
        return []
    out = []
    for r in DV.drafts(ws, M):
        d = lib.doc(r.get("doc")) if r.get("doc") and r.get("file") else None
        v = lib.latest(d) if d is not None else None
        if v is None:
            continue
        out.append({"doc": d["id"], "version": v["id"], "volume": r["volume"], "file": r["file"], "n": number(d, v["id"]), "first": "",
                    "start": __import__("firstusestart").get(ws, r["volume"]),       # 4.194.0 (FU2)
                    "need": __import__("firstusestart").need(ws, r["volume"])})      # FT-A (FT3)
    return out


def waiting(ws, M, skip=None, have=None):
    """The drafts whose newest version was not read. skip: {doc id: version id} left alone (a read that failed).
    A draft read before 4.176.0 has no mark: when the volume's newest check was made from this very file name, it was
    read, and is not read again."""
    import acrchecks as AK
    import acrfirstcheck as FC
    out = []
    for j in (jobs(ws, M) if have is None else have):
        if read_of(ws, j["doc"]).get("version") == j["version"] or (skip or {}).get(j["doc"]) == j["version"]:
            continue
        h = AK.history(ws, j["volume"])
        if not read_of(ws, j["doc"]) and h and h[-1].get("file") == os.path.basename(j["file"]) and not FC.finder_made(h[-1]):
            continue
        j["first"] = FC.wanted(ws, j["volume"])
        out.append(j)
    return out


def read_one(job, entries, reads=None, acronyms=None, stop=None):
    """The draft read against the list, text and figures. stop() is asked between the parts and while the figures are
    read; when it answers True the reading ends with Stopped."""
    import acrfix as F
    import draftfigs as FG
    listed = {t for t, _d in entries if t}

    def ask(_text=None):
        if stop is not None and stop():
            raise Stopped()

    def one(path):
        ask()
        rep = F.check(path, entries, reads, acronyms, job.get("start"), need=job.get("need"))    # 4.194.0 (FU2), FT-A
        ask()
        return FG.add_to(rep, path, listed, reads, ask)

    first = None
    if job.get("first") and os.path.isfile(job["first"]):
        try:
            first = one(job["first"])
        except Stopped:
            raise
        except Exception:  # noqa: BLE001  the Finder's check stays as it is
            import diag
            diag.swallowed()
    rep = one(job["file"])
    ask()
    return rep, first


KIND_WORDS = (("New", "new"), ("Gone", "gone"), ("Meanings differ", "meaning differs", "meanings differ"),
              ("First use moved", "first use moved", "first uses moved"), ("Only in a figure now", "only in a figure now"),
              ("Changed in a figure", "changed in a figure"), ("Could not read", "figure could not be read", "figures could not be read"))


def changed(ws, volume, listed=None, customer=None, custlist=None):
    """What the volume's newest check changed from the one before, in a few words. None when it is the first."""
    import acrchecks as AK
    if len(AK.history(ws, volume)) < 2:
        return None
    counts = {}
    for r in AK.compare(ws, listed, customer, only=[volume], custlist=custlist):
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    bits = []
    for k, one, *many in KIND_WORDS:
        if counts.get(k):
            bits.append(f"{counts[k]} {one if counts[k] == 1 or not many else many[0]}")
    return ", ".join(bits)


def said(ws, m, listed=None, customer=None, custlist=None, finds=None):
    """The line for a reading kept (m: its mark): "Draft 3 of Technical Volume read today 11:02: 4 new, 2 gone."
    finds: how many of a first draft's finds wait on Decide, when known."""
    lead = f"{name(m)} read {when(m.get('at'))}"
    what = changed(ws, m.get("volume", ""), listed, customer, custlist)
    if what is None:
        return lead + ". It is the first draft, so there is nothing to compare yet" + (
            f"; its {finds} find{'' if finds == 1 else 's'} to decide {'is' if finds == 1 else 'are'} on Decide." if finds else ".")
    return lead + (f": {what}." if what else ": nothing changed since the draft before.")
