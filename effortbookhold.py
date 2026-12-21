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


# ------------------------------------------------------------------ 4.256.0: the rows removed, put back
# Open item 150 c (open item 206, the small batch, his card answers of 2026-12-20): a data call, a question, a truth or a
# customer person removed after it was deleted in Excel is kept whole in removed_in_excel (effortbookov); here it is
# listed and put back. Put back returns it to the effort as it was; the next reading writes it into the workbook as a
# row the app added. A question goes last in the order; a data call keeps its code unless another call has it now.
REMOVED = "removed_in_excel"
_BACK = {"Data calls": "data_calls", "Customer Q&A": "customer_qa", "Wall of Truth": "truths", "Customer people": "contacts"}   # the record's lists


def _gone_label(tab, x):
    if tab == "Wall of Truth":
        return str(x.get("label") or "")
    if tab == "Customer people":
        return str(x.get("name") or x.get("email") or x.get("phone") or "")
    return str(x.get("question") or x.get("quote") or "").split("\n")[0][:80]


def removed(rec):
    """The rows removed after they were deleted in Excel, that can be put back, oldest first:
    [{"tab", "label", "by", "at", "n"}]; n is the place in the record's list (for restore)."""
    out = []
    for n, r in enumerate(rec.data.get(REMOVED, []) or []):
        if isinstance(r, dict) and r.get("tab") in _BACK and isinstance(r.get("item"), dict) and r["item"].get("id"):
            out.append({"tab": r["tab"], "label": _gone_label(r["tab"], r["item"]), "by": r.get("by") or "", "at": r.get("at") or "", "n": n})
    return out


def restore(rec, n, who=None):
    """Put back the removed row n (its place in removed()). True when it is back in the effort."""
    rows = removed(rec)
    if not isinstance(n, int) or not 0 <= n < len(rows):
        return False
    r = rec.data[REMOVED][rows[n]["n"]]
    tab, x = r["tab"], dict(r["item"])
    lst = rec.data.setdefault(_BACK[tab], [])
    if any(isinstance(v, dict) and v.get("id") == x["id"] for v in lst):   # already back (another copy put it back): no second one
        del rec.data[REMOVED][rows[n]["n"]]
        rec.save()
        return False
    if tab == "Data calls":
        if any(isinstance(v, dict) and v.get("num") == x.get("num") for v in lst):
            x["num"] = 1 + max([v.get("num", 0) for v in lst if isinstance(v, dict)] + [0])
    elif tab == "Customer Q&A":
        x["n"] = 1 + max([v.get("n", 0) for v in lst if isinstance(v, dict)] + [0])
    elif tab == "Wall of Truth":
        x["order"] = 1 + max([v.get("order", 0) for v in lst if isinstance(v, dict)] + [0])
    lst.append(x)
    if tab == "Customer Q&A":
        __import__("custqa")._renumber(rec)
    del rec.data[REMOVED][rows[n]["n"]]
    rec.log("effort", f"Put back from the removed rows: {tab}: {rows[n]['label']}", who=who, save=True)
    return True
