"""Left out always (4.139.0, SK1, as Skipped always; renamed 4.168.2, LO1, card T17: "Rename Skip always to Leave out
always"; Nicholas 2026-12-06 21:39 MT: "I'd like to be able to add them to a list of regularly
skipped yet legit candidates so they don't appear again when reviewing drafts for candidates each draft").

A term on this list is a real term the team does not list (the degree sign, Dr. before a name). It is not Not a term:
it is recognised, kept, and left out of To decide on Head start and out of the terms a draft check sends back. The list
is kept on this PC beside the acronym database (his to decide 5, built as recommended until he answers), so it holds
for every effort. Take off Left out always puts a term back. Saved as acronym_skips.json (formats: acronym skips 2).

4.168.2 (LO2; Nicholas 2026-12-09 11:05 MT: "Inc and Inc. are the same and I want to be able to say that both are right
and both are to be omitted"): a term and the term with a final period are one entry, and an entry has its forms,
joined by hand with A form of....

A skip with a word (4.141.0, WD1: Part of a word) says the term is not to be found inside that word; the scan reads
those rules (wordparts). Rules only (No AI); nothing leaves the PC.

4.188.0 (EL1, Exclusion Lists): the terms left out wherever they are live on the Acronyms, Abbreviations, Units tab of
Exclusion Lists.xlsx, beside Global Standards (exclusionlists), shared with every PC that reads the folder. This file
keeps only the Part of a word rules (format 3); an entry of an older file is carried to the workbook once, and read
from here until it could be written. The functions below keep their names and answer from both."""
import datetime, json, os

import docnumbers as DN
import exclusionlists as XL

FILE = "acronym_skips.json"
FORMAT = 3                 # 4.168.2 (LO2): 2, each entry has its forms. 4.188.0 (EL1): 3, Part of a word rules only; the
                           # whole-term entries of a format 1 or 2 file go to Exclusion Lists.xlsx once (load)
SKIPPED = "Excluded"                                  # 4.192.0 (EL3): was Left out always


def path(folder=None):
    if folder is None:
        import app_gui as A
        folder = A.DATA_DIR
    return os.path.join(folder, FILE)


def twin(term):
    """The same term with or without its final period (Inc and Inc., e.g. and e.g): left out as one (LO2)."""
    return term[:-1] if term.endswith(".") else term + "."


def writings(row):
    """Every writing an entry leaves out: the term, its forms, and each with or without a final period."""
    out = []
    for t in [row["term"]] + list(row.get("forms") or []):
        out += [t, twin(t)]
    return out


def _read_file(folder=None):
    """The file's rows: [{term, word, added, note, forms}]. A format 1 file had no forms and kept Inc and Inc. apart: they
    are read as one entry, the first kept."""
    try:
        with open(path(folder), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    rows = []
    for r in data.get("skips") or []:
        if not r.get("term"):
            continue
        r = dict({"term": "", "word": "", "added": "", "note": "", "forms": []}, **r)
        r["forms"] = [x for x in (r["forms"] if isinstance(r["forms"], list) else []) if x]
        if not r["word"] and any(not o["word"] and r["term"] in writings(o) for o in rows):
            continue
        rows.append(r)
    return rows


def _book_rows(folder=None):
    """The Acronyms, Abbreviations, Units tab as entries of this list (word "")."""
    return [{"term": r["term"], "word": "", "added": r["added"], "note": r["note"], "forms": list(r["forms"]),
             "meaning": r["meaning"], "added_from": r["added_from"]} for r in XL.read(folder)[XL.ACRONYMS]]


def load(folder=None):
    """Every entry: [{term, word, added, note, forms}] (word is "" for a term left out wherever it is): the workbook's
    Acronyms, Abbreviations, Units rows, then the Part of a word rules. A whole-term entry still in the file (one written
    before 4.188.0) is carried to the workbook once; while the workbook cannot be written it is read from the file."""
    rows = _read_file(folder)
    whole = [r for r in rows if not r["word"]]
    if whole and XL.carry_skips(whole, folder):
        _keep_copy(folder)
        rows = [r for r in rows if r["word"]]
        _save(rows, folder)
        whole = []
    book = _book_rows(folder)
    extra = [r for r in whole if not any(r["term"] in writings(b) for b in book)]
    return book + extra + [r for r in rows if r["word"]]


def _keep_copy(folder=None):
    """The file as it was before its entries moved to the workbook, kept beside it (never read)."""
    import shutil
    p = path(folder)
    keep = p[:-5] + ".before-4.188.0.json"
    if os.path.isfile(p) and not os.path.exists(keep):
        try:
            shutil.copyfile(p, keep)
        except OSError:
            pass


def _save(rows, folder=None):
    p = path(folder)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "skips": rows}, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return p


def terms(folder=None):
    """Every writing left out wherever it is."""
    return {t for r in load(folder) if not r["word"] for t in writings(r)}


def _entry(rows, term):
    return next((r for r in rows if not r["word"] and term in writings(r)), None)


def entry_of(term, folder=None):
    """The entry a writing belongs to ("" when it is not left out)."""
    r = _entry(load(folder), term)
    return r["term"] if r else ""


def display(row):
    """An entry as Finding rules lists it: Inc (Inc., Incorporated)."""
    rest = [twin(row["term"])] + list(row.get("forms") or [])
    return f"{row['term']} ({', '.join(rest)})"


def add(term, word="", note="", folder=None, meaning="", added_from=""):
    """A term (or a term inside one word) onto the list, once. True when it was added. A term left out wherever it is
    goes on the workbook's Acronyms, Abbreviations, Units tab (PermissionError while Excel has it open); a Part of a
    word rule stays in this PC's file."""
    term, word = " ".join(str(term or "").split()), str(word or "").strip()
    if not term:
        return False
    if not word:
        if _entry(load(folder), term):
            return False
        return XL.add(XL.ACRONYMS, [{"term": term, "note": note, "meaning": meaning, "added_from": added_from}], folder) > 0
    rows = _read_file(folder)
    if any(r["term"] == term and r["word"] == word for r in rows):
        return False
    rows.append({"term": term, "word": word, "added": datetime.date.today().isoformat(), "note": note, "forms": []})
    _save(rows, folder)
    return True


def add_form(term, form, folder=None):
    """A form of a left-out term joins its entry (A form of..., on a left-out term). An entry the form had goes, its
    own forms with it into this one. True when it was joined."""
    load(folder)                                          # an older file's entries reach the workbook first
    return XL.add_form(term, form, folder)


def remove_form(term, form, folder=None):
    """One form off its entry; the term stays left out."""
    load(folder)
    return XL.remove_form(term, form, folder)


def remove(term, word="", folder=None):
    """A term (by any of its writings: the whole entry, its workbook row deleted) or one of its Part of a word marks off
    the list; word None: every row of the term."""
    n = 0
    if not word:
        load(folder)
        n += XL.remove(XL.ACRONYMS, [term], folder)
    if word is None or word:
        rows = _read_file(folder)
        kept = [r for r in rows if not (r["term"] == term and r["word"] and (word is None or r["word"] == word))]
        if len(kept) != len(rows):
            _save(kept, folder)
            n += 1
    return n > 0


def apply(results, folder=None):
    """Mark the scan's terms on the list Left out always (known, so never To decide); a term taken off is unmarked. A term
    already decided for the effort keeps its decision. Returns how many are marked. 4.189.0 (EL2): a word on the
    Terminology tab, in any capitals, is marked the same way (so Add to exclusion list takes it off To decide at once)."""
    on, n = _On(terms(folder), XL.word_keys(folder), XL._keys(folder)[2]), 0    # a find recorded excluded stays as it is
    parts = {(r["term"], r["word"]) for r in load(folder) if r["word"]}
    for t, d in (results or {}).items():
        if d.get("part_of_word") and (t, d["part_of_word"]) not in parts:     # 4.141.0 (WD1): a mark taken off
            d.pop("part_of_word", None)
            if not d.get("skipped_always"):
                d.pop("known", None)
        if d.get("excluded") and t not in on.acr:            # 4.192.0 (EL3): a word the scan recorded excluded, on a list
            if t in on:
                d["excluded_listed"] = True
            else:
                d.pop("excluded_listed", None)
        if t in on and not d.get("effort") and (t in on.acr or not d.get("excluded")) and not on.db_wins(t, d):
            if not d.get("skipped_always"):
                d["skip_was"] = {k: d[k] for k in ("known", "status") if k in d}     # what it was, for Take off
            d.update(known=True, skipped_always=True, status=SKIPPED)
            n += 1
        elif d.get("skipped_always") and (t not in on or on.db_wins(t, d)):
            was = d.pop("skip_was", {}) or {}
            for k in ("skipped_always", "known", "status"):
                d.pop(k, None)
            d.update(was)
    return n


HERE = "Excluded in this effort"


class _On:
    def __init__(self, acr, words, nums=()):
        self.acr, self.words, self.nums = acr, {str(w).upper() for w in words}, set(nums)

    def __contains__(self, t):
        return t in self.acr or str(t).upper() in self.words or DN.covered(t, self.nums)

    def db_wins(self, t, d):
        """4.275.0 (DN-A, call a): a number the database or a customer list writes exactly is read as it is there."""
        return bool(d.get("in_db") and not d.get("excluded") and t not in self.acr and str(t).upper() not in self.words)


def exclude(session, terms, where, meanings=None):
    """4.189.0 (EL2; his card EX5, 2026-12-14 18:02 MT: "One button, effort or every effort"; his words 20:58 MT: "Remove
    Leave out always. I think this is going to be replaced by my updated approach that includes the exclusion list"):
    Add to exclusion list. where "effort": the Exclusion List tab of the effort's own workbook; "every": the shared
    Exclusion Lists workbook, Added from the effort's name, Meaning the term's meaning (LO3). Each term goes to the tab
    tab_for picks. Marked at once. Returns (the terms added, locked): locked when the workbook was open in Excel before
    every term was written (the ones before it stay added). FileNotFoundError when the effort has no workbook yet.
    4.233.0 (OW1; his card 2026-12-18 19:49 MT: "Own Ordinary Words list"): the exclusion lists take only what is put
    there on purpose, on Acronyms, Abbreviations, Units (as written; the app no longer picks Terminology for a word);
    where "ordinary" is Ordinary word: the shared Ordinary Words.xlsx, in any capitals."""
    L = getattr(session, "effort", None)
    book = XL.effort_book(session) if where == "effort" else None
    tab = XL.TERMINOLOGY if where == "ordinary" else XL.ACRONYMS
    if where == "effort" and book is None:
        raise FileNotFoundError("no effort open")
    added, locked = [], False
    for t in terms:
        key = " ".join(str(t or "").split())
        if not key:
            continue
        item = {"term": key, "meaning": (meanings or {}).get(t, "") or (meanings or {}).get(key, ""),
                "added_from": getattr(L, "name", "") or ""}
        if where != "ordinary" and DN.letters_of(key):       # 4.275.0 (DN-A): a number writes its letters' rule, KF#
            item = dict(DN.row(DN.letters_of(key), item["added_from"]), **({"meaning": item["meaning"]} if item["meaning"] else {}))   # 4.276.0: WX-A's meaning kept
        try:
            if XL.add(tab, [item], book):
                added.append(item["term"])
        except PermissionError:
            locked = True
            break
    reapply(session)
    return added, locked


def _lists(session):
    return {"effort": XL.effort_book(session), "every": None}


def take_rows(session, terms, where=None):
    """4.192.0 (EL3): each term's rows off the list it is on (where "effort" or "every"; None: every list holding it),
    kept whole for Undo. Returns ([(where, tab, row)], locked): locked when Excel had a workbook open (the rows before
    it are off)."""
    rows, locked, lists = [], False, _lists(session)
    try:
        for t in terms:
            for w in ([where] if where else ["effort", "every"]):
                book = lists[w]
                if w == "effort" and book is None:
                    continue
                tab = XL._hits(t, book)
                row = next((r for r in XL.read(book)[tab] if XL._matches(tab, r, t)), None) if tab else None
                if row is not None and XL.remove(tab, [row["term"]], book):
                    rows.append((w, tab, dict(row)))
    except PermissionError:
        locked = True
    reapply(session)
    return rows, locked


def put_rows(session, rows):
    """Undo of take_rows: each row back on its list and tab as it was. True when Excel had a workbook open."""
    lists, locked = _lists(session), False
    try:
        for w, tab, row in rows:
            XL.add(tab, [row], lists[w])
    except (PermissionError, FileNotFoundError):
        locked = True
    reapply(session)
    return locked


def unexclude(session, terms, where=None):
    """Take off: each term off the list it was added to (where "effort" or "every"), or with where None off every list
    that leaves it out. Returns how many rows were taken off; PermissionError when Excel held one open and none was."""
    rows, locked = take_rows(session, terms, where)
    if locked and not rows:
        raise PermissionError("open in Excel")
    return len(rows)


def move_every(session, terms):
    """4.192.0 (EL3; his words 2026-12-14 18:01 MT: "I may want to move them to the global later"): Move to every effort.
    Each term's row on the effort's own list goes to the shared workbook, on the same tab, with its forms, meaning and
    note, Added from the effort; then off the effort's list. Returns ([(tab, row, added)], locked): added False when the
    shared workbook had it already; locked when Excel had a workbook open (the moves before it stand)."""
    book = XL.effort_book(session)
    L = getattr(session, "effort", None)
    moves, locked = [], False
    try:
        for t in terms:
            tab = XL._hits(t, book) if book is not None else ""
            row = next((r for r in XL.read(book)[tab] if XL._matches(tab, r, t)), None) if tab else None
            if row is None:
                continue
            added = XL.add(tab, [dict(row, added_from=getattr(L, "name", "") or "")], None) > 0
            try:
                XL.remove(tab, [row["term"]], book)
            except PermissionError:
                if added:
                    XL.remove(tab, [row["term"]], None)
                raise
            moves.append((tab, dict(row), added))
    except PermissionError:
        locked = True
    reapply(session)
    return moves, locked


def move_back(session, moves):
    """Undo of move_every: the rows back on the effort's list as they were; a row the move added to the shared workbook
    comes off it. True when Excel had a workbook open."""
    book, locked = XL.effort_book(session), False
    try:
        for tab, row, added in moves:
            XL.add(tab, [row], book)
            if added:
                XL.remove(tab, [row["term"]], None)
    except (PermissionError, FileNotFoundError):
        locked = True
    reapply(session)
    return locked


def reapply(session):
    apply(session.results)
    apply_effort(session.results, XL.effort_book(session))
    __import__("acronlyas").apply(session)                 # 4.280.0 (OM1)
    session.save()


def apply_effort(results, book):
    """4.189.0 (EL2; his card EX5): the effort's own exclusion list (the Exclusion List tab of its workbook), on every
    scan: a term on it is known, never To decide; a row deleted brings it back. A term decided for the effort or left
    out on the shared workbook keeps that. Returns how many are marked."""
    n = 0
    for t, d in (results or {}).items():
        hit = XL._hits(t, book) if book is not None else ""
        if hit and not d.get("effort") and not d.get("skipped_always"):
            if not d.get("excluded_here"):
                d["here_was"] = {k: d[k] for k in ("known", "status") if k in d}
            d.update(known=True, excluded_here=hit, status=HERE)
            n += 1
        elif d.get("excluded_here") and not hit:
            was = d.pop("here_was", {}) or {}
            for k in ("excluded_here", "known", "status"):
                d.pop(k, None)
            d.update(was)
    return n


def is_skipped(d):
    d = d or {}
    return bool(d.get("skipped_always") or d.get("part_of_word") or d.get("excluded_here") or d.get("excluded_listed"))


def part_of_word(results, term, word, folder=None):
    """4.141.0 (WD1): Part of a word: the rule kept, and the term left out of To decide until the next scan reads the
    rule (a find of it elsewhere, as a term of its own, brings it back then)."""
    add(term, word, folder=folder)
    d = (results or {}).get(term)
    if d is not None and not d.get("effort"):
        d.update(part_of_word=word, known=True)
    return d
