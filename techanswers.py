"""Copy Review's answers, known by their words (4.298.0, BD-A; open item 235;
claude/stationkeeper-where-things-stand-direction.md, "A new draft").

A finding's own key holds its paragraph's number, so one paragraph added above gave every finding below it a new key and
brought back what was skipped. Here a finding is known by its rule, its words and its sentence (a figure's word by its
picture; a cross-reference by its sentence and what it points to). Where the same words come up in several places, the
paragraph above tells them apart; when that is not certain the finding comes back To decide, so a finding is never hidden
by a guess.

place(found, paras) -> found     each finding given sig, near, n (which of the same) and of (how many of the same; a few
                                 words alone count as several, so their place must agree)
answer(f, st) -> dict            what is kept for one answer
same(a, b) -> bool               two answers to one place
match(answers, found) -> {finding key: answer}; the later answer wins
Rules only (No AI); no Qt; nothing leaves the PC."""
import hashlib

SKIPPED, ACCEPTED = "Skipped", "Accepted"
ENOUGH = 5                                   # words a sentence needs to be known alone (a table cell's TBD is not)


def _h(*parts):
    return hashlib.sha1("\x1f".join(str(p) for p in parts).encode("utf-8", "replace")).hexdigest()[:16]


def _flat(s):
    return " ".join(str(s or "").split())


def sig(f):
    """What a finding is known by from one draft to the next."""
    if f.get("xref"):
        import xrefchanges as XC
        return _h(f["rule"], XC.sig(f))
    if f.get("data"):
        return _h(f["rule"], hashlib.sha1(f["data"]).hexdigest(), f["hit"])
    said = f.get("why") if f["rule"] == "file_left" else ""       # 3 comments skipped is not 5 comments skipped
    return _h(f["rule"], _flat(f["hit"]), _flat(f["sentence"]), said)


def place(found, paras):
    """Gives each finding its sig, near (the text above it), n and of. paras: techedit.read's paragraphs."""
    above, last = {}, ""
    for p in paras or []:
        above[p["i"]] = _h(last)
        if p["text"].strip():
            last = _flat(p["text"])
    of, n = {}, {}
    for f in found:
        f["sig"], f["near"] = sig(f), "" if f.get("data") else above.get(f.get("para"), "")
        of[f["sig"]] = of.get(f["sig"], 0) + 1
        k = (f["sig"], f["near"])
        f["n"] = n[k] = n.get(k, 0) + 1
    for f in found:
        f["of"] = of[f["sig"]] if f.get("data") or len(str(f["sentence"] or "").split()) >= ENOUGH else max(2, of[f["sig"]])
    return found


def answer(f, st):
    return {"rule": f["rule"], "sig": f["sig"], "near": f["near"], "n": f["n"], "of": f["of"], "st": st}


def same(a, b):
    return (a["sig"], a["near"], a["n"]) == (b["sig"], b["near"], b["n"])


def match(answers, found):
    """{finding key: its answer}, for findings that place() has been through."""
    by = {}
    for a in answers or []:
        by.setdefault(a["sig"], []).append(a)
    out = {}
    for f in found:
        for a in reversed(by.get(f["sig"], ())):
            if (f["of"] == 1 and a["of"] == 1) or same(a, f):
                out[f["key"]] = a
                break
    return out
