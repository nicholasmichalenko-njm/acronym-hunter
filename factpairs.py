"""Two volumes that give different numbers for the same thing (4.362.0, FE-1, open item 294; claude/stationkeeper-little-used-
features-direction.md, "Facts and Numbers, every place a fact is stated"; his card of 2026-12-27: "Show both, and I pick the
right one"). Nothing has to be on the wall first.

A count is a whole number and the words it counts: "142 cleared staff", "four ground station sites". Digits and spelled-out
numbers count alike. Years, references, percents, money, measures and lengths of time, ranges and names that hold a number
(Level 3 engineers) are not counts. Two volumes are a pair when their newest drafts give different numbers for the same
counted words and neither gives the other's number. A fact on the wall that already finds both places is not listed here.

counts(text) -> [{"key", "words", "n", "as", "sentence"}]      text: paragraphs, one a line
pairs(rec, parts) -> [{"key", "words", "sides": [side, side], "pair"}]   parts: walloftruth.read_drafts(...)["paras"]
    side: {"n", "as", "volumes", "volume", "section", "sentence", "words"}
use(rec, pair, i) -> Use This: the number of side i goes on the wall as a Number fact. Returns its id
both_right(rec, pair) -> kept for that pair of numbers; another number is asked again
Standard library only; rules only (No AI); nothing leaves the PC."""
import hashlib
import re

import numwords as NW
import walloftruth as WT

_DIGITS = re.compile(r"(?<![\w.$,/:#\u2013\u2014-])(?:\d{1,3}(?:,\d{3})+|\d+)(?![\w%]|[.,/:\u2013\u2014-]\w|\s*%|\s+percent\b)", re.I)
_RANGE = re.compile(r"\d\s*(?:to|or|and|through)\s*$", re.I)
_STOP = WT._STOP | set("""about above across additional after all also any be been before being below between both but can could did do does
    during each every few fewer had has have if including into its less may might more most must not off onto other per plus should since so
    some such than their them then there these they this those through under until upon via when where which while who whose will
    within without would million billion trillion thousand hundred dozen percent""".split())
# a number with one of these is a length of time or a measure, not a count of things
_MEASURES = set("""second seconds minute minutes hour hours day days week weeks month months quarter quarters year years decade decades time
    times shot kg g mg lb lbs pound pounds ton tons tonne tonnes m cm mm km ft foot feet inch inches in mile miles nmi yard yards acre acres
    l liter liters gallon gallons w kw mw gw watt watts v kv volt volts a amp amps hz khz mhz ghz db dbm bit bits kb mb gb tb gbps mbps
    byte bytes k c f degree degrees psi pa kpa mpa n kn nm um sq square cubic dollar dollars cent cents point points page pages""".split())
_NAMED = set("""level levels type types tier tiers block class grade category group stage building room suite lot task option increment day week
    month year version revision rev part no no. number clin cdrl slin iso release build mark model gate sprint wave""".split())
_ALIKE = set("staff personnel people crew aircraft spacecraft equipment hardware software men women children analyses".split())
# plural words that usually stand before the thing counted ("12 systems engineers")
_BEFORE = set("systems operations sales logistics communications electronics avionics analytics robotics physics graphics metrics".split())


def _plural(w):
    low = w.lower()
    return low in _ALIKE or bool(re.fullmatch(r"[A-Z]{2,}s", w)) or (len(low) > 3 and low.endswith("s") and not low.endswith(("ss", "us", "is", "'s", "’s")))


def _single(w):
    low = w.lower()
    if low in _ALIKE or not _plural(w):
        return low
    if low.endswith("ies") and len(low) > 4:
        return low[:-3] + "y"
    return low[:-2] if low.endswith(("sses", "xes", "ches", "shes", "oes")) and low != "shoes" else low[:-1]


def _counted(rest, n):
    """The words a number counts, from what follows it: up to the last of the first plural words together. [] when it counts
    nothing that can be named."""
    got, open_, m = [], True, re.match(r"\s*\(\d[\d,]*\)", rest)
    for raw in rest[m.end() if m else 0:].split()[:6]:
        w = raw.rstrip(".,;:!?)\"”")
        if not re.fullmatch(r"[A-Za-z][A-Za-z'’/&-]*", w) or w.lower() in _STOP:
            break
        got.append(w)
        if w != raw:
            break
    else:
        open_ = len(rest.split()) <= 6
    head = next((i for i, w in enumerate(got[:5]) if _plural(w) and not (w.lower() in _BEFORE and i + 1 < len(got))), None)
    if head is None:                                     # no plural: an acronym (15 FTE), or one of something, at the phrase's end
        if not got or len(got) > 3 or not open_ or not (n == "1" or re.fullmatch(r"[A-Z]{2,}", got[-1])):
            return []
        head = len(got) - 1
    while head + 1 < len(got) and _plural(got[head + 1]):
        head += 1
    out = got[:head + 1]
    return [] if {out[0].lower(), out[-1].lower()} & _MEASURES else out


def _named(before):
    """Whether the word before a number makes it part of a name or a reference (Level 3, ISO 9001, Table 4)."""
    if WT._REFERS.search(before) or _RANGE.search(before):
        return True
    m = re.search(r"(\S+)\s+$", before)
    if m is None or m.group(1)[-1] in ".,;:!?)":
        return False
    w = m.group(1).strip("(\"“")
    return w.lower() in _NAMED or (w[:1].isupper() and bool(before[:m.start()].strip()))


def counts(text):
    out = []
    for para in (text or "").split("\n"):
        for s in WT.sentences(para):
            found = [(a, b, n, s[a:b]) for a, b, n in NW.spelled(s)]
            found += [(m.start(), m.end(), m.group(0).replace(",", ""), m.group(0)) for m in _DIGITS.finditer(s)]
            for a, b, n, w in sorted(found):
                if WT._aside(s, w, a) or _named(s[:a]):
                    continue
                if a == 0 and w[0].isdigit() and re.match(r"\s+[A-Z][a-z]", s[b:]):
                    continue                             # a typed heading: 3 Management Approach
                words = _counted(s[b:], n)
                if words:
                    out.append({"key": " ".join([*(x.lower() for x in words[:-1]), _single(words[-1])]),
                                "words": " ".join(words), "n": n, "as": w, "sentence": s[:600]})
    return out


def _kept(key, a, b):
    return hashlib.sha1("|".join(["pair", key, *sorted((a, b))]).encode("utf-8")).hexdigest()[:12]


def _on_wall(rec, sides):
    """Whether a number on the wall already stands beside these words in both sentences: the check of the drafts has them."""
    for t in WT.items(rec):
        want = WT.norm_number(t["value"]) if t.get("kind") in ("Number", "Fact") else ""
        if want and all(any(n == s["n"] for ph in t.get("context", []) for n, _w in WT._near_numbers(s["sentence"], ph, want)) for s in sides):
            return True
    return False


def pairs(rec, parts):
    by = {}                                              # {counted words: {volume: {number: its first place}}}
    for vol, secs in parts:
        for sec, text in secs.items():
            for c in counts(text):
                by.setdefault(c["key"], {}).setdefault(vol, {}).setdefault(c["n"], dict(c, volume=vol, section=sec))
    ignored = set(rec.data.get("truth_ignored", []))
    out = {}
    for key, vols in by.items():
        names = list(vols)
        for i, v1 in enumerate(names):
            for v2 in names[i + 1:]:
                if vols[v1].keys() & vols[v2].keys():
                    continue
                for a, b in ((x, y) for x in vols[v1].values() for y in vols[v2].values()):
                    k = _kept(key, a["n"], b["n"])
                    if k in ignored or _on_wall(rec, (a, b)):
                        continue
                    row = out.setdefault(k, {"key": key, "words": a["words"], "pair": k, "sides": [dict(a, volumes=[]), dict(b, volumes=[])]})
                    for s in (a, b):
                        side = next(x for x in row["sides"] if x["n"] == s["n"])
                        if s["volume"] not in side["volumes"]:
                            side["volumes"].append(s["volume"])
                    break
    return list(out.values())


def use(rec, pair, i, who=None):
    side = pair["sides"][i]
    value = side["as"] if side["as"][0].isdigit() else side["n"]
    words = list(dict.fromkeys(s["words"] if s["words"].isupper() else s["words"].lower() for s in pair["sides"]))
    label = max(words, key=len)
    return WT.add(rec, label[:1].upper() + label[1:], value, "Number", words,
                  source=", ".join(x for x in (side["volume"], side["section"]) if x), who=who)


def both_right(rec, pair):
    return WT.ignore(rec, pair["pair"])
