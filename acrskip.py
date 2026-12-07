"""Skipped always (4.139.0, SK1; Nicholas 2026-12-06 21:39 MT: "I'd like to be able to add them to a list of regularly
skipped yet legit candidates so they don't appear again when reviewing drafts for candidates each draft").

A term on this list is a real term the team does not list (the degree sign, Dr. before a name). It is not Not a term:
it is recognised, kept, and left out of To decide on Head start and out of the terms a draft check sends back. The list
is kept on this PC beside the acronym database (his to decide 5, built as recommended until he answers), so it holds
for every effort. Take off Skipped always puts a term back. Saved as acronym_skips.json (formats: acronym skips 1).

A skip with a word (4.141.0, WD1: Part of a word) says the term is not to be found inside that word; the scan reads
those rules (wordparts). Rules only (No AI); nothing leaves the PC."""
import datetime, json, os

FILE = "acronym_skips.json"
FORMAT = 1
SKIPPED = "Skipped always"


def path(folder=None):
    if folder is None:
        import app_gui as A
        folder = A.DATA_DIR
    return os.path.join(folder, FILE)


def load(folder=None):
    """Every skip: [{term, word, added, note}] (word is "" for a term skipped wherever it is)."""
    try:
        with open(path(folder), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return [dict({"term": "", "word": "", "added": "", "note": ""}, **r) for r in data.get("skips") or [] if r.get("term")]


def _save(rows, folder=None):
    p = path(folder)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "skips": rows}, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return p


def terms(folder=None):
    """The terms skipped wherever they are."""
    return {r["term"] for r in load(folder) if not r["word"]}


def add(term, word="", note="", folder=None):
    """A term (or a term inside one word) onto the list, once. True when it was added."""
    term, word = " ".join(str(term or "").split()), str(word or "").strip()
    if not term:
        return False
    rows = load(folder)
    if any(r["term"] == term and r["word"] == word for r in rows):
        return False
    rows.append({"term": term, "word": word, "added": datetime.date.today().isoformat(), "note": note})
    _save(rows, folder)
    return True


def remove(term, word="", folder=None):
    """A term (or one of its Part of a word marks) off the list; word None: every row of the term."""
    rows = load(folder)
    kept = [r for r in rows if not (r["term"] == term and (word is None or r["word"] == word))]
    if len(kept) == len(rows):
        return False
    _save(kept, folder)
    return True


def apply(results, folder=None):
    """Mark the scan's terms on the list Skipped always (known, so never To decide); a term taken off is unmarked. A term
    already decided for the effort keeps its decision. Returns how many are marked."""
    on, n = terms(folder), 0
    parts = {(r["term"], r["word"]) for r in load(folder) if r["word"]}
    for t, d in (results or {}).items():
        if d.get("part_of_word") and (t, d["part_of_word"]) not in parts:     # 4.141.0 (WD1): a mark taken off
            d.pop("part_of_word", None)
            if not d.get("skipped_always"):
                d.pop("known", None)
        if t in on and not d.get("effort"):
            if not d.get("skipped_always"):
                d["skip_was"] = {k: d[k] for k in ("known", "status") if k in d}     # what it was, for Take off
            d.update(known=True, skipped_always=True, status=SKIPPED)
            n += 1
        elif d.get("skipped_always") and t not in on:
            was = d.pop("skip_was", {}) or {}
            for k in ("skipped_always", "known", "status"):
                d.pop(k, None)
            d.update(was)
    return n


def is_skipped(d):
    return bool((d or {}).get("skipped_always") or (d or {}).get("part_of_word"))


def part_of_word(results, term, word, folder=None):
    """4.141.0 (WD1): Part of a word: the rule kept, and the term left out of To decide until the next scan reads the
    rule (a find of it elsewhere, as a term of its own, brings it back then)."""
    add(term, word, folder=folder)
    d = (results or {}).get(term)
    if d is not None and not d.get("effort"):
        d.update(part_of_word=word, known=True)
    return d
