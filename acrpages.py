"""Acronyms on the page, page by page (3.93.0; claude/stationkeeper-acronyms-two-tabs-3.93.md). The rules behind the On the
page tab: the pages (each place a scan found terms: a PDF page, a picture, a section of typed text) with the finds on
each and how many are left to decide; Page done marks (4.56.0: no longer made or read on the page; saved ones are left
in place); where each term sits in a picture's readings or
in a passage of typed text; which bar a selection gets (decide, part of a longer term, read with doubt, not found
before); the type of a term; Not a term with its way back. Rules only (No AI); nothing leaves the PC."""
import re

import inkbox as IB

import acrpage as P

DONE_KEY = "acronym_pages_done"
TYPES = (("Acronym", "A"), ("Abbreviation", "B"), ("Unit", "U"), ("Symbol", "S"))
COLORS = {"decide": "#E0A800", "list": "#16A34A", "doubt": "#C2410C", "sel": "#2E7BE0", "new": "#2E7BE0", "later": "#7C3AED", "skipped": "#94A3B8"}
_PAGE = re.compile(r"\(p\.(\d+)")


def _fold(t):
    import app_gui as A
    return A.fold(str(t or "")).casefold()


def A_fold(t):
    """Folded (accents, ligatures) but not case: SoH and SOH stay apart."""
    import app_gui as A
    return A.fold(str(t or ""))


def twins(terms):
    """SF1 (4.167.4): the terms that share their letters with another term, differing only in case (SoH, SOH). Each is
    marked only where written its own way; a term with no twin is found whatever its case (a picture reading)."""
    seen = {}
    for t in terms:
        seen.setdefault(_fold(t), set()).add(t)
    return {t for g in seen.values() if len(g) > 1 for t in g}


# ------------------------------------------------------------------ a term's state
def state_of(d):
    """decide, list (in the effort's list or known), not (Not a term) or tied (a plural, a form, part of a longer term)."""
    if d.get("excluded") or d.get("effort") == "Not a term":
        return "not"
    if d.get("plural_of") or d.get("form_of") or d.get("part_of"):
        return "tied"
    if d.get("effort") == "In the list" or d.get("known"):
        return "list"
    return "decide"


def left_out(d):
    """4.317.0: on an exclusion list, an ordinary word, or part of a word, and not in the effort's list. The scan keeps such
    a term as known, so state_of calls it "list"; the page and the card must not say it was added."""
    return bool(d.get("skipped_always") or d.get("excluded_here") or d.get("excluded_listed") or d.get("part_of_word")) \
        and d.get("effort") != "In the list"


def shown_state(d):
    """state_of as the page shows it: a term left out is "not", gray and only with Show Not a Term (his card 2026-12-23)."""
    st = state_of(d)
    return "not" if st == "list" and left_out(d) else st


def _real(t, d):
    return not str(t).startswith("[") and not d.get("tab") and "Not Scanned" not in str(d.get("category", ""))


def place_of(loc):
    """The page a location names (an OCR fix noted after it is the same page)."""
    return str(loc or "").split(" [OCR fix", 1)[0].strip()


# ------------------------------------------------------------------ the pages
def _order(key):
    from skqt.whereview import parse_loc
    name, _pg, para = parse_loc(key)
    m = _PAGE.search(key)
    return (name.casefold(), int(m.group(1)) if m else 0, para or 0, key.casefold())     # 4.187.7: Word passages in order


def pages(results, done=()):
    """Every page with finds, by file then page: {key, name, label, terms {term: state}, to_decide, done}."""
    from skqt.whereview import parse_loc
    by = {}
    for t, d in results.items():
        if not _real(t, d):
            continue
        st = state_of(d)
        for loc in d.get("locations") or []:
            by.setdefault(place_of(loc), {})[t] = st
    done = set(done or ())
    out = []
    for key in sorted(by, key=_order):
        name = parse_loc(key)[0]
        label = short(key[len(name):].strip().removeprefix("|").strip().strip("()") or name)   # 4.187.7: a draft's place
        terms = by[key]
        out.append({"key": key, "name": name, "label": label, "terms": terms,
                    "to_decide": sum(1 for s in terms.values() if s == "decide"), "done": key in done})
    return out


def short(label):
    """A place as the page list shows it: "section '1. SCOPE OF WORK', para 2-9" is 1. SCOPE OF WORK."""
    m = re.match(r"^section '(.*)'(, (?:list )?table)?, para [\d-]+$", label)    # 4.206.0: a list table too
    return (m.group(1) + (" (table)" if m.group(2) else "")) if m else label


def totals(pgs):
    left = [p for p in pgs if p["to_decide"] and not p["done"]]
    return {"to_decide": sum(p["to_decide"] for p in left), "pages_left": len(left),
            "pages_done": sum(1 for p in pgs if p["done"] or not p["to_decide"])}


def next_page(pgs, cur=None):
    """The next page (after cur, round to the start) with finds to decide that is not marked done; None when none is left."""
    keys = [p["key"] for p in pgs]
    k = keys.index(cur) + 1 if cur in keys else 0
    for p in pgs[k:] + pgs[:k]:
        if p["to_decide"] and not p["done"] and p["key"] != cur:
            return p["key"]
    return None


def done_set(ws):
    return set((ws.get(DONE_KEY, []) if ws is not None else []) or [])


def set_done(ws, key, on=True):
    s = done_set(ws)
    (s.add if on else s.discard)(key)
    if ws is not None:
        ws.set(DONE_KEY, sorted(s))
    return s


# ------------------------------------------------------------------ where a term sits
def spans(text, term, exact=False):
    """(start, end) of each place the term is written in the text as a whole word (not inside a longer word). exact
    (SF1, 4.167.4): only where it is written in the same case (a term with a twin that differs only in case)."""
    if not term or not text:
        return []
    if exact:
        return [(a, b) for a, b in spans(text, term) if text[a:b] == term or (b - a == len(term) and
                                                                             A_fold(text[a:b]) == A_fold(term))]
    ft, fx = _fold(term), _fold(text)
    if " " in ft.strip():                      # SF18 (4.168.1): words added from a selection match across line breaks
        cands = [(m.start(), m.end()) for m in re.finditer(r"\s+".join(re.escape(w) for w in ft.split()), fx)]
    else:
        cands, k = [], fx.find(ft)
        while k >= 0:
            cands.append((k, k + len(ft))); k = fx.find(ft, k + 1)
    out = []
    for a, b in cands:
        left = fx[a - 1] if a > 0 else " "
        right = fx[b] if b < len(fx) else " "
        if not (left.isalnum() or left == "&") and not (right.isalnum() or right == "&"):
            out.append((a, b))                 # a hyphen is a boundary: DC and RVM are found inside DC-RVM
        elif not (left.isalnum() or left == "&") and len(fx) == len(text) and _plural_at(text, b):
            out.append((a, b))                 # 4.23.1: RFPs marks RFP (the scan counts the plural as the term)
    return out


def _plural_at(text, b):
    """A lower-case s (or 's) closes a term written in capitals or digits at b: RFPs, CDRLs, the SOW's."""
    if b < 1 or not (text[b - 1].isupper() or text[b - 1].isdigit()):
        return False
    rest = text[b:b + 3]
    for tail in ("s", "'s", "\u2019s"):
        if rest.startswith(tail):
            after = text[b + len(tail):b + len(tail) + 1]
            return not (after.isalnum() or after == "&")
    return False


def _within(f, g):
    """f's place lies inside g's (a span in typed text, or a box on a picture)."""
    if "span" in f:
        return g["span"][0] <= f["span"][0] and f["span"][1] <= g["span"][1]
    return f["box"][0] >= g["box"][0] - 1 and f["box"][2] <= g["box"][2] + 1 and abs(f["box"][1] - g["box"][1]) < 4


def _as_part(f, finds, results):
    """4.96.0: a find kept as its part (FY27 as FY) whose part has no find of its own on that spot stands for the part
    there, so the part can be selected and decided on the page. It keeps how it is written (found_as)."""
    base = (results.get(f["term"]) or {}).get("form_of")
    if not base or base not in results or any(g["term"] == base and _within(g, f) for g in finds if g is not f):
        return f
    return dict(f, term=base, found_as=f["term"])


def cut(f, part):
    """f narrowed to its part (Jov of JovMon): the part's letters in typed text, its share of the width in a picture."""
    i, n = f["term"].find(part), max(1, len(f["term"]))
    if i < 0:
        return dict(f, term=part, cut=True)
    out = dict(f, term=part, cut=True)
    if "span" in f:
        a, b = f["span"]
        out["span"] = (a + i, a + i + len(part)) if b - a >= n else (a, b)
    if "box" in f:
        x0, y0, x1, y1 = f["box"]
        w = (x1 - x0) / n
        out["box"] = (x0 + i * w, y0, x0 + (i + len(part)) * w, y1)
    return out


def _split(finds, results):
    """4.297.0 (FP-A): a find that is Not a term, or tied to a part, gives its spot to the parts decided from it: each keeps
    its box there (in_find: the find it is in). A sought term is boxed only as it is written, capitals counting."""
    finds = [f for f in finds if not (results.get(f["term"]) or {}).get("sought") or f["term"] in " ".join(A_fold(f.get("line") or f["term"]).split())
             or f.get("drawn")]
    out, gone = list(finds), []
    for w in finds:
        d = results.get(w["term"]) or {}
        if not d.get("split") or state_of(d) not in ("not", "tied"):
            continue
        parts = [p for p in d["split"] if state_of(results.get(p) or {}) in ("list", "decide") and p in results]
        for p in parts:
            got = [g for g in out if g["term"] == p and g is not w and _within(g, w)]
            for g in got:
                out[out.index(g)] = dict(g, in_find=w)
            if not got:
                out.append(dict(cut(w, p), in_find=w))
        if parts:
            gone.append(id(w))
    key = (lambda x: (x["span"][0], -x["span"][1])) if finds and "span" in finds[0] else (lambda x: 0)
    return sorted([f for f in out if id(f) not in gone], key=key)


def resolve(finds, results, gone=()):
    """_resolve, with the finds taken out on this page (gone, acrgone; shown with Show Not a Term) beside it: they never
    hide or hold another find. Each says so (taken)."""
    return _resolve([f for f in finds if f.get("term") not in gone], results) + \
        [dict(f, taken=True) for f in finds if f.get("term") in gone]


def _resolve(finds, results):
    """Two terms on the same spot (DC inside DC-RVM): while the part is still to decide it stays, with the whole term
    behind it (drawn dashed: partly found); once the part is decided, the whole term takes the spot."""
    out = []
    finds = _split(finds, results)
    kept = lambda whole, part: (results.get(whole["term"]) or {}).get("form_of") == part["term"]   # 4.96.0 (acrkeep)
    finds = [_as_part(f, finds, results) for f in finds]
    for f in finds:
        outer = [g for g in finds if g is not f and len(g["term"]) > len(f["term"]) and _within(f, g) and not kept(g, f)]
        inner = [g for g in finds if g is not f and len(g["term"]) < len(f["term"]) and _within(g, f)]
        if any(kept(f, g) for g in inner):
            continue                           # 4.96.0: a find kept as its part: the part takes the spot
        if outer:
            if state_of(results.get(f["term"]) or {}) == "decide":
                out.append(dict(f, whole=max(outer, key=lambda g: len(g["term"]))))
            continue
        if any(state_of(results.get(g["term"]) or {}) == "decide" for g in inner):
            out.append(dict(f, behind=True))
            continue
        out.append(f)
    return out


def all_spans(text, terms):
    """Every place of every term in a passage, overlapping ones too: [{term, span, conf, line}] in reading order."""
    tw = twins(terms)
    out = [{"term": t, "span": (a, b), "conf": None, "line": text[a:b]} for t in terms for a, b in spans(text, t, t in tw)]
    return sorted(out, key=lambda x: (x["span"][0], -x["span"][1]))


def text_finds(text, terms):
    """The finds in a passage, longest term first, never overlapping: [(start, end, term)] in reading order."""
    taken, out = [], []
    tw = twins(terms)
    for t in sorted(terms, key=lambda x: (-len(x), x)):
        for a, b in spans(text, t, t in tw):
            if any(a < y and x < b for x, y in taken):
                continue
            taken.append((a, b)); out.append((a, b, t))
    return sorted(out)


def line_finds(lines, terms, gray=None):
    """The finds in a picture's readings: [{term, box, conf, line}] (the box is the term's part of the line; 4.138.2: on
    the term's own ink when the picture is given as grey levels, inkbox)."""
    out = []
    tw = twins(terms)
    for box, text, conf in lines:
        for t in terms:                        # every term on its own: two on one spot are resolved after
            for a, b in spans(text, t, t in tw):
                out.append({"term": t, "box": IB.tighten(gray, box, text, a, b), "conf": float(conf), "line": text})
    return out


def inside(box, area):
    x0, y0, x1, y1 = area
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return x0 <= cx <= x1 and y0 <= cy <= y1


DRAWN = "acr_drawn_boxes"        # SF18 (4.168.1): page key -> [[term, box]] for terms added from a box the reader did not read


def drawn(ws, key):
    """[{term, box}] added from a box on this page, kept with the effort."""
    try:
        got = (ws.get(DRAWN) or {}) if ws is not None else {}
    except Exception:  # noqa: BLE001
        return []
    return [{"term": t, "box": tuple(b), "conf": None, "line": t, "drawn": True} for t, b in got.get(key, [])]


def add_drawn(ws, key, term, box):
    if ws is None or not box:
        return
    got = dict(ws.get(DRAWN) or {})
    row = [term, [float(c) for c in box]]
    if row not in got.get(key, []):
        got[key] = list(got.get(key, [])) + [row]
        ws.set(DRAWN, got)


def with_drawn(finds, ws, key, here):
    """The finds, and a box for each term added from a box on this page that no reading of the page found there
    (his words 2026-12-09: "adding items I found don't update with a box to show what I selected")."""
    out = list(finds)
    for d in drawn(ws, key):
        if d["term"] in here and not any(f.get("term") == d["term"] and inside(f["box"], d["box"]) for f in finds):
            out.append(d)
    return __import__("acrfixbox").redrawn(out, ws, key)     # 4.316.0: a box he drew again


def line_part(box, text, area):
    """4.276.0: the words of one reading inside a box dragged: the words whose middle, by their share of the line's
    width, is inside (U.S. boxed in "U.S. - Listed ..."; pg boxed in "(see pg 1)", his words 2026-12-21 16:46 MT: "I just
    want it to grab pg"), as written from the first to the last; the whole reading when all are; "" when none."""
    x0, y0, x1, y1 = area
    if not y0 <= (box[1] + box[3]) / 2 <= y1:
        return ""
    per = (box[2] - box[0]) / max(1, len(text))
    words = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)
             if x0 <= box[0] + (m.start() + m.end()) / 2 * per <= x1]
    return text[words[0][0]:words[-1][1]] if words else ""


def area_text(lines, area, skip=()):
    """4.276.0: every reading's words inside a box dragged on a picture, top to bottom (line_part)."""
    got = [(b, line_part(b, t, area)) for b, t, _c in lines if t not in skip]
    got = [(b, w) for b, w in got if w]
    return " ".join(w for _b, w in sorted(got, key=lambda r: (round(r[0][1] / 12), r[0][0])))


def area_pick(finds, lines, area):
    """What a box dragged on a picture holds: the finds inside, and the readings inside with no find (the words the
    scan never found), as the reader read them, top to bottom (4.276.0: a long reading's words inside, line_part)."""
    got = [f for f in finds if inside(f["box"], area)]
    seen = {f["line"] for f in got}
    return got, area_text(lines, area, seen)


def guess_term(text):
    """The word that looks most like a term in what the reader sees (capitals, digits, & or a hyphen)."""
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9&/\-\.]*[A-Za-z0-9]|[A-Z]", text or "")
    for w in words:                            # the first one with two or more capitals, digits, & or -
        if sum(1 for c in w if c.isupper() or c.isdigit() or c in "&-") >= 2:
            return w
    return words[0] if words else ""


COMBINE_WORDS, COMBINE_LEN = 6, 60


def combined(sel, terms):
    """CB1 (4.233.0; his card 2026-12-18 19:49 MT: "Select it, card offers Combine"; his words: "I'm unable to select
    regular text plus the text that has been identified as found together"): the words selected or boxed hold every find
    in them and more (18 SDS around SDS, OC-N around OC): that whole, as written with its spaces tidied, is one term; ""
    when it is only the finds, or too long to be one term (over six words or 60 characters)."""
    whole = " ".join(str(sel or "").replace("\u2029", " ").split()).strip(" ,;:()[]{}\"'")
    if not whole or len(whole) > COMBINE_LEN or len(whole.split()) > COMBINE_WORDS or not terms:
        return ""
    return whole if all(t != whole and t.casefold() in whole.casefold() for t in terms) else ""


# ------------------------------------------------------------------ the bar a selection gets
def bar_kind(items, results, cutoff):
    """decide, partial (one term, inside a longer one), doubt (one find read with doubt) or new (words never found)."""
    if not items:
        return None
    if any(x.get("term") is None for x in items):
        return "new"
    terms = sorted({x["term"] for x in items})
    if len(terms) == 1:
        t = terms[0]
        d = results.get(t) or {}
        if P.longer(results, t) and not d.get("part_of"):
            return "partial"
        if len(items) == 1 and items[0].get("conf") is not None and items[0]["conf"] < cutoff:
            return "doubt"
    return "decide"


def type_of(d):
    import app_gui as A
    cat = A.base_type(str(d.get("category", "")))
    for name, _k in TYPES:
        if cat.casefold().startswith(name.casefold()):
            return name
    return cat


def set_type(s, terms, name):
    """The type said on the page (Acronym, Abbreviation, Unit or Symbol); a candidate stays a candidate."""
    n = 0
    for t in terms:
        d = s.results.get(t)
        if d is None:
            continue
        cand = "(Candidate)" in str(d.get("category", ""))
        new = name + (" (Candidate)" if cand else "")
        if d.get("category") != new:
            d["category"] = new
            n += 1
    if n:
        s.save()
    return n


# ------------------------------------------------------------------ Not a term, and back
def before(s, terms):
    """What each term was before Not a term, so Undo can put it back."""
    rows = getattr(s.effort, "rows", {}) if s.effort is not None else {}
    return {t: {"in_list": t in rows, "status": (s.results.get(t) or {}).get("effort"),
                "excluded": bool((s.results.get(t) or {}).get("excluded"))} for t in terms}


def undo_not_term(s, was):
    """Puts each term back as it was before Not a term."""
    for t, w in was.items():
        if s.effort is None:
            s.exclude([t], w["excluded"])
        elif not w["in_list"]:
            s.list_remove([t])
        elif w["status"] and w["status"] != "Not a term":
            s.list_status([t], w["status"])
        if not w["excluded"] and (s.results.get(t) or {}).get("excluded"):
            s.exclude([t], False)
    return len(was)
