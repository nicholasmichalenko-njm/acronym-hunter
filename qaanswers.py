"""The customer's answers, read and reviewed (4.321.0, QA-2; claude/stationkeeper-overview-direction.md, "Customer questions and their
answers"; his cards 2026-12-23 "Read their file, every question" and "Only facts we will repeat").

take(rec, rows, doc, version) puts the rows of a Q&A file (qaread.py) in: the answer to one of our questions goes on it; every
other company's question is kept in a list of its own ("qa_answers"), never among ours. A question is ours when its words
say so (a different number in it, "25 pages" and "35 pages", is a different question); one that is only close is asked
(call e). Nothing takes effect until a person reviews it and picks one of PICKS.

An answer, ours or not, is one item here:
  {"key": "q:<our question's id>" or "a:<id>", "mine", "n": our number, "no": their number, "question", "answer", "ref", "doc",
   "ask": [our questions it may be], "to_review", "pick", "where": what it went to, "was": [{"answer", "doc", "until"}], "owner", "sid"}
settle(rec, key, our id or "")   it is ours, or it is not            review(rec, key, pick, ...)      again(rec, key): review it anew
A question answered before 4.321.0 asks for nothing. Rules only (No AI); no Qt; nothing leaves the PC."""
import datetime
import getpass
import re
import uuid

import custqa as Q
import qachanges as QC
import sendto as ST

KEY, READ = "qa_answers", "qa_read"
KIND = "answer"                                       # what sendto.py calls it
CHANGES = QC.CHANGES
EXPLAINS, FACT, NOTHING = "explains", "fact", "nothing"
PICKS = ((CHANGES, "Changes a Requirement", "The new direction goes beside the requirement, marked until an amendment has it."),   # 4.322.0 (QA-3)
         (EXPLAINS, "Explains a Requirement", "It stays with that requirement, in the Matrix and the author's packet."),
         (FACT, "Gives a Fact We Will Repeat", "It goes on this effort's Wall of Truth, with the answer as its source."),
         (NOTHING, "Nothing for Us", "It is marked reviewed."))
NAME = {k: n for k, n, _t in PICKS}
SURE, MAYBE, MAYBE_NO = 92, 74, 50                    # how alike the words are, of 100; MAYBE_NO: with the same number too


def _now():
    return datetime.datetime.now().isoformat(timespec="minutes")


def _norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s or "").casefold()))


def alike(a, b):
    """0 to 100. A number in one that is not in the other keeps it under SURE."""
    from rapidfuzz import fuzz
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return 0
    s = max(fuzz.ratio(a, b), fuzz.token_sort_ratio(a, b))
    if min(len(a), len(b)) >= 40:                     # they often put a line of their own before or after it
        s = max(s, fuzz.partial_ratio(a, b) - 4)
    nums = lambda t: sorted(re.findall(r"\d+", t))
    return s if nums(a) == nums(b) else min(s, SURE - 1)


# ------------------------------------------------------------------ the items
def others(rec):
    return [x for x in rec.data.get(KEY, []) if isinstance(x, dict) and x.get("id")]


def _view(x, mine):
    r = x.get("reviewed") or {}
    return {"key": ("q:" if mine else "a:") + x["id"], "mine": mine, "n": x.get("n", "") if mine else "", "no": x.get("no", ""),
            "question": x.get("question") or x.get("quote", ""), "answer": x.get("answer", ""), "ref": Q.where(x) if mine else x.get("ref", ""),
            "doc": x.get("answer_doc", ""), "ask": list(x.get("ask") or []), "to_review": bool(x.get("to_review")), "pick": r.get("pick", ""),
            "where": r.get("where", ""), "place": r.get("place", ""), "reviewed_by": r.get("who", ""), "was": list(x.get("was") or []),
            "owner": x.get("owner", "") if mine else "", "sid": x.get("sid", "") if mine else ""}


def items(rec):
    """Every answer: to our questions first, in their order, then the other companies', in the customer's."""
    return [_view(q, True) for q in Q.items(rec) if q.get("answer")] + [_view(x, False) for x in others(rec)]


def _raw(rec, key):
    kind, _c, i = str(key).partition(":")
    return Q.get(rec, i) if kind == "q" else next((x for x in others(rec) if x["id"] == i), None)


def get(rec, key):
    x = _raw(rec, key)
    return _view(x, key.startswith("q:")) if x is not None else None


def to_review(rec):
    return [x for x in items(rec) if x["to_review"]]


def source_words(x):
    """'Q&A Set 1.xlsx, question 12': the answer as people know it."""
    no = x["no"] or (f"{x['n']} of ours" if x["n"] else "")
    return (x["doc"] or "Customer Q&A") + (f", question {no}" if no else "")


# ------------------------------------------------------------------ a file comes in
def was_read(rec, version):
    return version in (rec.data.get(READ) or {})


def _match(ours, row):
    """(our question's id, or "", [the ones it may be]). Only one that went to the customer is ours without asking."""
    got = []
    for q in ours:
        words = [q.get("question", "")] + ([f"{q['quote']} {q['question']}"] if q.get("quote") and q.get("question") else []) + list(q.get("theirs") or [])
        s = max(alike(w, row["question"]) for w in words)
        same_no = bool(row["no"]) and str(q.get("n", "")) == row["no"]
        got.append((s, same_no, q))
    got.sort(key=lambda x: (x[0], x[1]), reverse=True)
    top = [x for x in got if x[0] >= SURE]
    if top and top[0][2].get("status") in ("Submitted", "Answered") and (len(top) == 1 or top[0][0] - top[1][0] > 3 or (top[0][1] and not top[1][1])):
        return top[0][2]["id"], []
    return "", [q["id"] for s, same, q in got if s >= MAYBE or (same and s >= MAYBE_NO and q.get("status") in ("Submitted", "Answered"))][:3]


def take(rec, rows, doc, version="", who=None):
    """Returns {"ours", "ask", "others": the new ones, "same": already here, "blank": questions with no answer in the file}."""
    n = {"ours": 0, "ask": 0, "others": 0, "same": 0, "blank": 0}
    ours, taken = Q.items(rec), set()
    have = {_norm(x["question"]): x for x in others(rec)}
    found, seen = [], set()
    for r in rows:
        if not r["answer"]:
            n["blank"] += 1
            continue
        both = (_norm(r["question"]), _norm(r["answer"]))
        if both in seen:                                  # 4.378.0 (D42 e): the same row twice in the file; another answer to it is kept
            continue
        seen.add(both)
        x = have.get(_norm(r["question"]))
        if x is not None:                             # an answer to it was here before: not asked about again
            if _norm(x["answer"]) == _norm(r["answer"]):
                n["same"] += 1
            else:
                _new_answer(x, r["answer"], doc); x["no"] = r["no"]; n["ask" if x.get("ask") else "others"] += 1
            continue
        found.append((r, *_match(ours, r)))
    for r, qid, ask in found:
        if qid and qid not in taken:
            taken.add(qid)
            q = Q.get(rec, qid)
            q["no"] = r["no"]
            if q.get("answer") and _norm(q["answer"]) == _norm(r["answer"]):
                q["answer_doc"] = q.get("answer_doc") or doc
                n["same"] += 1
                continue
            _new_answer(q, r["answer"], doc)
            Q.answered(rec, q, who=who)
            n["ours"] += 1
            continue
        ask = ask or ([qid] if qid else [])           # a second row with our words
        x = {"id": uuid.uuid4().hex[:10], "no": r["no"], "question": r["question"], "answer": r["answer"], "ref": r.get("ref", ""),
             "answer_doc": doc, "at": _now(), "came": _now()[:10], "to_review": True}
        if ask:
            x["ask"] = ask
        rec.data.setdefault(KEY, []).append(x)
        have[_norm(r["question"])] = x
        n["ask" if ask else "others"] += 1
    if version:
        rec.data.setdefault(READ, {})[version] = _now()
    rec.log("qa", f"Answers read from {doc}: {n['ours']} to our questions, {n['others'] + n['ask']} others", who=who)
    rec.save()
    return n


def _new_answer(x, answer, doc):
    """A new answer waits for its review; the one before it is kept."""
    if x.get("answer"):
        x.setdefault("was", []).append({"answer": x["answer"], "doc": x.get("answer_doc", ""), "until": _now()})
    x["answer"], x["answer_doc"], x["to_review"] = Q._clean(answer, 8000), doc, True
    x["came"] = _now()[:10]


# ------------------------------------------------------------------ a person decides
def settle(rec, key, qid, who=None):
    """One the app asked about is our question qid, or (with "") another company's. Returns its key from now on, or ""."""
    x = _raw(rec, key)
    if x is None or key.startswith("q:"):
        return ""
    if not qid:
        x.pop("ask", None)
        rec.save()
        return key
    q = Q.get(rec, qid)
    if q is None:
        return ""
    if x["question"] not in q.setdefault("theirs", []):
        q["theirs"].append(x["question"])             # so the next file that repeats it does not ask again
    q["no"] = x.get("no", "")
    if _norm(q.get("answer")) != _norm(x["answer"]):
        _new_answer(q, x["answer"], x.get("answer_doc", ""))
    _undo(rec, key, who)
    rec.data[KEY] = [v for v in rec.data[KEY] if v is not x]
    Q.answered(rec, q, who=who)
    rec.save()
    return "q:" + qid


def _undo(rec, key, who=None):
    for e in ST.went(rec, KIND, key):
        ST.take_back(rec, e["id"], who=who, save=False)


def ready(pick, place="", label="", value=""):
    """The pick has what it needs."""
    return pick == NOTHING or (pick == EXPLAINS and bool(place)) or (pick == CHANGES and bool(place and value.strip())) or (pick == FACT and bool(" ".join(label.split()) and " ".join(value.split())))


def review(rec, key, pick, place="", label="", value="", who=None):
    """What the answer does. explains: place is the requirement's id, label where it is; fact: label is what it is, value the one
    way to write it; changes (4.322.0): as explains, value the new direction in our words. A review before this one is taken back. False when something is missing."""
    x = get(rec, key)
    if x is None or x["ask"] or not ready(pick, place, label, value):
        return False
    _undo(rec, key, who)
    where, words = "", source_words(x)
    if pick in (EXPLAINS, CHANGES):
        more = {"came": _raw(rec, key).get("came") or _now()[:10]} if pick == CHANGES else {}
        ST.send(rec, KIND, key, words, Q._clean(value, 8000) if pick == CHANGES else x["answer"], ST.REQUIREMENT, place, label=label, who=who, save=False,
                question=x["question"], use=pick, **more)
        where = label or place
    elif pick == FACT:
        import walloftruth as WT
        label, value = WT._clean(label, 160), WT._clean(value, 300)
        made = WT.add(rec, label, value, kind="Number" if WT.reads_as_number(value) else "Fact", source=f"{words}: {x['answer']}", who=who)
        ST.send(rec, KIND, key, words, value, ST.TRUTH, made, label=label, made=made, who=who, save=False, question=x["question"], use=pick)
        where = f"{label}: {value}"
    raw = _raw(rec, key)
    raw["to_review"] = False
    raw["reviewed"] = {"pick": pick, "where": where, "place": place, "who": who or getpass.getuser(), "at": _now()}
    rec.log("qa", f"Answer reviewed ({words}): {NAME[pick]}" + (f", {where}" if where else ""), who=who)
    rec.save()
    return True


def again(rec, key, who=None):
    """Back to be reviewed: what the review sent is taken back."""
    raw = _raw(rec, key)
    if raw is None:
        return False
    _undo(rec, key, who)
    raw["to_review"] = True
    raw.pop("reviewed", None)
    rec.save()
    return True


# ------------------------------------------------------------------ where an answer shows
def for_requirements(rec, sids):
    """[{"sid", "question", "answer", "doc"}] the answers that stay with these requirements. An answer from before 4.321.0 stays with
    the piece its question was asked about."""
    sids = set(sids)
    out = [{"sid": e["place"]["id"], "question": e.get("question", ""), "answer": (f"{QC.lead(e)}: " if e.get("use") == CHANGES and QC.state_of(e) == "open" else "") + e["text"],
            "doc": e["from"].get("words", "")} for e in _with_requirements(rec) if e["place"].get("id") in sids]
    out += [{"sid": q["sid"], "question": q.get("question", ""), "answer": q["answer"], "doc": q.get("answer_doc", "")} for q in Q.items(rec)
            if q.get("sid") in sids and q.get("answer") and not q.get("to_review") and not q.get("reviewed")]
    return out


def _with_requirements(rec):
    """The sends that stay with a requirement; not one an amendment says otherwise than (4.322.0, call g)."""
    return [e for e in ST.items(rec) if e["place"].get("kind") == ST.REQUIREMENT and e["from"].get("kind") == KIND and (e.get("use") != CHANGES or QC.lead(e))]


def notes(rec):
    """{requirement id: [line]} for the matrix: "Customer's answer (Q&A Set 1.xlsx, question 4): Monthly." """
    out = {}
    for e in _with_requirements(rec):
        out.setdefault(e["place"]["id"], []).append(QC.line(e) if e.get("use") == CHANGES else
                                                       f"Customer's answer ({e['from'].get('words', '')}): {' '.join(e['text'].split())}")
    return out


_LINE = re.compile(r"^(?:Customer's answer(?:, now in [^\n]+?)?|New direction, not in an amendment yet) \([^\n]+\): |^From [^\n]+, added by [^\n]+: ")   # 4.331.0: a note's


def own_words(text):
    """A matrix cell's words without the lines notes() and notesend.lines() put under them: a row brought back from Excel is matched by the requirement."""
    return "\n".join(x for x in str(text or "").split("\n") if not _LINE.match(x))
