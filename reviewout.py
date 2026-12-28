"""The accepted comments of a draft, in one Word copy (4.359.0, RL-C, open item 275; his pick 2026-12-27, "Accepted edits go
into one Word copy"): accepted edits as tracked changes and accepted notes as Word comments, each under its reviewer's own
name; a note marked done shows as resolved. Our draft is only read. Its own tracked changes and comments stay in the copy.

export(reviews, folder)   {"path", "edits", "notes", "open": not decided, "not_placed": accepted and not in the copy,
                          "differences": as redlinewrite.check, "undone": the draft's own changes in headers, footers and
                          footnotes, which the copy does not carry} or None when nothing is accepted
Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, os

import redlinework as RK
import redlinewrite as RW
import reviewlist as RL
import workspace as W


def _own(doc):
    """The draft's own tracked changes and comments, a comment over several paragraphs as one."""
    out, by = [], {}
    for m in doc.found:
        first = m["group"] and by.get(m["group"])
        if first:
            first["end"] = (m["para"], m["e"])
        else:
            out.append(dict(m))
            by[m["group"]] = out[-1]
    return out


def marks(reviews):
    """(the marks to write, [the accepted comments they come from], [accepted ones that have no place])"""
    out, used, lost = [], [], []
    mine = [m for m in _own(reviews.doc) if m["kind"] != "Comment"]
    busy = lambda n, s, e: any(m["para"] == n and (s < m["e"] and m["s"] < e or m["s"] < s < m["e"] or s < m["s"] < e) for m in mine)   # noqa: E731
    for x in reviews.rows():
        if reviews.state(x) not in (RL.YES, RL.TODO, RL.DONE):
            continue
        edit = x["kind"] != "Comment"
        if x["at"] is None or edit and any(busy(*a) for a in x["at"]):
            lost.append(x)
            continue
        used.append(x)
        who = {"author": x["author"], "date": x["date"], "group": x["id"]}
        words = lambda n, s, e: reviews.texts[n][s:e]   # noqa: E731
        (n, s, e), last = x["at"][0], x["at"][-1]
        if edit:
            for i, (k, a, b) in enumerate(x["at"]):
                kind = "Strike" if x["kind"] == "Replace" and i else x["kind"]          # the new words go in once
                out.append(dict(who, kind=kind, para=k, s=a, e=b, words=words(k, a, b), note="", new="" if kind == "Strike" else reviews.new_words(x)))
        if x["note"] or not edit:
            m = dict(who, kind="Comment", para=n, s=s, e=e, words=words(n, s, e), new="", note=x["note"], done=reviews.state(x) == RL.DONE)
            out.append(dict(m, end=(last[0], last[2])) if len(x["at"]) > 1 else m)
    return out, used, lost


def export(reviews, folder):
    import redlineprep as RP
    got, used, lost = marks(reviews)
    if not used and not lost:
        return None
    path = reviews.version["path"]
    W.make_folder(folder)
    stem = os.path.splitext(os.path.basename(path))[0]
    out = RP._unused(os.path.join(folder, f"{stem} - reviewer edits - {datetime.date.today().isoformat()}{RK._word_kind(path)}"))
    res = RW.tracked(path, _own(reviews.doc) + got, out)
    left = {m["group"] for m in res["not_placed"]} & {x["id"] for x in used}
    if left:                                               # an edit goes in whole or not at all
        res = RW.tracked(path, _own(reviews.doc) + [m for m in got if m["group"] not in left], out)
    lost += [x for x in used if x["id"] in left]
    used = [x for x in used if x["id"] not in left]
    edits = sum(1 for x in used if x["kind"] != "Comment")
    return {"path": out, "edits": edits, "notes": len(used) - edits, "open": reviews.counts()["open"], "not_placed": lost,
            "differences": res["differences"], "undone": reviews.doc.clean_changes}
