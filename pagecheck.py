"""Check a Draft on Page Numbers (4.349.0, XP-4 of open item 272): each section of a Word draft, what its first page
should read and what it reads, and why; and the same draft put right in a copy. The reading and the fixes are the
production check's own (prodengine/pe/sections.py, prodfix.py): this is the page numbers alone, in one list.

  rows(path, std)      [{"name", "says", "why", "ok", "fix"}] in the draft's order
  put_right(...)       the copy, its rows again, and what changed

The draft is only read. Rules only (No AI); nothing leaves the PC."""
import copy
import os
import re

import prodfix as PF
import prodrules as PRL
from prodengine.engine.pkg import Package
from prodengine.pe import pagenum as PN, sections as S

RULES = ("P1", "P2", "P3", "P6", "P7", "P14", "P15", "P16")
FIXES = ("heading_numbering", "chapter_breaks", "page_by_hand", "page_numbers", "page_field_clean")
RIGHT, PUT_RIGHT = "Right.", "Put right."
BY_LAYOUT = " The header and footer have to be built first; this fix does not build them."


def _name(s, part, hd):
    """The section as he knows it: 4 Technical, A Resumes, else its part."""
    m = re.fullmatch(r"Heading (\d)", s.first_style or "")
    if m and s.first_text:
        lvl = int(m.group(1))
        return f"{PN.section(lvl, s.chapters.get(lvl, 1), hd)} {s.first_text}"
    return s.first_text or part["name"]


def _says(s, part):
    if part.get("numbers") is None:
        return f"Should have no page number. {'Shows one.' if 'PAGE' in s.footers['default'].fields else 'Has none.'}"
    return S._should(s)


def rows(path, std):
    std = PRL.engine_ready(copy.deepcopy(std))
    with open(path, "rb") as f:                              # read once: a file open in Word is only read
        pkg = Package.from_bytes(f.read())
    sm = S.map_sections(pkg, std)
    found = [f for f in S.audit(sm, std) if f.rule in RULES]
    out = []
    for s in sm.sections:
        part = S._part(sm, s.part)
        says, mine = _says(s, part), [f for f in found if f.where == s.first_para and f.rule != "P3"]
        why = []
        for f in mine:
            t = re.sub(r"^Section \d+ \(.*?\): ", "", f.what) if part["name"] not in f.what else f.what.split(f"({part['name']}): ", 1)[-1]
            t = t[len(S._should(s)):].strip() if t.startswith(S._should(s)) else t.strip()
            if f.rule == "P7":
                t = "This part has none."
            if f.rule in ("P6", "P7"):
                t += BY_LAYOUT
            if t and t not in why:
                why.append(t)
        if s.first_style and not mine and not s.chapter_start and s.i and "start" not in s.expected and s.first_style not in ("Heading 1", "Heading 7"):
            continue                                         # a page that only carries on, and is right
        out.append({"name": _name(s, part, sm.heads), "says": says, "why": " ".join(why) or RIGHT, "ok": not mine,
                    "fix": any(f.rule not in ("P6", "P7") for f in mine), "para": s.first_para})
        for c in (c for c in sm.inside if c.section == s.i):
            out.append({"name": c.text, "says": "Should start its own page numbers. Carries on from the section before.",
                        "why": f"This {c.style} is inside the section before it, with no section break ahead of it."
                               + ("" if c.break_possible else " A table is right above it, so the break is put in by hand."),
                        "ok": False, "fix": c.break_possible, "para": c.para})
    return out


def plan(path, std):
    """The fixes that page numbers take, and only those with something to do."""
    std = PRL.engine_ready(copy.deepcopy(std))
    with open(path, "rb") as f:
        pkg = Package.from_bytes(f.read())
    has = {f.rule for f in S.audit(S.map_sections(pkg, std), std)}
    on = {"chapter_breaks", "page_by_hand", "page_numbers"}
    on |= {"page_field_clean"} if "P5" in has else set()
    on |= {"heading_numbering"} if "P16" in has else set()
    return {"on": [f["key"] for f in PF.FIXES if f["key"] in on]}


def put_right(path, folder, std, word=None, **k):
    """(the job, the copy's rows): each row that was wrong and is right now says so."""
    was = [r for r in rows(path, std) if not r["ok"]]
    p = plan(path, std)
    p["word_update"] = word is not None                      # the contents read the numbers when Word updates them
    job = PF.run(path, folder, std, p, word=word, **k)
    now = rows(job.copy, std)
    names = {re.sub(r"^\S+ ", "", r["name"]) for r in was} | {r["name"] for r in was}
    for r in now:
        if r["ok"] and (r["name"] in names or re.sub(r"^\S+ ", "", r["name"]) in names):
            r["why"] = PUT_RIGHT
    return job, now
