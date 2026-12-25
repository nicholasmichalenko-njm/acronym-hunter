"""A phrase that may be a term's meaning, written elsewhere in a document (4.348.0, HP-C, open item 271).

His words, 2026-12-24 02:52 MT: "Would being context aware help improve accuracy? For example, looking in the text for a
phrase or words that seem to be a likely definition based on their first letters?" His card, 12:43 MT: "Yes, to clear and
to hold". acrtextdef keeps a meaning written beside its term; this keeps one written anywhere else in the document, as
evidence for acrdoubt: the list's own meaning clears the document, a different phrase holds the term once there. A phrase
never picks a meaning.

A phrase is words in a row whose first letters are the term's, for terms of three letters or more. A small word (of, and,
the, for, to, in) inside it is skipped, or stands for its letter (Scope of Work, SOW); it does not begin or end on one, and
it stays inside one sentence. A long document has many such rows of words by chance, so one holds a term ("sure") only when
it is written as a name: every main word with a capital, or in small letters at least twice and as a thing ("the payload
data recorder"). Any other is kept only to clear, when it is the list's own meaning.

of([(place, text)], {term: [known meanings]}) -> {term: [{"definition", "where" (its first place), "sure": 0 or 1}]}
note(findings, chunks) -> None: keeps them on the finds of one file (d["phrases"])
keep(d, rows) -> None: adds rows to a find
Rules only (No AI); nothing leaves the PC. No Qt."""
import re

LETTERS = 3                                                     # shorter terms: mostly chance ("it is" for II)
SURE, ANY = 5, 20                                               # phrases kept for a term in one document
SMALL = {"of", "and", "the", "for", "to", "in"}
A_THING = {"a", "an", "the", "each", "every", "this", "that", "one", "its", "their", "our", "your"}
NEVER = A_THING - SMALL | set("""on by with at or as from i me my we us you he him his she her it them these those who whom
whose which what where when why how is am are was were be been being has have had having do does did done doing will would shall should can
could may might must cannot not no nor yes if then else than so but because while until unless since though although about
above across after against along among around before behind below beneath beside between beyond during except inside into like
near off onto out outside over per through throughout toward under up upon via within without any all both some such same other
another more most less least few many much only just also too very even still already yet now here there again once ever never
always often sometimes either neither""".split())               # no meaning is built of these
_WORD = re.compile(r"[A-Za-z]+(?:['\u2019][A-Za-z]+)*|&")
_JOIN = re.compile(r"\s*,?\s+|\s*[-\u2010\u2011]\s*|\s*")
_AFTER = re.compile(r"\s*\(\s*[A-Za-z0-9][A-Za-z0-9&/\-.]{1,11}\s*\)")
_BEFORE = re.compile(r"[A-Z][A-Za-z0-9&/\-.]{1,11}\s*[(\t]\s*(?:the\s+)?$")
_RUNS_ON = re.compile(r"(?<=[^\n]{40})(?<![.:;!?])\n(?=\S)")     # a line of a page that only wraps


def letters(term):
    """The letters a phrase has to start with, or "" for a term this does not look for."""
    t = str(term)
    if not re.fullmatch(r"[A-Za-z&/\-]+", t) or sum(c.isupper() for c in t) < 2:
        return ""
    got = "".join(c for c in t if c.isalpha()).lower()
    return got if len(got) >= LETTERS else ""


def _rows(text):
    """The text's words in runs that no full stop, bracket, number or tab breaks: [[(word, start, end, comma before)]]."""
    out, run, end = [], [], 0
    for m in _WORD.finditer(text):
        gap = text[end:m.start()]
        if run and (not _JOIN.fullmatch(gap) or "\n" in gap or "\t" in gap):
            out.append(run); run = []
        run.append((m.group(), m.start(), m.end(), "," in gap))
        end = m.end()
    return out + [run] if run else out


def _fit(low, i, want):
    """Where the phrase that starts at word i ends (the word after it), or None."""
    def go(j, k):
        if k == len(want):
            return j if low[j - 1] not in SMALL else None
        if j >= len(low) or low[j] in NEVER:
            return None
        if low[j][0] == want[k]:
            got = go(j + 1, k + 1)
            if got:
                return got
        return go(j + 1, k) if low[j] in SMALL else None
    return go(i + 1, 1)


def _look(run, low, i, e):
    """How a phrase is written: "name", "thing" (small letters, after a word like the), "words", or "" for none at all."""
    main = [run[x][0] for x in range(i, e) if low[x] not in SMALL]
    comma = any(run[x][3] for x in range(i + 1, e))
    if any("'" in w or "\u2019" in w for w in main) or comma and "and" not in low[i:e]:
        return ""
    upper = [len(w) > 1 and w.isupper() for w in main]
    if any(upper) and not all(upper):                           # another term inside it
        return ""
    if any(low[x] == "the" and low[x - 1] not in ("of", "for", "to", "in") for x in range(i + 1, e)):
        return ""
    if all(w[0].isupper() for w in main):
        return "name"
    if comma or any(w in ("the", "to", "in") for w in low[i:e]):
        return "words"
    return "thing" if i and low[i - 1] in A_THING else "words"


def _norm(m):
    import acrdoubt
    return acrdoubt.norm(m)


def of(passages, terms):
    want = {t: letters(t) for t in terms}
    want = {t: w for t, w in want.items() if w}
    by = {}
    for t, w in want.items():
        by.setdefault(w[0], []).append((t, w))
    got, flat = {t: {} for t in want}, []
    for where, text in passages if want else ():
        text = _RUNS_ON.sub(" ", str(text or ""))
        flat.append((where, f" {_norm(text)} "))
        for run in _rows(text):
            low = ["and" if w == "&" else w.lower() for w, _a, _b, _c in run]
            for i, w in enumerate(low):
                if w in SMALL or w in NEVER:
                    continue
                for t, letters_ in by.get(w[0], ()):
                    e = _fit(low, i, letters_)
                    look = _look(run, low, i, e) if e else ""
                    a, b = run[i][1], run[e - 1][2] if e else 0
                    if not look or _AFTER.match(text, b) or _BEFORE.search(text[max(0, a - 24):a]):
                        continue                                # nothing, or the meaning of the term written beside it
                    said = " ".join(text[a:b].split())
                    r = got[t].setdefault(_norm(said), {"definition": said, "where": where, "name": 0, "thing": 0, "n": 0})
                    if look == "name" and not r["name"]:
                        r.update(definition=said, where=where)
                    r["n"] += 1; r["name"] += look == "name"; r["thing"] += look == "thing"
    out = {}
    for t, rows in got.items():
        sure = sorted((r for r in rows.values() if r["name"] or r["thing"] and r["n"] > 1), key=lambda r: -r["n"])[:SURE]
        rest = [r for r in rows.values() if r not in sure][:ANY]
        mine = [{"definition": r["definition"], "where": r["where"], "sure": int(k)} for k, part in ((1, sure), (0, rest)) for r in part]
        for m in terms[t] or ():                                # a known meaning whose letters are not the term's (CONOPS)
            key = _norm(m)
            at = next((w for w, line in flat if f" {key} " in line), None) if key and key not in {_norm(r["definition"]) for r in mine} else None
            if at is not None:
                mine.append({"definition": " ".join(str(m).split()), "where": at, "sure": 0})
        if mine:
            out[t] = mine
    return out


def keep(d, rows):
    """Adds what one document says to a find (each phrase once a document)."""
    have = d.setdefault("phrases", [])
    for r in rows:
        if not any(x["where"] == r["where"] and _norm(x["definition"]) == _norm(r["definition"]) for x in have):
            have.append(dict(r))


def note(findings, chunks):
    places = {label for label, _text in chunks}
    terms = {t: d.get("definitions") or [] for t, d in findings.items()
             if letters(t) and any(x in places for x in d.get("locations") or [])}
    try:
        got = of(chunks, terms) if terms else {}
    except Exception:                                           # noqa: BLE001  no evidence known: the finds stand as they did
        __import__("diag").swallowed()
        return
    for t, rows in got.items():
        keep(findings[t], rows)
