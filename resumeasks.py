"""What the solicitation asks a resume for (4.369.0, RP-2, open item 301; claude/stationkeeper-tool-gaps-direction.md, "Resumes and
past performance check", call c). The app proposes items and their minimums from the customer's documents, by plain rules; Nicholas
confirms, changes and adds. It can miss items (7 of 24 in the trial), and the window says so. Nothing here says whether a resume
meets one.

propose(docs, heads) -> [ask]      docs: [(document, [{"s", "t", "x", "l"}])] as docversions keeps them, the first said first
merge(kept, new) -> [ask]          his list with what is newly found after it, marked "new"; what he unticked stays unticked
of(ds, asks, hid) -> [words]       the ticked ones on a heading (hid "" : on no heading)
docs(ws) -> what propose reads     the customer's documents of the effort, newest versions
An ask: {"id", "words", "head": heading id or "", "on", "from": where it stands, "text": the sentence, "new"}
No Qt; rules only (No AI); nothing leaves the PC."""
import hashlib
import re

import resumeread as RR

_ABOUT = re.compile(r"\b(?:r[e\u00e9]sum[e\u00e9]s?|curricul(?:um|a) vitae|key person(?:nel|s)?|biograph(?:y|ies))\b", re.I)
_RESUME = re.compile(r"\br[e\u00e9]sum[e\u00e9]s?\b|\bcurricul(?:um|a) vitae\b", re.I)
_NUM = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty)(?:\s*\(\d+\))?"
_ROLE = re.compile(r"\b(?:[Tt]he|[Pp]roposed|[Ee]ach|[Aa]n?|[Ff]or)\s+(?:[Pp]roposed\s+)?((?:[A-Z][a-z]+\s+){1,3}(?:Manager|Engineer|Lead|Director|Scientist|Architect|Analyst|Specialist|Officer))\b")
_DEGREE = re.compile(r"\b(?:(?:bachelor|master|associate|doctor)(?:'s|\u2019s|s)?(?:\s+of\s+(?:science|arts|engineering))?(?:\s+degree)?|(?:advanced|undergraduate|graduate|college)\s+degree|ph\.?\s?d\.?|[bm]\.[sa]\.)"
                     r"(?:\s+(?:or higher|or equivalent))?(?:\s+in\s+(?:an?\s+)?[a-z]+(?:\s+(?!and\b|or\b|with\b|from\b|plus\b)[a-z]+){0,3}(?:\s+(?:or|and)\s+(?:an?\s+)?related\s+field)?)?", re.I)
_YEARS = re.compile(rf"\b({_NUM})\+?\s*(?:or more\s+)?years?\b", re.I)
_PAGES = re.compile(rf"\b({_NUM})[\s-]+pages?\b", re.I)
_CLEAR = re.compile(r"\b(?:TS/SCI|(?:active\s+|current\s+|interim\s+|final\s+)*(?:top secret|secret|confidential)(?:/SCI)?)\b", re.I)
_CERTS = re.compile(r"\b(?:PMP|CSEP|ESEP|CISSP|CISM|CISA|CEH|CCNA|ITIL|DAWIA|Security\+|Six Sigma(?: (?:Green|Black) Belt)?|Professional Engineer)(?![\w+])")
# kind: (words that ask for it, the words of a heading that holds it, what it is called when there is no minimum)
KINDS = {
    "education": (r"\beducation(?:al)?\b|\bdegrees?\b|\bacademic\b", r"\beducation|\bdegree|\bacademic", "Education"),
    "certs": (r"\bcertifications?\b|\blicen[sc](?:es?|ing)\b", r"\bcertif|\blicen[sc]", "Certifications"),
    "clearance": (r"\bclearances?\b", r"\bclearance", "Security clearance"),
    "experience": (r"\b(?:relevant|work|professional|prior|recent|specific|related)?\s*experience\b|\bqualifications\b", r"\bexperience|\bqualification|\bsummary|\bbackground", "Experience"),
    "history": (r"\bemployment history\b|\bwork history\b|\bemployers?\b|\bdates of employment\b", r"\bemploy|\bwork history|\bcareer|\bprofessional history", "Employment history"),
    "training": (r"\btraining\b", r"\btraining", "Training"),
    "role": (r"\b(?:labor categor(?:y|ies)|job titles?|proposed (?:position|role|title)|position title)\b", r"\bposition|\brole|\btitle|\blabor categ", "Proposed position"),
    "references": (r"\breferences\b", r"\breference", "References"),
    "citizen": (r"\bcitizen(?:s|ship)?\b", r"\bcitizen", "Citizenship"),
    "publications": (r"\bpublications?\b", r"\bpublication", "Publications"),
    "commitment": (r"\bletters? of (?:commitment|intent)\b", r"\bcommitment|\bletter", "Letter of commitment"),
    "time": (r"\b(?:percent(?:age)?|level) of (?:time|effort)\b|\bfull[- ]time\b|\bavailability\b", r"\bavailab|\bcommitment|\bpercent", "Time given to the work"),
    "signature": (r"\bsigned\b|\bsignature\b", r"\bsign", "Signature"),
}
_KINDS = {k: (re.compile(a, re.I), re.compile(h, re.I), n) for k, (a, h, n) in KINDS.items()}


def head_for(kind, heads):
    """The heading that holds this kind: the first one named for it."""
    pat = _KINDS[kind][1] if kind in _KINDS else None
    return next((h["id"] for h in heads if pat is not None and pat.search(h["name"])), "")


def _up(words):
    w = " ".join(words.split()).strip(" ,.;:")
    return w[:1].upper() + w[1:]


def _n(said):
    """ten (10) -> 10"""
    m = re.search(r"\d+", said)
    return m.group(0) if m else said.lower()


def _items(x):
    """[(kind, words)] a sentence asks for: its minimum where it says one, else the plain name."""
    out, role = [], _ROLE.search(x)
    who = f" for the {role.group(1)}" if role else ""
    for k, (pat, _h, name) in _KINDS.items():
        said = []
        if k == "education":
            said = [_up(m.group(0)) for m in _DEGREE.finditer(x)]
        elif k == "certs":
            got = list(dict.fromkeys(m.group(0) for m in _CERTS.finditer(x)))
            said = [" or ".join(got)] if got else []
        elif k == "clearance" and pat.search(x):
            said = [_up(m.group(0)) + " clearance" for m in _CLEAR.finditer(x)][:1]
        elif k == "experience":
            said = [f"{_n(m.group(1))} years" for m in _YEARS.finditer(x) if re.search(r"experience|work", x[m.end():m.end() + 90], re.I)]
        if said:
            out += [(k, s + who) for s in dict.fromkeys(said)]
        elif pat.search(x):
            out.append((k, name))
    if _RESUME.search(x):
        out += [("pages", f"No more than {_n(m.group(1))} page{'' if _n(m.group(1)) in ('1', 'one') else 's'}") for m in list(_PAGES.finditer(x))[:1]]
    return out


def _id(words):
    return hashlib.sha256(RR.norm(words).encode("utf-8")).hexdigest()[:10]


def propose(docs, heads):
    out, seen = [], set()
    for name, sents in docs:
        near, sec = 0, None
        for s in sents:
            x = " ".join((s.get("x") or "").split())
            here = bool(_ABOUT.search(x) or _ABOUT.search(s.get("t") or ""))
            near = 6 if here else max(0, near - 1) if s.get("s") == sec else 0
            sec = s.get("s")
            if not near or len(x) > 1200:
                continue
            for kind, words in _items(x):
                plain = kind in _KINDS and words == _KINDS[kind][2]
                if plain and not here:                      # a sentence after one about resumes counts only for a stated minimum
                    continue
                k = _id(words)
                if k in seen:
                    continue
                seen.add(k)
                m = re.search(r"\(p\.\s*(\d+)\)", s.get("l") or "")
                where = ", ".join(y for y in (name, s.get("s") or "", f"page {m.group(1)}" if m else "") if y)
                out.append({"id": k, "kind": kind, "words": words, "head": head_for(kind, heads), "on": True, "from": where, "text": x, "new": False})
    # the plain name of a kind says nothing more when a minimum of the same kind was found
    said = {a["kind"] for a in out if not (a["kind"] in _KINDS and a["words"] == _KINDS[a["kind"]][2])}
    return [a for a in out if not (a["kind"] in said and a["words"] == _KINDS.get(a["kind"], ("", "", ""))[2])]


def merge(kept, new):
    have = {a["id"] for a in kept}
    return [dict(a, new=False) for a in kept] + [dict(a, new=bool(kept)) for a in new if a["id"] not in have]


def made(words, head=""):
    """One he typed."""
    return {"id": _id(words), "kind": "", "words": " ".join(words.split()), "head": head, "on": True, "from": "Added by hand", "text": "", "new": False}


def of(asks, hid, heads=()):
    """The ticked ones on a heading; hid "": those on no heading there is."""
    ids = {h["id"] for h in heads}
    return [a["words"] for a in asks if a["on"] and (a["head"] == hid if hid else a["head"] not in ids)]


def docs(ws):
    """[(name, sentences)] of the customer's documents, the newest version of each, in the order Documents keeps them."""
    import draftvols as DV
    import typemarks as T
    lib = DV._library(ws)
    out = []
    for d in (lib.docs if lib is not None else []):
        v = lib.latest(d)
        if v is not None and not d.get("withdrawn") and "redline" not in T.of(lib, d):   # 4.371.0: not one no longer in force
            out.append((d["name"], lib.text(v)))
    return out
