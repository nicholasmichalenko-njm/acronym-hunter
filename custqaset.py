"""The customer questions as a deliverable (4.320.0, QA-1; claude/stationkeeper-overview-direction.md, "Customer questions and their
answers"; his card 2026-12-23 "A deliverable, with its own line on top"). Worked out from Customer Q&A (custqa.py) and the Questions
Due date each time; nothing is stored, and it is never one of the proposal's volumes (call a). The words are here, once:
the Overview and Deliverables both show them.

state(rec, due, today, files, amended) -> {"show", "loud": it needs someone now, "says", "row": {"name", "status", "due"}}
    "parts" (4.378.0, D103 (5); his card pick 2026-12-31 "A link for each part"): [(words in says, "review" or "check")]
    due: the Questions Due date (effortstate.State.questions_due), or None; files: Q&A files in Documents not read yet
    4.321.0 (QA-2): answers a person still has to review come first
    4.322.0 (QA-3): amended: qachanges.due, the amendments to check marked requirements against; it needs someone too
Rules only (No AI); no Qt; nothing leaves the PC."""
import datetime

import custqa as Q

NAME = "Questions to the Customer"


def _n(n, one):
    return f"{n} {one}{'' if n == 1 else 's'}"


def day(d):
    return f"{d:%b} {d.day}"


def due_words(due, today):
    if due is None:
        return "no due date yet"
    n = (due - today).days
    return f"were due {day(due)}" if n < 0 else "due today" if n == 0 else "due tomorrow" if n == 1 else f"due in {n} days"


def _sent_on(qs):
    """The last day a set went out, in words ('' when it was never written down)."""
    last = max((str(q.get("submitted") or "")[:10] for q in qs), default="")
    try:
        return day(datetime.date.fromisoformat(last))
    except ValueError:
        return ""


def state(rec, due=None, today=None, files=0, amended=()):
    import qaanswers as QA
    import qachanges as QC
    today = today or datetime.date.today()
    new, out = Q.unsent(rec), Q.sent(rec)
    back = [q for q in out if q.get("status") == "Answered"]
    row = {"name": NAME, "status": "Not sent" if new or not out else "Submitted", "due": due if new or not out else None}
    s = {"show": True, "loud": False, "says": "", "row": row}
    if new:
        ok = sum(1 for q in new if q.get("status") == "Approved")
        s.update(loud=True, says=f"{_n(len(new), 'new question' if out else 'question')}, {ok or 'none'} approved, {due_words(due, today)}")
    elif not out:
        s.update(show=due is not None and due >= today, says=f"None written yet, {due_words(due, today)}")
    elif len(back) == len(out):
        s["says"] = f"All {len(out)} answered" if len(out) > 1 else "Answered"
        row["status"] = "Answered"
    else:
        on = _sent_on(out)
        s["says"] = "Submitted" + (f" {on}" if on else "") + (f", {len(back)} of {len(out)} answered" if back else ", waiting on answers")
    n = len(QA.to_review(rec))
    first = "Answers are in, not read yet" if files else f"Answers in, {n} to review" if n else ""
    parts = [(f"{n} to review", "review")] if n and not files else []
    marks = len(QC.marks(rec))
    if amended:                                           # 4.322.0: the newest amendment by name; the others are in the list
        n = len({e["id"] for a in amended for e in a["marks"]})
        first = "; ".join(x for x in (first, f"{amended[-1]['name']} is in, {_n(n, 'requirement')} to check against it") if x)
        parts.append((f"{_n(n, 'requirement')} to check", "check"))
    if first:
        s.update(show=True, loud=True, answers=True, parts=parts, says=first + (f"; {s['says']}" if new else ""))
    elif not new and not out and QA.others(rec):          # we asked nothing, and theirs are all reviewed
        s.update(show=False, says="")
    if marks and not s.get("answers") and not new:        # nothing to do until the amendment comes
        s.update(show=True, says="; ".join(x for x in (s["says"], f"{_n(marks, 'requirement')} not in an amendment yet") if x))
    return s
