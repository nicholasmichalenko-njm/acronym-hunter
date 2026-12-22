"""Keep part of a find as the term (4.96.0; Nicholas 2026-11-24 15:41: "I need to be able to also split an item found
even though the item found isn't wrong. For example, OPGA-8 is accurately found but I just want OPGA to save as an
acronym."; claude/stationkeeper-acronyms-keep-part-of-a-find-direction-2026-11-24.md).

The reading is right, and only a part of it is the term. The part is kept as the term; the find as written is tied to
it and is not offered again in this effort. Nothing new is kept for that tie: it is the effort's forms record (3.34.1,
session.forms: FY27 is written as FY plus a number), so the find stays found, its places and uses count for the part,
and it is never a row of its own in the lists you submit.

What is new is the answer for the same pattern, asked once: "Also keep OPGA from OPGA-12, OPGA-3?". It is kept with the
effort beside the joined-term answers of 4.30.8 (rules_extra["keep"] = {part: {"tail": "-#", "all": True or False}})
and holds on every later scan: the same letters, then a hyphen and a number, read as the part (apply, after each scan).

Rules only (No AI). Standard library only; nothing leaves the PC."""
import re

KEY = "keep"
TAIL = "-#"                                      # the one pattern: the part, then a hyphen and a number
_PIECE = re.compile(r"[A-Za-z&]+|\d+|[^A-Za-z0-9&]+")


def pieces(term):
    """The find as its pieces, in order: [(text, start, end, True when it can be kept)]. Letters, numbers and the marks
    between them are pieces of their own (OPGA | - | 8; FY | 27); a piece with a letter or a number can be picked
    (SF5, 4.167.4; his words 2026-12-08: "T2MDS ... I need to be able to keep only T2"); the part kept holds a letter."""
    return [(m.group(0), m.start(), m.end(), any(c.isalnum() or c == "&" for c in m.group(0))) for m in _PIECE.finditer(term or "")]


def can_keep(term):
    """True when the find has a part that could be kept: two letters or numbers or more, one a letter. SF6 (4.167.4;
    his words 2026-12-08: "IT / was read as ITs ... I want to correct it and keep only IT"): a find of one piece too,
    the part typed."""
    t = str(term or "")
    return sum(c.isalnum() for c in t) >= 2 and any(c.isalpha() for c in t)


def lead(term):
    """The pieces picked when the choice opens: the letters in front, up to the first number ([indexes] in pieces)."""
    out = []
    for i, (text, _a, _b, keepable) in enumerate(pieces(term)):
        if text.isdigit():
            break
        if keepable:
            out.append(i)
    return out


def part_of(term, picked):
    """The part the picked pieces spell: from the first picked piece to the last, as written (GSFC-STD of
    GSFC-STD-7000). "" when nothing is picked or everything is."""
    ps = pieces(term)
    idx = sorted(i for i in picked if 0 <= i < len(ps) and ps[i][3])
    if not idx:
        return ""
    part = term[ps[idx[0]][1]:ps[idx[-1]][2]]
    return "" if part == term or not any(c.isalpha() for c in part) else part


def parts_each(term, picked):
    """KE1 (his words 2026-12-21 16:42 MT: "sometimes it find something like LH MLG but I can't keep both as separate. I
    can only keep one at a time. I need to be able to keep both as separate if I choose while not choosing to keep LH MLG
    as one"): the picked pieces as separate parts, split where a mark (a space, a slash, a hyphen) stands between them;
    pieces side by side stay one part (T2 of T2MDS). Only parts with a letter; [] when fewer than two."""
    ps = pieces(term)
    idx = sorted(i for i in set(picked) if 0 <= i < len(ps) and ps[i][3])
    runs = []
    for i in idx:
        if runs and runs[-1][-1] == i - 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    out = []
    for r in runs:
        p = term[ps[r[0]][1]:ps[r[-1]][2]]
        if any(c.isalpha() for c in p) and p != term and p not in out:
            out.append(p)
    return out if len(out) >= 2 else []


def typed_part(term, text):
    """SF5 (4.167.4): a part typed in, as written in the find ("" when it is not in it, is all of it, or has no letter)."""
    text = "".join(str(text or "").split())
    return text if text and text != term and text in (term or "") and any(c.isalpha() for c in text) else ""


def _rules(s):
    return dict((getattr(s, "rules_extra", None) or {}).get(KEY) or {})


def _set_rules(s, rules):
    extra = dict(getattr(s, "rules_extra", None) or {})
    if rules:
        extra[KEY] = rules
    else:
        extra.pop(KEY, None)
    s.rules_extra = extra


def _like(part):
    return re.compile("^" + re.escape(part) + r"-\d+$")


def patterned(find, part):
    """True when the find is the part, then a hyphen and a number: the one pattern the question is asked for."""
    return bool(part and _like(part).match(find or ""))


def _open(s, t, d):
    """A find nobody has decided: not in the list, not Not a term, not tied to another term."""
    import acrpages as AG
    return AG.state_of(d) == "decide" and t not in (getattr(s, "forms", None) or {})


def alike(s, find, part):
    """The other finds of the same pattern still to decide (OPGA-12, OPGA-3 for OPGA-8), in reading order of the name."""
    if not patterned(find, part):
        return []
    rx = _like(part)
    got = [t for t, d in (s.results or {}).items() if t != find and rx.match(t) and _open(s, t, d)]
    return sorted(got, key=lambda t: (len(t), t))


def places(s, terms):
    """How many places the finds are written in, over the effort."""
    return sum(len((s.results.get(t) or {}).get("locations") or []) for t in terms)


def answer(s, part):
    """The remembered answer for the part's pattern: True (every one), False (just the ones said) or None (not asked)."""
    r = _rules(s).get(part)
    return None if not isinstance(r, dict) or "all" not in r else bool(r["all"])


def question(part, others, n_places):
    """The one question, asked once for a pattern."""
    names = ", ".join(others[:3]) + ("..." if len(others) > 3 else "")
    return f"Also keep {part} from {names} ({n_places} more place{'' if n_places == 1 else 's'})?"


def keep(s, find, part, every=None):
    """The part is the term; the find as written is tied to it. every: the answer to the question (True: every find of
    the pattern, now and on later scans; False: just this one; None: not asked, nothing remembered).
    Returns (the finds tied now, a function that takes it all back)."""
    part = " ".join((part or "").split())
    if not find or not part or part == find or part not in find or find not in (s.results or {}):
        return [], None
    was_rules = _rules(s)
    was_forms = dict(getattr(s, "forms", None) or {})
    was_status = {t: d.get("status") for t, d in s.results.items()}
    todo = [find] + (alike(s, find, part) if every else [])
    import acrsought as SO                          # 4.297.0 (FP-A): the part is boxed wherever it is written, at once
    unseek = SO.seek(s, part, todo)
    SO.set_loose(s, find, False)
    tied = [t for t in todo if s.set_form(t, part)]
    if every is not None and patterned(find, part):
        rules = _rules(s)
        rules[part] = {"tail": TAIL, "all": bool(every)}
        _set_rules(s, rules)
    s.save()

    def back():
        for t in tied:
            if t in was_forms:
                s.set_form(t, was_forms[t])
            else:
                s.clear_form(t)
                if t in s.results and was_status.get(t):
                    s.results[t]["status"] = was_status[t]
        _set_rules(s, was_rules)
        unseek()
        s.save()
        return len(tied)
    return tied, back


def keep_each(s, find, parts):
    """KE1: each part is its own find to decide, and the find as written is not kept as one term: it is tied to the first
    part (as keep does), and every other part is found where the find is. Returns (the parts kept, a function that takes
    it all back)."""
    parts = [" ".join(str(p or "").split()) for p in (parts or [])]
    parts = [p for i, p in enumerate(parts) if p and p != find and p in (find or "") and p not in parts[:i]]
    rec = (s.results or {}).get(find)
    if len(parts) < 2 or rec is None:
        return [], None
    was = rec.get("status")
    tied, back_first = keep(s, find, parts[0])
    if not tied:
        return [], None
    locs = list(rec.get("locations") or [])
    made, grew, unseek = [], {}, []
    import acrsought as SO
    for p in parts[1:]:
        have = s.results.get(p)
        if have is None:
            item = dict(rec)
            for k in ("form_of", "alt_of", "plural_of", "part_of", "selected_definition", "excluded", "effort", "known",
                      "from_forms", "list_definition"):
                item.pop(k, None)
            item.update(locations=list(locs), definitions=[], manual=True, kept_from=find)
            if was:
                item["status"] = was                      # the find's own, from before it was tied
            s.results[p] = item
            s.manual_items[p] = dict(item)
            made.append(p)
        else:
            grew[p] = list(have.get("locations") or [])
            have["locations"] = list(dict.fromkeys(grew[p] + locs))
        unseek.append(SO.seek(s, p, [find]))         # 4.297.0 (FP-A): and wherever else it is written
    s.save()

    def back():
        for fn in reversed(unseek):
            fn()
        for p in made:
            s.results.pop(p, None)
            s.manual_items.pop(p, None)
        for p, old in grew.items():
            if p in s.results:
                s.results[p]["locations"] = old
        back_first()
        s.save()
        return len(parts)
    return parts, back


def apply(s):
    """After every scan, before the forms are applied: each find of a pattern the person answered Yes for (OPGA-15,
    new in this scan) is tied to its part, unless it has been decided by itself. Returns how many were tied."""
    rules = {p: r for p, r in _rules(s).items() if isinstance(r, dict) and r.get("all")}
    if not rules:
        return 0
    forms = dict(getattr(s, "forms", None) or {})
    n = 0
    for part in rules:
        rx = _like(part)
        for t, d in (s.results or {}).items():
            if t in forms or not rx.match(t):
                continue
            if d.get("excluded") or d.get("effort") or d.get("plural_of") or d.get("part_of"):
                continue                                   # decided by itself: that decision stands
            forms[t] = part
            n += 1
    if n:
        s.forms = forms
    return n


def found_as(s, term, key=None):
    """The finds kept as this term (its forms), as written: on the page key, or over the effort."""
    import acrpages as AG
    out = []
    for t, base in (getattr(s, "forms", None) or {}).items():
        if base != term or t not in (s.results or {}):
            continue
        locs = (s.results[t].get("locations") or [])
        if key is None or any(AG.place_of(l) == key for l in locs):
            out.append(t)
    return sorted(out, key=lambda t: (len(t), t))


def reads(s):
    """For the check of our drafts: a function that gives the term a word reads as in this effort (OPGA for OPGA-8, by
    a tie or by the pattern), or "" when it reads as itself."""
    forms = dict(getattr(s, "forms", None) or {})
    rules = [(p, _like(p)) for p, r in _rules(s).items() if isinstance(r, dict) and r.get("all")]
    inside = {}                                            # 4.297.0 (FP-A): JovMon, Not a term, holds a use of its part Jov
    import acrsought as SO
    for t, finds in SO.terms(s).items():
        for f in finds:
            if not SO.listed(s, f):
                inside.setdefault(f, t)

    def as_(word):
        if word in forms:
            return forms[word]
        if word in inside:
            return inside[word]
        for part, rx in rules:
            if rx.match(word):
                return part
        return ""
    return as_


def split_pieces(term):
    """4.188.1 (his words, 2026-12-15: "FAT/OAT could be one entry and FAT and OAT could be two more entries"): the pieces
    of a find split at a space (4.297.0: LH MLG), / and -, each with a letter and two characters or more, in order, none
    the find itself; in a find of several words an ordinary word in small letters is no piece."""
    out, words = [], " " in str(term or "").strip()
    for p in re.split(r"[\s/-]+", str(term or "")):
        if len(p) >= 2 and re.search(r"[A-Z]" if words else r"[A-Za-z]", p) and p != term and p not in out:
            out.append(p)
    return out
