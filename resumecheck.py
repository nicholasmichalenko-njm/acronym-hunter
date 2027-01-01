"""What an effort keeps of its resumes (4.369.0, RP-1, open item 301; claude/stationkeeper-tool-gaps-direction.md, "Resumes and past
performance check", calls a, d, e and h): the files listed, the words under each heading as last read, and Nicholas's answer on each.

Store(ws): resume_check.json in the effort's working folder
  .files [{"doc": the document on Documents, "name", "who": typed by hand or "", "renamed": {heading id: words}, "marks": {heading id:
          {"st", "note", "by", "at", "of": the words it was given on}}, "read": {"version", "label", "at", "heads": {id: name}, "top",
          "cells"} or None, "error", "tried": the version that could not be read}]
  .add(doc, name)  .take_out(doc)  .of(doc)  .mark(doc, hid, st, note, by)  .accept(doc, hid, words)  .save() -> .saved
  .asks: what the solicitation asks for, as he confirmed it (resumeasks)
  .held: the file is there and can't be read now
take(file, got, heads, version, label)   what was read, put in        failed(file, why, version, label)   the last reading stays
cell(file, head) -> {"st": text, empty, missing or unread, "text", "maybe", "under", "mark", "note", "was"}
who(file) -> (name, the line under it)   counts(files, heads)   says(counts)   export(path, files, heads, asks)
An answer is kept with the words it was given on. The next version's cell keeps it while those words are the same; when they change
the cell is asked again and says what the answer was. No Qt; rules only (No AI); no resume is changed and nothing leaves the PC."""
import datetime
import hashlib
import json
import os
import re

import resumeread as RR

FILE, FORMAT = "resume_check.json", 1                 # formats.py "resume check"
OK, CHANGE, NOT = "ok", "change", "not"
WORDS = {OK: "OK", CHANGE: "Needs a Change", NOT: "Not Needed"}
UNREAD = "unread"
SAYS = {RR.MISSING: "Heading missing", RR.EMPTY: "Nothing under this heading", UNREAD: "Not read yet"}
OPEN = "Not looked at yet"
_NOT_NAMES = {"resume", "resumes", "curriculum vitae", "cv", "key personnel", "key personnel resume", "personnel resume", "biography"}


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _of(c):
    """The words of a cell, as an answer is tied to them: spaces and line ends do not count."""
    return c["st"] + ":" + hashlib.sha256(" ".join((c.get("text") or "").split()).encode("utf-8")).hexdigest()[:16]


class Store:
    def __init__(self, ws):
        self.path, self.saved, self.held = ws.p(FILE), True, False
        self.asks = []                                      # 4.369.0 (RP-2): what the solicitation asks for (resumeasks)
        self.files, self.writable = self._read()

    def _read(self):
        """(files, may it be written)"""
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            rows = d["files"]
            for x in rows:
                x["doc"] = str(x["doc"])
                for k, v in (("name", ""), ("who", ""), ("error", ""), ("tried", ""), ("read", None)):
                    x.setdefault(k, v)
                x["renamed"], x["marks"] = dict(x.get("renamed") or {}), dict(x.get("marks") or {})
            self.asks = [dict({"kind": "", "head": "", "on": True, "from": "", "text": "", "new": False}, **a) for a in d.get("asks") or [] if a.get("id") and a.get("words")]
            return rows, int(d.get("format") or 0) <= FORMAT
        except FileNotFoundError:
            return [], True
        except (ValueError, KeyError, TypeError, AttributeError):
            try:
                os.replace(self.path, re.sub(r"\.json$", "", self.path) + f".damaged-{datetime.datetime.now():%Y%m%d-%H%M%S}.json")
                return [], True
            except OSError:
                return [], False
        except OSError:                                    # held by another program: never written over
            self.held = True
            return [], False

    def save(self):
        import workspace as W
        self.saved = False
        if self.writable:
            try:
                W.write_json(self.path, {"format": FORMAT, "files": self.files, "asks": self.asks})
                self.saved = True
            except OSError:
                import diag
                diag.swallowed()
        return self.saved

    def of(self, doc):
        return next((f for f in self.files if f["doc"] == doc), None)

    def add(self, doc, name):
        if self.of(doc) is None:
            self.files.append({"doc": doc, "name": name, "who": "", "renamed": {}, "marks": {}, "read": None, "error": "", "tried": ""})
            self.save()
        return self.of(doc)

    def take_out(self, doc):
        self.files = [f for f in self.files if f["doc"] != doc]
        return self.save()

    def mark(self, doc, hid, st, note="", by=""):
        """The answer on one cell ("" takes it back). False when there is nothing there to answer that way."""
        f = self.of(doc)
        c = ((f or {}).get("read") or {}).get("cells", {}).get(hid)
        if c is None or st == OK and c["st"] != RR.TEXT:
            return False
        if st:
            f["marks"][hid] = {"st": st, "note": " ".join(str(note or "").split()), "by": by, "at": _now(), "of": _of(c)}
        else:
            f["marks"].pop(hid, None)
        self.save()
        return True

    def accept(self, doc, hid, words):
        """This file calls the heading something else ("" forgets it). The caller reads the file again."""
        f = self.of(doc)
        if words:
            f["renamed"][hid] = words
        else:
            f["renamed"].pop(hid, None)
        return self.save()


def take(f, got, heads, version, label=""):
    f["read"] = {"version": version, "label": label, "at": _now(), "heads": {h["id"]: h["name"] for h in heads}, "top": got["top"], "cells": got["cells"]}
    f["error"], f["tried"] = "", ""


def failed(f, why, version, label=""):
    f["error"], f["tried"] = why, version


def cell(f, head):
    r = f.get("read") or {}
    c = (r.get("cells") or {}).get(head["id"])
    if c is None or RR.norm(r["heads"].get(head["id"], "")) != RR.norm(head["name"]):
        return {"st": UNREAD, "text": "", "maybe": "", "under": "", "mark": "", "note": "", "was": ""}
    m = f["marks"].get(head["id"]) or {}
    same = bool(m) and m.get("of") == _of(c)
    return dict(c, mark=m.get("st", "") if same else "", note=m.get("note", ""), was=m.get("st", "") if m and not same else "")


def who(f):
    """Who the resume is for: what he typed, else the first two lines above the first heading, else the document's name."""
    got = named(f)
    return got if got[0] else (f["name"], "")


def named(f):
    """who(), and ("", "") where only the document's name is left (4.382.0, NC-1: that is no right spelling of a person's)."""
    if f.get("who"):
        return f["who"], ""
    got = []
    for t in (f.get("read") or {}).get("top") or []:
        t = re.sub(r"^(?:proposed\s+)?(?:name|role|position|title|labor category)\s*:\s*", "", " ".join(t.split()), flags=re.I)
        if t and len(t) <= 60 and RR.norm(t) not in _NOT_NAMES and not RR._FILL.search(t):
            got.append(t)
    return (got[0], got[1] if len(got) > 1 else "") if got else ("", "")


def state(c):
    """One word for a cell: "unread", "missing" (or empty), "change", "ok", "not" or "open"."""
    if c["st"] == UNREAD:
        return UNREAD
    return c["mark"] or ("open" if c["st"] == RR.TEXT else "missing")


def counts(files, heads):
    n = dict.fromkeys(("missing", CHANGE, "open", OK, NOT, UNREAD), 0)
    for f in files:
        for h in heads:
            n[state(cell(f, h))] += 1
    return n


def says(n):
    out = [f"{n['missing'] or 'none'} missing or empty", f"{n[CHANGE] or 'none'} need{'s' if n[CHANGE] == 1 else ''} a change", f"{n['open'] or 'none'} not looked at yet"]
    if n[UNREAD]:
        out.append(f"{n[UNREAD]} not read yet")
    s = ", ".join(out)
    return s[0].upper() + s[1:] + "."


def export(path, files, heads, asks=()):
    """A row for each heading of each resume, in the order shown."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    import cwords
    import resumeasks as RA
    wb = Workbook(); ws = wb.active; ws.title = "Resumes"
    ws.append(["Person", "File", "Version", "Heading", "What the RFP asks for", "What it says", "Decision", "Note"])
    for f in files:
        a, b = who(f)
        for h in heads:
            c = cell(f, h)
            ws.append([re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", str(x)) for x in
                       (a + (f", {b}" if b else ""), f["name"], (f.get("read") or {}).get("label", ""), h["name"], "; ".join(RA.of(asks, h["id"], heads)), c["text"][:32000] or SAYS.get(c["st"], ""),
                        WORDS.get(c["mark"]) or (OPEN if state(c) == "open" else ""), c["note"] if c["mark"] else "")])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, wd in zip("ABCDEFGH", (30, 30, 14, 26, 36, 80, 18, 40)):
        ws.column_dimensions[col].width = wd
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    cwords.words_only(wb).save(path)
    return path
