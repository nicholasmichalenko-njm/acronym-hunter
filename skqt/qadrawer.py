"""The Q&A log (4.1.0 made it a drawer beside Shred, Matrix & Outline and Drafts, opened from a Q&A button in the title
bar). 4.112.0 (SM1 of claude/stationkeeper-shred-one-menu-direction.md; his mark of 2026-12-04 09:38 MT, "Remove from
this and other pages"): the button is gone from every page, and the log is a tab of Documents again, Customer Q&A,
as the direction page names it. A question for the customer asked in Shred's menu is kept there; a question for our
team goes to the Question log on Authors (authorq). This module keeps the names older callers use.

Rules only (No AI); nothing leaves the PC."""
import diag

STEPS = ()                                     # 4.112.0: no page shows a Q&A button
LABEL = "Customer Q&&A"


def label(n):
    return f"{LABEL} ({n})" if n else LABEL


def install(w):
    """Nothing to wrap: the Q&A page stays in the page stack, as Overview > Customer Q&A (4.170.0)."""
    return None


def count(w):
    """Questions not answered yet."""
    try:
        import custqa as Q
        import effortrec as R
        if w.ws is None:
            return 0
        return sum(1 for q in Q.items(R.Record(w.ws.root)) if q.get("status") != "Answered")
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return 0


def on_page(w, step, rail_of):
    return None


def open_(w, qid=None):
    """Overview > Customer Q&A, on the question when one is given."""
    if w.ws is None:
        return False
    w.go("custqa")
    try:
        w.custqa_page.refresh()
        if qid:
            w.custqa_page.select_id(qid)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    diag.activity("qa_log_opened")
    return True


def close(w):
    return True


def toggle(w):
    return open_(w)


def go(w, from_rail=None):
    return open_(w)
