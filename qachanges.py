"""A customer's answer that changes a requirement, until an amendment has it (4.322.0, QA-3; claude/stationkeeper-overview-direction.md,
"Customer questions and their answers"; his card 2026-12-23 "Use it now, flagged until amended"). The new direction sits beside the
requirement's own words, marked. When an amendment comes in, the marked requirements are listed against it and a person
clears each: the customer changes a requirement by amending the solicitation (FAR 15.206(a)).

A mark is the sendto.py entry of an answer reviewed as "changes", with
  "came": the day the answer came      "checked": [amendments it was not in]      "cleared": {"how", "key", "name", "who", "at"}
marks(rec) -> the open ones        marked(rec, requirement id)      due(rec, lib) -> [{"key", "name", "marks"}] amendments to check against
clear(rec, id, how, key, name): "in" (it is in the amendment), "otherwise" (the amendment says something else, and is what
counts, call g), "not_in" (the mark stays; that amendment does not ask again)      unclear(rec, id)
Rules only (No AI); no Qt; nothing leaves the PC."""
import datetime
import getpass
import os

import sendto as ST

CHANGES = "changes"
IN, OTHERWISE, NOT_IN = "in", "otherwise", "not_in"
HOW = ((IN, "It Is in the Amendment", "The mark comes off. The answer stays with the requirement"),
       (OTHERWISE, "The Amendment Says Otherwise", "The amendment is what counts. The new direction leaves the Matrix and the author's packet"),
       (NOT_IN, "Not in This One", "The mark stays, and the next amendment asks again"))
FLAG = "Not in an amendment yet"
FINAL = "Final RFP"
AMENDING = ("Amendment", "Conformed copy", FINAL)                # the releases that change the solicitation
CLOSE = 58                                                       # how alike, of 100, a sentence of the amendment must be to be shown


def _all(rec):
    return [e for e in ST.items(rec) if e.get("use") == CHANGES and e["place"].get("kind") == ST.REQUIREMENT]


def state_of(e):
    """open, in or otherwise."""
    return (e.get("cleared") or {}).get("how") or "open"


def marks(rec):
    return [e for e in _all(rec) if state_of(e) == "open"]


def marked(rec, sid):
    return any(e["place"].get("id") == sid for e in marks(rec))


def of_answer(rec, key):
    """The mark an answer made, open or cleared, or None."""
    return next((e for e in _all(rec) if e["from"].get("id") == key), None)


def said(rec):
    """['L.4.2 (Q&A Set 1.xlsx, question 1)'] for Submission Check."""
    return [f"{e['place'].get('label') or e['place'].get('id', '')} ({e['from'].get('words', '')})" for e in marks(rec)]


# ------------------------------------------------------------------ the amendments
def _plain(name):
    """A document's name without its file ending, for a sentence."""
    root, end = os.path.splitext(name or "")
    return root if end.lower() in (".pdf", ".docx", ".doc", ".xlsx", ".txt") else name or ""


def amendments(lib):
    """[(key, name, the day it came)] in the order they came: a document of the type Amendment, or a release that amends."""
    import docpackages as DP
    out = [(d["id"], _plain(d.get("name")) or "Amendment", (d["versions"][0].get("added") or "")[:10])
           for d in DP.amendments(lib) if d.get("versions") and not DP.first_release(d)]
    out += [(r["key"], DP.release_title(r["part"], r["name"]), r["date"]) for r in DP.releases(lib) if DP.kind_of_name(r["name"])[0] in AMENDING]
    return sorted(out, key=lambda a: a[2])


def due(rec, lib):
    """The amendments that came with an open mark's answer or after it, each with the marks nobody checked against it yet."""
    import docpackages as DP
    open_ = marks(rec)
    if not open_ or lib is None:
        return []
    finals = {r["key"] for r in DP.releases(lib) if DP.kind_of_name(r["name"])[0] == FINAL}

    def after(e, key, day):                    # 4.374.0 (D101): a final RFP of the answers' own day is what they are about
        came = e.get("came") or e.get("at", "")[:10]
        return came < day if key in finals else came <= day
    out = [{"key": k, "name": n, "marks": [e for e in open_ if after(e, k, day) and k not in (e.get("checked") or [])]}
           for k, n, day in amendments(lib)]
    return [a for a in out if a["marks"]]


def _like(a, b):
    """0 to 100: the words they share, less for the words only one has, so a heading does not beat a sentence."""
    from rapidfuzz import fuzz
    a, b = a.casefold(), b.casefold()
    return (fuzz.token_set_ratio(a, b) + fuzz.token_sort_ratio(a, b)) / 2


def closest(lib, key, words):
    """The sentence of that amendment most like the new direction, or "". Shown to the person who decides; it decides nothing."""
    import docpackages as DP
    best = (CLOSE, "")
    for d in lib.all:
        for v in d.get("versions") or []:
            if d["id"] != key and not (v.get("arrived_as") and DP.release_key(v.get("part_of", ""), v["arrived_as"]) == key):
                continue
            for s in lib.text(v):
                t = " ".join((s.get("text", "") if isinstance(s, dict) else str(s)).split())
                n = _like(words, t) if len(t) > 12 else 0
                if n > best[0]:
                    best = (n, t)
    return best[1]


# ------------------------------------------------------------------ a person clears one
def clear(rec, i, how, key="", name="", who=None):
    e = ST.get(rec, i)
    if e is None or e.get("use") != CHANGES or how not in [h[0] for h in HOW]:
        return False
    if key and key not in e.setdefault("checked", []):
        e["checked"].append(key)
    if how != NOT_IN:
        e["cleared"] = {"how": how, "key": key, "name": name, "who": who or getpass.getuser(), "at": datetime.datetime.now().isoformat(timespec="minutes")}
    rec.log("qa", f"New direction on {e['place'].get('label', '')}: {dict((h[0], h[1]) for h in HOW)[how]}" + (f" ({name})" if name else ""), who=who)
    rec.save()
    return True


def unclear(rec, i, who=None):
    e = ST.get(rec, i)
    was = e.pop("cleared", None) if e is not None else None
    if not was:
        return False
    if was.get("key") in (e.get("checked") or []):       # 4.378.0 (D42 j): that amendment is to check again
        e["checked"].remove(was["key"])
    rec.log("qa", f"New direction on {e['place'].get('label', '')}: marked again", who=who)
    rec.save()
    return True


# ------------------------------------------------------------------ the words, where the requirement shows
def lead(e):
    """What stands before the words: None for an answer the amendment replaced."""
    s = state_of(e)
    if s == OTHERWISE:
        return None
    return f"New direction, {FLAG[0].lower()}{FLAG[1:]}" if s == "open" else f"Customer's answer, now in {e['cleared'].get('name') or 'the amendment'}"


def line(e):
    """The one line, or "" when an amendment replaced it."""
    first = lead(e)
    return f"{first} ({e['from'].get('words', '')}): {' '.join(e['text'].split())}" if first else ""


def in_words(rec, key):
    """For the readable files: "Not yet", "Yes: Amendment 0002", "No, Amendment 0002 says otherwise", or "" for an answer that changed nothing."""
    e = of_answer(rec, key)
    if e is None:
        return ""
    name = (e.get("cleared") or {}).get("name") or "the amendment"
    return {"open": "Not yet", IN: f"Yes: {name}", OTHERWISE: f"No, {name} says otherwise"}[state_of(e)]


def by_requirement(rec):
    """{requirement id: [line]}: the setup document prints them under the requirement."""
    out = {}
    for e in _all(rec):
        if line(e):
            out.setdefault(e["place"].get("id", ""), []).append(line(e))
    return out
