"""4.187.2 (claude/stationkeeper-overview-direction.md, "Walk 1", OV4; open item 151, his "proceed with recommended",
2026-12-13 17:06 MT): a row deleted in Excel from one of the effort's tabs is held, as matrix rows are ("Hold it and
ask", ER5). It stays in the effort as it was, and Overview lists it for the proposal manager, who removes it or puts it
back. While it is held the workbook is left without it (the deletion stands there) and the merge does not see it: it
is taken out of what the app says it holds (strip), so it is neither written back nor removed. Put back: it is no
longer held, so the next reading writes it into the workbook as a row the app added. Remove: it goes as the app's own
Remove takes it (a data call, question, truth or customer person is kept whole in removed_in_excel; a deliverable goes
to the removed list it can be put back from).

The tabs held: Calendar, Tasks, Meetings (a meeting's topics are held with it), Topics, Notes, Customer people, Team,
Data calls, Customer Q&A, Deliverables, Wall of Truth. Not held: Customer (a fact's row comes back by itself),
Acronyms and Decisions (the effort's acronym list has its own way out: Not a term).

The record keeps the list as "held_in_excel": [{"key", "id", "tab", "label", "at", "by"}]. Rules only (No AI);
nothing leaves the PC; no Qt."""
import datetime

HELD = "held_in_excel"
EVENTS = "events"
CALENDAR = "Calendar"
KEYS = (EVENTS, "tasks", "meetings", "topics", "notes", "contacts", "team", "datacalls", "custqa", "deliverables", "truths")


def held(rec):
    """The rows held, oldest first."""
    return [h for h in rec.data.get(HELD, []) or [] if isinstance(h, dict) and h.get("key") in KEYS and h.get("id")]


def strip(rec, state):
    """state (what the app says the workbook holds) without the rows held, nor the topics of a meeting held."""
    by = {}
    for h in held(rec):
        by.setdefault(h["key"], set()).add(h["id"])
    for key, gone in by.items():
        if isinstance(state.get(key), list):
            state[key] = [x for x in state[key] if x.get("id") not in gone]
    if by.get("meetings") and isinstance(state.get("topics"), list):
        state["topics"] = [x for x in state["topics"] if x.get("meeting") not in by["meetings"]]
    return state


def release(rec, merged):
    """Rows held that the workbook has again with their ID (Undo in Excel, or the row pasted back): no longer held, so
    the effort's row is matched with it instead of a second one made. Returns how many were let go."""
    back = [h for h in held(rec) if merged.get(h["key"]) is not None and h["id"] in {x.get("id") for x in merged[h["key"]]}]
    for h in back:
        _drop(rec, h)
    return len(back)


def _label(tab, x):
    if tab is not None:
        return str(tab.label(x) or "")
    return ", ".join(v for v in (str(x.get("title") or ""), str(x.get("date") or "")) if v)


def hold(rec, mine, merged, tabs, by=""):
    """The rows the merge took out because they were deleted in the workbook: held in the record (not saved here).
    Returns [words for the timeline]. Strip mine and merged afterwards, so the effort keeps them."""
    at = datetime.datetime.now().isoformat(timespec="minutes")
    store = rec.data.setdefault(HELD, [])
    named = {t.key: t for t in tabs}
    kept_m = {m["id"] for m in merged.get("meetings") or []}
    gone_m = {m["id"] for m in mine.get("meetings") or [] if m["id"] not in kept_m} if merged.get("meetings") is not None else set()
    words = []
    for key in KEYS:
        if mine.get(key) is None or merged.get(key) is None:
            continue
        now = {x["id"] for x in merged[key]}
        gone = [x for x in mine[key] if x["id"] not in now and not (key == "topics" and x.get("meeting") in gone_m)]
        if not gone:
            continue
        t = named.get(key)
        name = t.name if t is not None else CALENDAR
        for x in gone:
            store.append({"key": key, "id": x["id"], "tab": name, "label": _label(t, x)[:200], "at": at, "by": by})
        words.append(f"{name.lower()}: {len(gone)} removed in Excel, held for the proposal manager")
    return words


def _entry(rec, n):
    hs = held(rec)
    return hs[n] if isinstance(n, int) and 0 <= n < len(hs) else None


def _drop(rec, h):
    rec.data[HELD] = [x for x in rec.data.get(HELD, []) if x is not h]


def put_back(rec, n, who=None):
    """Put the held row n back: the next reading writes it into the workbook. True when it was put back."""
    h = _entry(rec, n)
    if h is None:
        return False
    _drop(rec, h)
    rec.log("effort", f"Put back in the effort's workbook: {h['tab']}: {h['label']}", who=who, save=True)
    return True


def remove(rec, n, tabs, who=None):
    """Remove the held row n from the effort, as the app's own Remove takes it. True when it was removed."""
    h = _entry(rec, n)
    if h is None:
        return False
    if h["key"] == EVENTS:
        rec.data[EVENTS] = [e for e in rec.data.get(EVENTS, []) if e.get("id") != h["id"]]
    else:
        t = next((t for t in tabs if t.key == h["key"]), None)
        if t is not None and hasattr(t, "drop"):         # an Overview row is kept whole with who deleted it in Excel
            t.drop(rec, h["id"], who, {"by": h.get("by") or ""})
        elif t is not None:
            t.remove(rec, h["id"])
    _drop(rec, h)
    rec.log("effort", f"Removed, as it was in the effort's workbook: {h['tab']}: {h['label']}", who=who, save=True)
    return True
