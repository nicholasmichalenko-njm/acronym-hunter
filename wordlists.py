"""The lists behind Words and Terms (4.336.0, GM-2 of claude/stationkeeper-template-sets-direction.md, "The Global menu";
his card 2026-12-23 18:24 MT: "One page, one table"). Each Global list, wherever it is kept, reads as rows of one table and
takes the same three changes: a row added, one cell changed, rows removed. Nothing moves on disk.

lists(config_dir)      the seven lists, in the menu's order. Each has:
    key, title, group, readers, unit, cols       what the page says of it; a Col is text, a choice, or fixed (not typed)
    picks(), pick                                 which part is in view (Terms or Facts; which dictionary); () for the rest
    rows()                                        [Row(vals, raw)], A to Z
    add(vals) / change(row, col, value) / remove(rows)     add and change return the row as it now is
    where(), held(), files()                      the file it is kept in, in words; why it cannot be changed now ("" when it
                                                  can); the files a change writes
History                run(list, words, fn) makes a change that Undo can take back; undo() takes back the last one, on any list

A row is found again by what it says, on a fresh reading, so a change made elsewhere meanwhile is never written over. What
goes wrong is a WordsError in plain words. Undo keeps the file as it was before each change and puts it back only while
the file is still as that change left it. Rules only (No AI); nothing leaves the PC; no Qt.
The lists that are workbooks in the Global folder are in wordsheets.py."""
import contextlib
import datetime
import hashlib
import os
import re
import sys
from collections import namedtuple

import diag

Row = namedtuple("Row", "vals raw")
KEEP = 30                                         # changes Undo can take back; each holds one copy of the list's file
ADDED_FROM = "Words and Terms"
WRITE, ACR, READ = "How We Write It", "Acronyms", "Reading Pictures"


class WordsError(Exception):
    """A change that was not made, and why, for the person."""


class Col:
    def __init__(self, name, kind="text", choices=(), need=False, width=160, tip=""):
        self.name, self.kind, self.choices, self.need, self.width, self.tip = name, kind, tuple(choices), need, width, tip


def _one(v):
    return " ".join(str(v if v is not None else "").split())


def _today():
    return datetime.date.today().isoformat()


def _az(rows):
    return sorted(rows, key=lambda r: [v.casefold() for v in r.vals])


def _stamp(p):
    try:
        st = os.stat(p)
        return st.st_mtime_ns, st.st_size
    except OSError:
        return None


PROBE = [sys.platform.startswith("win")]          # Windows says itself whether a file is held; a ~$ file can outlive a crash


def _held(p):
    """Why the file cannot be written now, "" when it can: Excel has it open (Windows will not let it be opened to write;
    elsewhere, its ~$ file is there), or this PC may only read the folder."""
    if not os.path.isfile(p):
        return ""
    name = os.path.basename(p)
    excel = os.path.exists(os.path.join(os.path.dirname(p), "~$" + name))
    in_excel = f"{name} is open in Excel. You can read the list here. Close the workbook to change it."
    if excel and not PROBE[0]:
        return in_excel
    try:
        with open(p, "r+b"):
            return ""
    except PermissionError:
        return in_excel if excel else f"{name} is open in Excel or another program, or this PC can only read its folder. You can read the list here."
    except OSError:
        return f"{name} cannot be reached now. You can read the list here."


class WordList:
    key = title = group = readers = ""
    unit = ("row", "rows")
    pick = ""
    shared_by_version = False                      # True: a file of this PC that a Global version carries to the others
    cols = ()

    def __init__(self, config_dir):
        self.config_dir = config_dir

    def picks(self):
        return []

    def names(self):
        return [c.name for c in self.cols]

    def at(self, name):
        return self.names().index(name)

    def blank(self):
        """A new row before anything is typed."""
        return [c.choices[0] if c.kind == "choice" else "" for c in self.cols]

    def count(self):
        return len(self.rows())

    def books(self):
        """The workbooks or files that must be free for a change."""
        return self.files()

    def held(self):
        return next((w for w in (_held(p) for p in self.books()) if w), "")

    def stamp(self):
        return tuple(_stamp(p) for p in dict.fromkeys(list(self.files()) + list(self.books())))

    def forget(self):
        """After Undo put a file back: anything kept from its last reading goes."""

    def make(self):
        """The file to open in Excel, written first when there is none yet. Returns its path."""
        return self.books()[0]

    # ---- what every change goes through
    def _clean(self, vals):
        vals = [_one(v) for v in vals] + [""] * (len(self.cols) - len(vals))
        for c, v in zip(self.cols, vals):
            if c.need and not v:
                raise WordsError(f"{c.name} cannot be empty. To take a row off the list, select it and press Remove.")
        return vals

    @contextlib.contextmanager
    def _writing(self):
        why = self.held()
        if why:
            raise WordsError(why)
        try:
            yield
        except PermissionError:
            raise WordsError(self.held() or f"{os.path.basename(self.files()[0])} could not be written: it is open in another "
                             "program, or this PC can only read its folder.") from None
        except OSError as e:
            diag.swallowed()
            raise WordsError(f"{os.path.basename(self.files()[0])} could not be written ({e.strerror or 'the folder cannot be reached'}).") from None

    @staticmethod
    def _choice(col, value):
        """The choice as its column writes it; a blank stays blank (the list fills in its own)."""
        if col.kind != "choice" or not value:
            return value
        got = next((c for c in col.choices if c.casefold() == value.casefold()), None)
        if got is None:
            raise WordsError(f"{col.name} is one of these: {', '.join(col.choices)}.")
        return got

    def add(self, vals):
        vals = [self._choice(c, v) for c, v in zip(self.cols, self._clean(vals))]
        with self._writing():
            return self._add(vals)

    def change(self, row, col, value):
        if self.cols[col].kind == "fixed":
            raise WordsError(f"{self.cols[col].name} is filled in by the app.")
        vals = list(row.vals)
        vals[col] = self._choice(self.cols[col], _one(value))
        if vals == list(row.vals):
            return row
        vals = self._clean(vals)
        with self._writing():
            return self._change(row, vals, col)

    def remove(self, rows):
        rows = list(rows)
        if not rows:
            return 0
        with self._writing():
            return self._remove(rows)

    def _gone(self):
        return WordsError("This row was changed somewhere else since it was shown. The list now shows it as it is.")

    def _already(self, what):
        return WordsError(f"{what} is already on this list.")


# ------------------------------------------------------------------ the lists kept as this PC's files, shared by version
class Banned(WordList):
    key, title, group = "banned", "Banned Phrases", WRITE
    readers = "Submission Check, Copy Review"
    unit = ("phrase", "phrases")
    shared_by_version = True

    def __init__(self, config_dir):
        import banned as BN
        super().__init__(config_dir)
        self.cols = (Col("Phrase", need=True, width=220, tip="A hyphen, space or line break between words all match. * stands for any "
                         "letters (utiliz*)."),
                     Col("Level", "choice", BN.LEVELS, width=100, tip="Banned: always fixed. Avoid: checked by a person."),
                     Col("Use instead", width=240), Col("Why", width=220))

    def files(self):
        import banned as BN
        return [BN.path()]

    def books(self):
        import effortset as ES
        import teamlib as T
        with ES.as_global():
            return [T.book_path(self.config_dir)]

    def where(self):
        return f"Kept in {os.path.basename(self.books()[0])}, on its Phrases tab."

    def make(self):
        import effortset as ES
        import teamlib as T
        with ES.as_global():
            T.tick(self.config_dir)                # what was changed here is in the workbook before it opens
        return self.books()[0]

    def rows(self):
        import banned as BN
        return _az(Row([r[k] for k in BN.COLUMNS], None) for r in BN.load())

    def _all(self):
        import banned as BN
        return [[r[k] for k in BN.COLUMNS] for r in BN.load()]

    def _save(self, rows):
        import banned as BN
        BN.save([dict(zip(BN.COLUMNS, r)) for r in rows])

    def _put(self, rows, vals):
        if any(r[0].casefold() == vals[0].casefold() for r in rows):
            raise self._already(vals[0])
        self._save(rows + [vals])
        return Row(vals, None)

    def _add(self, vals):
        return self._put(self._all(), vals)

    def _change(self, row, vals, col):
        rows = self._all()
        if row.vals not in rows:
            raise self._gone()
        rows.remove(row.vals)
        return self._put(rows, vals)

    def _remove(self, rows):
        off = [r.vals for r in rows]
        had = self._all()
        keep = [r for r in had if r not in off]
        if len(keep) == len(had):
            raise self._gone()
        self._save(keep)
        return len(had) - len(keep)

    def forget(self):
        import banned as BN
        BN._team_dirty(BN.path())                  # the workbook's Phrases tab follows, as after any save


class Fixes(WordList):
    key, title, group = "ocrfix", "Misread Text Fixes", READ
    readers = "every picture read on this PC"
    unit = ("fix", "fixes")
    shared_by_version = True
    cols = (Col("Read as", need=True, width=260, tip="What the reader makes of the picture"),
            Col("Should be", need=True, width=260), Col("Note", width=260))

    def files(self):
        import app_gui as A
        return [A.OCR_FIXES_FILE]

    def where(self):
        return f"Kept in {os.path.basename(self.files()[0])}. Every PC gets it with the next Global version."

    def rows(self):
        import app_gui as A
        return _az(Row([_one(v) for v in r], tuple(r)) for r in A.read_ocr_fix_rows())

    def make(self):
        import app_gui as A
        if not os.path.isfile(A.OCR_FIXES_FILE):
            A.write_ocr_fix_rows([])
        return A.OCR_FIXES_FILE

    def _put(self, rows, vals):
        import app_gui as A
        if vals[0] == vals[1]:
            raise WordsError("Read as and Should be are the same, so there is nothing to fix.")
        if any(r[0] == vals[0] for r in rows):
            raise self._already(vals[0])
        A.write_ocr_fix_rows(rows + [vals])
        return Row(vals, tuple(vals))

    def _add(self, vals):
        import app_gui as A
        return self._put(A.read_ocr_fix_rows(), vals)

    def _change(self, row, vals, col):
        import app_gui as A
        rows = A.read_ocr_fix_rows()
        if list(row.raw) not in rows:
            raise self._gone()
        rows.remove(list(row.raw))
        return self._put(rows, vals)

    def _remove(self, rows):
        import app_gui as A
        off = [list(r.raw) for r in rows]
        had = A.read_ocr_fix_rows()
        keep = [r for r in had if r not in off]
        if len(keep) == len(had):
            raise self._gone()
        A.write_ocr_fix_rows(keep)
        return len(had) - len(keep)


class Dictionaries(WordList):
    """pick is the dictionary in view. new, rename, drop, fill (words from a file or an effort) are the More menu's."""
    key, title, group = "dictionaries", "Custom Dictionaries", WRITE
    readers = "Word's spelling check, once exported"
    unit = ("word", "words")
    shared_by_version = True
    cols = (Col("Word", need=True, width=320, tip="Several at once: put spaces or commas between them"),)
    NONE = "There is no dictionary yet. More > New Dictionary starts one."

    def _store(self):
        import customdict as CD
        return CD.Store(self.config_dir)

    def files(self):
        import customdict as CD
        return [os.path.join(self.config_dir, CD.FILE)]

    def where(self):
        return f"Kept in {os.path.basename(self.files()[0])}. Every PC gets it with the next Global version. Word reads it once exported."

    def picks(self):
        got = [(d["id"], d["name"]) for d in self._store().dicts]
        if self.pick not in [i for i, _n in got]:
            self.pick = got[0][0] if got else ""
        return got

    def current(self, st=None):
        self.picks()
        return (st or self._store()).get(self.pick)

    def count(self):
        return sum(len(d["words"]) for d in self._store().dicts)

    def rows(self):
        d = self.current()
        return [Row([w], w) for w in (d["words"] if d else [])]

    @staticmethod
    def _not_a_word(w):
        """Why this cannot be a dictionary word, "" when it can."""
        import customdict as CD
        if not any(c.isalnum() for c in w):
            return "A dictionary word needs a letter or a number in it."
        if len(w) > CD.MAX_WORD:
            return f"A dictionary word is at most {CD.MAX_WORD} letters."
        return "" if CD.clean_word(w) else "A dictionary word has no spaces in it."

    def _need(self):
        st = self._store()
        d = self.current(st)
        if d is None:
            raise WordsError(self.NONE)
        return st, d

    def _add(self, vals):
        import customdict as CD
        st, d = self._need()
        typed = [w for w in re.split(r"[\s,;]+", vals[0]) if w]
        words = [CD.clean_word(w) for w in typed if not self._not_a_word(w)]
        if not words:
            raise WordsError(self._not_a_word(typed[0] if typed else ""))
        if not st.add_words(d["id"], words):
            raise self._already(words[0]) if len(words) == 1 else WordsError("Those words are already on this list.")
        return Row([words[0]], words[0])

    def _change(self, row, vals, col):
        st, d = self._need()
        why = self._not_a_word(vals[0])
        if why:
            raise WordsError(why)
        if row.raw not in d["words"]:
            raise self._gone()
        if vals[0] in d["words"]:
            raise self._already(vals[0])
        st.replace_word(d["id"], row.raw, vals[0])
        return Row(vals, vals[0])

    def _remove(self, rows):
        st, d = self._need()
        n = st.remove_words(d["id"], [r.raw for r in rows])
        if not n:
            raise self._gone()
        return n

    # ---- More
    def new(self, name):
        with self._writing():
            did = self._store().add(name)
        if not did:
            raise WordsError("Give it a name not already used.")
        self.pick = did
        return did

    def rename(self, name):
        with self._writing():
            st, d = self._need()
            if not st.rename(d["id"], name):
                raise WordsError("Give it a name not already used.")

    def drop(self):
        with self._writing():
            st, d = self._need()
            st.remove(d["id"])
            self.pick = ""

    def fill(self, words):
        """Words from a .dic or an effort's acronyms. Returns how many were new."""
        with self._writing():
            st, d = self._need()
            return st.add_words(d["id"], words)


class Database(WordList):
    key, title, group = "database", "Acronym Database", ACR
    readers = "Acronyms, Acronym Finder, First Use Check"
    unit = ("row", "rows")
    shared_by_version = True
    cols = (Col("Term", need=True, width=130), Col("Type", width=120), Col("Meaning", width=320),
            Col("Other forms", width=140, tip="Other ways the same term is written, with commas between"),
            Col("Action", "choice", ("Include", "Omit"), width=90,
                tip="Include: offered with its meaning. Omit: found, but left off the list."))

    def files(self):
        import app_gui as A
        import master_db as MD
        return [A.DB_FILE, MD.info_path()]         # and the note of which file was loaded last, so Undo takes both back

    def books(self):
        import app_gui as A
        return [A.DB_FILE]

    def where(self):
        return f"Kept in {os.path.basename(self.files()[0])}. Every PC gets it with the next Global version."

    def make(self):
        import app_gui as A
        if not os.path.isfile(A.DB_FILE):
            A.write_db_rows([])
        return A.DB_FILE

    @staticmethod
    def _row(r):
        import acrdb
        import alt_forms as AF
        import app_gui as A
        x = r[4] if len(r) > 4 and isinstance(r[4], dict) else {}
        raw = (r[0], r[1], r[2], r[3], str(x.get(AF.ALT_COL) or ""), str(x.get(acrdb.FROM_COL) or ""))
        act = {"include": "Include", "omit": "Omit"}.get(A._action_kind(r[3]), "Exclude")
        return Row([_one(r[0]), _one(r[1]), _one(r[2]), _one(raw[4]), act], raw)

    def rows(self):
        import app_gui as A
        return _az(self._row(r) for r in A.read_db_rows() if _one(r[0]))

    def _twin(self, rows, vals, but=None):
        import app_gui as A
        ft, nd = A.fold(vals[0]), A.norm_def(vals[2])
        if any(r is not but and A.fold(r[0]) == ft and A.norm_def(r[2]) == nd for r in rows):
            raise WordsError(f"{vals[0]} is already in the database with this meaning.")

    @staticmethod
    def _alts(x, text):
        import alt_forms as AF
        forms = ", ".join(AF.parse_alts(text))
        if forms or x.get(AF.ALT_COL):
            x[AF.ALT_COL] = forms

    def _add(self, vals):
        import app_gui as A
        rows = A.read_db_rows()
        self._twin(rows, vals)
        x = {}
        self._alts(x, vals[3])
        new = [vals[0], vals[1] or "Acronym", vals[2], vals[4] or "Include", x]
        A.write_db_rows(rows + [new])
        return self._row(new)

    def _change(self, row, vals, col):
        """The other columns of the file stay. A new wording or new letters note the old, so loading his file again keeps
        the correction (acrdb.edit_meaning, correct_term)."""
        import acrdb
        import app_gui as A
        rows = A.read_db_rows()
        r = next((r for r in rows if self._row(r).raw == row.raw), None)
        if r is None:
            raise self._gone()
        if len(r) < 5 or not isinstance(r[4], dict):
            r[:] = list(r[:4]) + [{}]
        if col in (0, 2):
            self._twin(rows, vals, but=r)
        for at, same, note in ((0, A.fold, acrdb.TERM_FROM_COL), (2, A.norm_def, acrdb.FROM_COL)):
            if col == at and r[at] and same(r[at]) != same(vals[at]):
                had = [x for x in str(r[4].get(note) or "").split(" | ") if x]
                r[4][note] = " | ".join(had + [r[at]] if r[at] not in had else had)
        if col == 3:
            self._alts(r[4], vals[3])
        elif col == 4:
            r[3] = vals[4]
        else:
            r[col] = vals[col] or ("Acronym" if col == 1 else "")
        A.write_db_rows(rows)
        return self._row(r)

    def _remove(self, rows):
        import app_gui as A
        off = {r.raw for r in rows}
        had = A.read_db_rows()
        keep = [r for r in had if self._row(r).raw not in off]
        if len(keep) == len(had):
            raise self._gone()
        A.write_db_rows(keep)
        return len(had) - len(keep)


def lists(config_dir):
    from wordsheets import Exclusions, Ordinary, Wall     # the ones that are workbooks (it builds on this file)
    return [k(config_dir) for k in (Banned, Wall, Dictionaries, Database, Exclusions, Ordinary, Fixes)]


# ------------------------------------------------------------------ Undo, one for the page
def _bytes(p):
    try:
        with open(p, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


def _print(p):
    b = _bytes(p)
    return hashlib.sha256(b).hexdigest() if b is not None else None


class History:
    """The changes made on the page while the app runs, newest last: [(list, its pick, words, {file: before}, {file: print after})]."""

    def __init__(self):
        self.done = []

    def last(self):
        """(list, words) Undo would take back, or None."""
        return (self.done[-1][0], self.done[-1][2]) if self.done else None

    def run(self, lst, words, fn):
        """fn() and what it returns; a change that wrote something can be undone."""
        before, pick = {p: _bytes(p) for p in lst.files()}, lst.pick
        got = fn()
        after = {p: _print(p) for p in lst.files()}
        if any(after[p] != (hashlib.sha256(b).hexdigest() if b is not None else None) for p, b in before.items()):
            self.done = (self.done + [(lst, pick, words, before, after)])[-KEEP:]
        return got

    def aside(self, lst, fn):
        """fn() writes the list's file without changing the list (an export noted in it): Undo still works after it."""
        was = {p: _print(p) for p in lst.files()}
        got = fn()
        now = {p: _print(p) for p in lst.files()}
        if self.done and self.done[-1][0] is lst and self.done[-1][4] == was:
            self.done[-1] = self.done[-1][:4] + (now,)
        return got

    def undo(self):
        """Takes back the last change: (list, words). The list shows the part it was made in."""
        if not self.done:
            raise WordsError("Nothing to undo on this page.")
        lst, pick, words, before, after = self.done[-1]
        why = lst.held()
        if why:
            raise WordsError(why)
        if {p: _print(p) for p in before} != after:
            self.done.pop()
            raise WordsError(f"{lst.title} was changed somewhere else since, so this change cannot be taken back.")
        with lst._writing():
            for p, b in before.items():
                if b is None:
                    if os.path.exists(p):              # not there before, nor written by this change: nothing to take away
                        os.remove(p)
                    continue
                tmp = p + ".undo.tmp"
                try:
                    with open(tmp, "wb") as f:
                        f.write(b)
                    os.replace(tmp, p)
                finally:
                    if os.path.exists(tmp):                # the file was held after all: nothing is left beside it
                        os.remove(tmp)
        self.done.pop()
        lst.pick = pick
        lst.forget()
        return lst, words
