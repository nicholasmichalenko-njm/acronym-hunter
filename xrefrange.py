"""Ranges and lists of cross-references for Copy Review's Cross-references (RF-1, 4.345.0; open item 270;
claude/stationkeeper-cross-references-direction.md, "References that hold, ranges, and fields by what they do", point 6).

A mention names two or more numbers under one label: "Tables 2-1 through 2-6", "Tables 2-1, 2-3, and 2-4", "Table 2-1 to
Table 2-6". Tables, figures, exhibits and sections. What is reported, one finding for a mention, the worst first:
  xref_range_ends   it runs backwards, its ends are of two kinds, or it names a number (or passes one) that is not there
  xref_range        not every number is a live cross-reference
  xref_range_word   joined another way than the Rules row says ("through", his pick 2026-12-23 22:38 MT), or one label
                    ("Table") before two numbers
A live number is read by its target, not by what it shows (that one is Out of date on its own). A range one of whose
references is broken waits until that is fixed.

mentions(text, have, join) -> [mention]     {"start", "end", "label", "plural", "again", "own", "items": [[number, ...]], "joins"}
                                      a number: {"n", "kind", "a", "b"}; an item of two numbers is a range
judge(m, text, live, nums, join, on) -> None or {"rule", "why", "fix", "will", "points", "parts"}
Rules only (No AI); no Qt; nothing leaves the PC."""
import re

import techlater as TL
import xrefcheck as XK

ENDS, LINKS, WORD = "xref_range_ends", "xref_range", "xref_range_word"
THROUGH, TO, EN_DASH = "through", "to", "En dash"
JOINS = (THROUGH, TO, EN_DASH)
_D = "\\-\u2010-\u2013"
_LABEL = r"(?:Figures?|Figs?\.?|Tables?|Exhibits?|Sections?)"
_HEAD = re.compile(rf"\b({_LABEL})\s+", re.I)
_NUM = re.compile(rf"(?:[A-Z][.{_D}]?)?\d+(?:[.{_D}]\d+)?")
_SEC = re.compile(r"\d+(?:\.\d+)*")


def _thru(join=""):
    """A range's words as people write them, and the Rules row's own word or mark (4.349.0)."""
    own = "" if join in JOINS or not join else re.escape(join)
    words, marks = (own + "|" if own and join[0].isalpha() else ""), (own + "|" if own and not join[0].isalpha() else "")
    return re.compile(rf"(?:\s+({words}through|thru|to)\s+|\s*({marks}[{_D}])\s*)(?:({_LABEL})\s+)?", re.I)


_THRU = _thru()
_LIST = re.compile(r"\s*,\s*(?:(and|or)\s+)?|\s+(and|or|&)\s+", re.I)
_OWN = re.compile(r"\b(?:from|between)\s+(?:the\s+)?$", re.I)             # Chicago: these take their own word
_WEIGH = re.compile(r"\b(?:compar|relat|trac|map|match|link|tie)\w*\s+(?:the\s+)?$", re.I)   # "Compare Table 2-1 to Table 2-6"
_ELSEWHERE = re.compile(r"\s*(?:of|in)\b", re.I)
MOST = 50                                                                 # a wider span than this is not counted through


def kind_of(word):
    w = word.lower()
    return next(k for k in ("Figure", "Table", "Exhibit", "Section") if k.lower().startswith(w.rstrip("s.")))


def _plural(word):
    return word.lower().rstrip(".").endswith("s")


def _norm(n):
    return re.sub(f"[{_D}]", "-", n)


def _stem(n):
    m = re.match(r"(.*?)(\d+)$", n)
    return m.group(1), m.group(2)


def _order(n):
    """Reading order: 2-1 before 2-6 before 3-1; the appendix's A-1 after every number."""
    return [(1, 0, x) if x.isalpha() else (0, int(x), "") for x in re.findall(r"[A-Z]|\d+", n)]


# ------------------------------------------------------------------ reading
def _number(kind, text, at):
    """The whole number at a place, or None ("2-1a" is none: it is not read by half)."""
    m = (_SEC if kind == "Section" else _NUM).match(text, at)
    return m if m and not re.match(r"\w", text[m.end():]) else None


def _next(text, pos, first, kind, plural, own, have, thru=_THRU, word_=""):
    """The next number of a mention that has read up to pos: (joined by, number) or None. joined by: a range word ("to",
    "-"), or "," "and" "or" for a list."""
    chapters = bool(_stem(first["n"])[0])
    m = thru.match(text, pos)
    if m:
        label = m.group(3)
        k = kind_of(label) if label else kind
        num = _number(k, text, m.end())
        if num:
            word, n = (m.group(1) or m.group(2)).lower(), _norm(num.group())
            if label and not plural and word == "to" and (own or _WEIGH.search(text[:first["head"]])):
                return None                                # two references, each on its own
            if chapters and n.isdigit():                   # "Tables 2-1 to 6" is 2-1 to 2-6; "Table 2-1 - 40 hours" is not
                n = _stem(first["n"])[0] + n
                if n not in have.get(k, ()) or not (plural or word in ("through", "thru", word_)):
                    return None
            elif not (plural or label or word in ("through", "thru", word_)) and (n not in have.get(k, ()) or (m.group(2) and " " in m.group())):
                return None                                # "Add Table 3 to 9 volumes", "Table 3 - 4 shifts"
            return word, {"n": n, "kind": k, "a": num.start(), "b": num.end()}, bool(label)
    m = _LIST.match(text, pos)
    if m:
        num = _number(kind, text, m.end())
        word = (m.group(1) or m.group(2) or ",").lower()
        if num:
            n = _norm(num.group())
            if n not in have.get(kind, ()) and re.match(TL.UNIT_AFTER, text[num.end():]):
                return None                                # "Table 2-1 and 3-5 days"
            same = bool(_stem(n)[0]) if chapters else (plural and (word != "," or n in have.get(kind, ())))
            if same:                                       # "Table 2-1 and 40 hours", "Table 3 and 4 people" name one table
                return word, {"n": n, "kind": kind, "a": num.start(), "b": num.end()}, False
    return None


def mentions(text, have, join=THROUGH):
    """The mentions of two or more numbers in a paragraph. have: {kind: the numbers the draft's captions or headings show};
    join: the Rules row's joining word, read as one too."""
    out, pos, thru = [], 0, _THRU if join in JOINS else _thru(join)
    word_ = "through" if join in JOINS else join.lower()
    while True:
        h = _HEAD.search(text, pos)
        if h is None:
            return out
        pos, kind, plural = h.end(), kind_of(h.group(1)), _plural(h.group(1))
        num = _number(kind, text, h.end())
        if num is None:
            continue
        first = {"n": _norm(num.group()), "kind": kind, "a": num.start(), "b": num.end(), "head": h.start()}
        own = bool(_OWN.search(text[:h.start()]))
        items, joins, again, end = [[first]], [], False, num.end()
        both = XK._one(first["n"], plural, have.get(kind, ()))
        if len(both) > 1:                                  # "Tables 3-5" where the captions are 1, 2, 3
            items = [[dict(first, n=both[0]), dict(first, n=both[-1])]]
            joins.append(text[num.start() + len(both[0])])
        while True:
            got = _next(text, end, items[-1][-1] | {"head": h.start()}, kind, plural, own, have, thru, word_)
            if got is None:
                break
            word, n, label = got
            if word in (",", "and", "or", "&"):
                items.append([n])
            elif len(items[-1]) == 2:
                break
            else:
                items[-1].append(n)
            again = again or label
            joins.append(word)
            end = n["b"]
        pos = end
        if len(items) > 1 or len(items[0]) > 1:
            out.append({"start": h.start(), "end": end, "label": h.group(1), "kind": kind, "plural": plural, "again": again,
                        "own": own, "items": items, "joins": joins})


# ------------------------------------------------------------------ judging
def _say(ns, last="and"):
    return ns[0] if len(ns) == 1 else (f"{ns[0]} {last} {ns[1]}" if len(ns) == 2 else ", ".join(ns[:-1]) + f", {last} {ns[-1]}")


def _between(a, b):
    """The numbers after a and before b, when both are of one chapter."""
    (s, x), (t, y) = _stem(a), _stem(b)
    return [f"{s}{k}" for k in range(int(x) + 1, int(y))] if s == t and int(y) - int(x) < MOST else []


OWN_WORD = re.compile(r"(?!(?:and|or|thru)$)[^\W\d_](?:[^\W\d_ ]| (?! )){0,18}[^\W\d_]|[-\u2014/~:+>\u2192]{1,3}", re.I)   # 4.349.0: a joining word or mark of his own


def joined(join):
    """What stands between the ends of a range: a word with its spaces, a mark against the numbers (4.349.0)."""
    return "\u2013" if join == EN_DASH else f" {join} " if join[:1].isalpha() else join


def _parts(m, join):
    """The mention as Rules writes it: words, and numbers with their targets."""
    out = [{"text": f"{m['kind']}s "}]
    conj = next((w for w in m["joins"] if w in ("or", "and")), "and")
    for i, item in enumerate(m["items"]):
        if i:
            out.append({"text": f" {conj} " if len(m["items"]) == 2 else (f", {conj} " if i == len(m["items"]) - 1 else ", ")})
        for j, n in enumerate(item):
            if j:
                out.append({"text": joined(join)})
            out.append({"text": n["n"], "target": n["target"]})
    return out


def judge(m, text, live, nums, join=THROUGH, on=lambda _rule: True):
    """What is wrong with a mention, or None. live(a, b): (True, its target, or None for a broken one) for a number that is a
    cross-reference, (False, None) for a typed one. nums: {(kind, number): [target]}."""
    typed, missing, twice, wrong, other = [], [], [], [], []
    every = [n for item in m["items"] for n in item]
    for n in every:
        is_live, t = live(n["a"], n["b"])
        if is_live:
            if t is None:
                return None
            if t["label"] != n["kind"] and "Exhibit" not in (t["label"], n["kind"]):
                other.append(f"The words say {n['kind']}; {n['n']} is a {t['label'].lower()}.")
            n.update(target=t, n=t["number"] or n["n"], kind=t["label"])
            continue
        hits = nums.get((n["kind"], n["n"]), [])
        n["target"] = hits[0] if len(hits) == 1 else None
        typed.append(n["n"])
        if len(hits) != 1:
            (twice if hits else missing).append(n["n"])
    if len(missing) == len(every) and (m["kind"] == "Section" or _ELSEWHERE.match(text, m["end"])):
        return None                                        # another document's
    if m["kind"] == "Section" and _ELSEWHERE.match(text, m["end"]):
        return None
    what, fixable = m["kind"].lower(), not (missing or twice)
    for item in m["items"]:
        if len(item) < 2:
            continue
        a, b = item
        if a["kind"] != b["kind"]:
            wrong.append(f"It starts at a {a['kind'].lower()} and ends at a {b['kind'].lower()}.")
            fixable = False
        elif _order(b["n"]) == _order(a["n"]):
            wrong.append(f"It starts and ends at the same {what}.")
            fixable = False
        elif _order(b["n"]) < _order(a["n"]):
            wrong.append(f"It runs backwards: {a['n']} comes after {b['n']}.")
            item.reverse()
        if a["kind"] == b["kind"]:
            missing += [n for n in _between(item[0]["n"], item[1]["n"]) if (a["kind"], n) not in nums]
    if other and not wrong:
        wrong, fixable = other, False
    if missing:
        ns = list(dict.fromkeys(missing))
        wrong.append(f"The draft has no {what} {_say(ns[:6], 'or')}" + (f" (and {len(ns) - 6} more)." if len(ns) > 6 else "."))
        fixable = False
    if twice:
        wrong.append(f"More than one {what} is numbered {_say(twice)}.")
    links = []
    if typed:
        some = "Typed by hand" if len(typed) == len(every) else f"Only part of it is linked: {_say(typed)} {'is' if len(typed) == 1 else 'are'} typed by hand"
        links.append(some + ", so it will not follow when the numbers change.")
    words, thru = [], [w for w in m["joins"] if w not in (",", "and", "or", "&")]
    keep = join
    if m["own"]:
        keep = TO                                          # "from Tables 2-1 to 2-6": the word goes with from
    elif any(w != ("\u2013" if join == EN_DASH else join.lower()) for w in thru):
        words.append(f"Rules joins a range with {'an en dash' if join == EN_DASH else chr(8220) + join + chr(8221)}.")
    if not m["plural"] and not m["again"]:
        words.append(f"More than one number takes the plural, {m['kind']}s.")
    said = [(ENDS, wrong), (LINKS, links), (WORD, words)]
    rule = next((r for r, w in said if w and on(r)), None)
    if rule is None:
        return None
    parts = _parts(m, keep)
    will = "".join(p["text"] for p in parts)
    return {"rule": rule, "why": " ".join(x for r, w in said if on(r) for x in w), "will": will if fixable else "",
            "fix": (("Link every number: " if typed else "Write it as ") + will) if fixable else "Correct it in Word",
            "points": "; ".join(n["target"]["text"] if n["target"] else f"{n['n']} (not found)" for n in every),
            "parts": parts if fixable else []}


def said(v):
    """His own joining word as the Rules row says it, with its example."""
    return f"with {v} (Tables 2-1{joined(v)}2-6)"


def own_word(t):
    """A joining word or mark of his own as Rules keeps it, None when it cannot join a range (his words of 2026-12-24: "change
    through to a word or - or something")."""
    return "En dash" if t == "\u2013" else t if OWN_WORD.fullmatch(t) else None
