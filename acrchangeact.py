"""What a line on Changes says once it is decided, and what it offers (4.180.0, step DC4 of the Acronyms drafts design;
his card P4, 2026-12-11 11:15 MT: "On Changes, where it is shown").

dress(ws, s, volume, rows, listed, customer, custlist) -> the rows of acrbydraft.rows, each with
    "shown"    the sentence for the line: what changed, then what was decided (Added to the list with its meaning, Not a
               term, Left out always; Kept on the list or Taken out of the list for a Gone term; what the list now says
               for a meaning)
    "acts"     the actions the line offers, by name (TAKE, KEEP, WHERE, FIRST)
    "meanings" for Meaning differs: [(meaning, where it is from, whether Use this one is offered)], the list's last
    "place"    True when the term's place in the draft can be shown beside the list
A line whose meaning was settled here stays, saying what the list now says. Nothing is ticked or marked done: a New
line's decision is the term's own state (one state with Decide), and the two that have no state of their own (Keep, and
a meaning used) are kept with the effort for the reading they were made on (workspace "acr_change_acts").
keep(ws, volume, term) / took_out(ws, volume, term) / used(ws, volume, term, meaning) record those.
Rules only (No AI); nothing leaves the PC."""
import acrbydraft as BD
import acrchecks as AK

KEY = "acr_change_acts"            # {volume: {"of": the newest reading's version or time, "acts": {term: {...}}}}
TAKE, KEEP, WHERE, FIRST = "Take out of the list", "Keep", "Show where it was", "Open on First use"
USE = "Use this one"
PLACED = (AK.NEW, AK.DIFFER, AK.MOVED)


def _of(ws, volume):
    h = AK.history(ws, volume)
    return str(h[-1].get("version") or h[-1].get("at") or "") if h else ""


def acts(ws, volume):
    """{term: {"gone": "kept" or "out", "meaning": text}} recorded on this volume's newest reading."""
    if getattr(ws, "get", None) is None:                 # no effort open, or a folder that keeps no settings
        return {}
    e = (ws.get(KEY, {}) or {}).get(volume) or {}
    return dict(e.get("acts") or {}) if e.get("of") == _of(ws, volume) else {}


def _note(ws, volume, term, key, value):
    all_ = dict(ws.get(KEY, {}) or {})
    mine = acts(ws, volume)
    e = dict(mine.get(term) or {})
    if value is None:
        e.pop(key, None)
    else:
        e[key] = value
    mine[term] = e
    all_[volume] = {"of": _of(ws, volume), "acts": {t: x for t, x in mine.items() if x}}
    ws.set(KEY, all_)
    return e


def keep(ws, volume, term):
    return _note(ws, volume, term, "gone", "kept")


def took_out(ws, volume, term):
    return _note(ws, volume, term, "gone", "out")


def used(ws, volume, term, meaning):
    return _note(ws, volume, term, "meaning", meaning)


def left_out():
    """The terms left out always, on this PC."""
    try:
        return __import__("exclusionlists").leaves_out()          # 4.189.0 (EL2): both tabs of the shared workbook
    except Exception:  # noqa: BLE001  that list could not be read: the term's own state still says
        return set()


def decision(s, term, listed, skipped=None):
    """What was decided about a term a draft brought, in the line's words; "" while it is still to decide."""
    import acrpages as AG
    d = (getattr(s, "results", None) or {}).get(term) if s is not None else None
    if d is None:
        return ""
    if term in (left_out() if skipped is None else skipped):
        return "Excluded."                                  # 4.192.0 (EL3): was Left out always
    state = AG.state_of(d)
    if state == "not":
        return "Not a term."
    if state == "tied":
        of = d.get("plural_of") or d.get("form_of") or d.get("part_of")
        return f"Kept as a form of {of}."
    if state == "list" and d.get("from_drafts"):
        m = " ".join(str(listed.get(term) or d.get("list_definition") or "").split())
        return f"Added to the list: {m}." if m else "Added to the list, with no definition yet."
    return ""


def others(ws, volume, term):
    """The other drafts whose newest reading still uses the term."""
    return [v for v in AK.volumes(ws) if v != volume
            and term in ((AK.history(ws, v) or [{}])[-1].get("terms") or {})]


def _customer_uses(s, term, customer):
    import draftvols as DV
    d = (getattr(s, "results", None) or {}).get(term) or {}
    return bool(customer.get(term)) or any(x and not str(x).startswith(DV.FROM) for x in d.get("locations") or [])


def meanings(term, cur, listed, customer, custlist):
    """[(meaning, where it is from, offered)] for a Meaning differs line: the draft's, the customer's, then the list's."""
    mine = " ".join(str(listed.get(term) or "").split())
    out, seen = [], {AK._norm(mine)} if mine else set()
    e = ((cur or {}).get("terms") or {}).get(term) or {}
    found = [(f, "This draft writes it so") for f in e.get("spelled_as") or []]
    found += [(m, says) for m, says in custlist.get(term) or [] if m]
    found += [(c, "The customer's documents") for c in customer.get(term) or [] if c]
    for text, where in found:
        n = AK._norm(text)
        if not n or n in seen:
            continue
        seen.add(n)
        out.append((" ".join(str(text).split()), where, bool(mine) or term in listed))
    if mine:
        out.append((mine, "The list's definition", False))
    return out


def dress(ws, s, volume, rows, listed=None, customer=None, custlist=None):
    listed, customer, custlist = listed or {}, customer or {}, custlist or {}
    done = acts(ws, volume)
    h = AK.history(ws, volume) if ws is not None else []
    cur = h[-1] if h else {}
    out = [dict(r) for r in rows]
    skipped = left_out() if any(r["kind"] == AK.NEW for r in out) else set()
    have = {(r["kind"], r["term"]) for r in out}
    for t, e in done.items():                              # a meaning settled here: its line stays and says so
        if e.get("meaning") and (AK.DIFFER, t) not in have and t in (cur.get("terms") or {}):
            out.append({"volume": volume, "kind": AK.DIFFER, "term": t, "said": "Meanings differed.", "at": cur.get("at", ""),
                        "file": cur.get("file", ""), "first": False, "head": BD.HEAD_OF[AK.DIFFER]})
    for r in out:
        k, t = r["kind"], r["term"]
        r["shown"], r["acts"], r["meanings"] = r["said"], [], []
        r["place"] = k in PLACED and bool(((cur.get("terms") or {}).get(t) or {}).get("text"))
        if k == AK.NEW:
            said = decision(s, t, listed, skipped)
            if said:
                r["shown"] = r["said"].split(" Not in the list yet")[0] + " " + said
                r["decided"] = True
        elif k == AK.GONE:
            lead = r["said"].split(" It comes off")[0]
            gone = (done.get(t) or {}).get("gone")
            r["acts"] = [WHERE]
            if t not in listed:
                r["shown"] = lead + (" Taken out of the list." if gone == "out" else "")
                continue
            still = others(ws, volume, t) + (["the customer's documents"] if _customer_uses(s, t, customer) else [])
            if still:
                r["shown"] = lead + " Still used in " + ", ".join(still[:-1]) + (" and " if len(still) > 1 else "") + still[-1] + "."
            elif gone == "kept":
                r["shown"], r["acts"] = lead + " Kept on the list.", [TAKE, WHERE]
            else:
                r["shown"], r["acts"] = lead + " No draft uses it any more.", [TAKE, KEEP, WHERE]
        elif k == AK.DIFFER:
            r["meanings"] = meanings(t, cur, listed, customer, custlist)
            now = (done.get(t) or {}).get("meaning")
            if now:
                r["shown"] = r["said"] + f" The list now says {now}."
        elif k == AK.MOVED:
            r["acts"] = [FIRST]
    order = [hd for hd, _k in BD.HEADS]
    return sorted(out, key=lambda r: order.index(r["head"]))
