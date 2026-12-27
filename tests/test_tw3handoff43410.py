"""4.341.0 (TW-3, open item 263): the hand-off between Copy Review and Word's Technical Edit window, both ways, without Qt: what
goes to Word (open findings no macro fixes, never an answered one, a figure's word named only), what comes back (counts, said
beside the line and on the board, never done), when it goes away, and files that are damaged, newer or being written.
Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import donelist as DL, formats as F, ruleset as RS, standboard as SB, techedit as T, techword as TW, worklines as WL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp(); folder = os.path.join(tmp, "Stationkeeper Data")
draft = os.path.join(tmp, "Kestrel Volume II draft 2.docx")
place = {"doc": "d1", "name": "Kestrel Volume II", "draft": "v2", "label": "Draft 2", "file": "Kestrel Volume II draft 2.docx", "order": ["v1", "v2"], "ids": {}, "loose": "k"}


def f(rule, hit, sentence, para, start=0, level=T.CHECK, fix=""):
    return {"key": f"{rule}|{para}|{start}|{hit}", "rule": rule, "title": rule.title(), "level": level, "para": para, "start": start, "end": start + len(hit),
            "hit": hit, "fix": fix, "sentence": sentence}


found = [f("passive", "was reviewed", "It was reviewed by the board.", 4), f("doubled", "the the", "All the the crews.", 2, level=T.FIX, fix="the"),
         f("claims", "world-class", "A world-class bench.", 2, 9), f("wordy", "in order to", "In order to fly.", 1, fix="to"),
         f("long_sentence", "The crew", "The crew goes on.", 3), f("fig_spelling", "Kestrle", "Figure 1", 5)]
status = {found[4]["key"]: "Skipped"}


def sent():
    return json.load(open(os.path.join(folder, TW.OPEN), encoding="utf-8"))["drafts"]


check("written", TW.write_open(folder, draft, place, "full", found, status, reviewed=True) and F.number("technical edit for Word") == TW.FORMAT == 1)
e = sent()[os.path.basename(draft)]
check("open findings no macro fixes, in reading order; not one answered, not one the window finds itself",
      [x["rule"] for x in e["open"]] == ["wordy", "claims", "passive", "fig_spelling"], e["open"])
check("a figure's word is named, not looked for in the text", e["open"][3]["hit"] == "" == e["open"][3]["sentence"] and e["open"][3]["para"] == 5)
check("the draft, the level and when it was read", (e["draft"], e["level"], e["copy"]) == ("v2", "full", "") and len(e["reviewed"]) == 19)
e["reviewed"] = "2026-12-20 09:00:00"
json.dump({"format": 1, "drafts": {os.path.basename(draft): e, "Other.docx": {"draft": "o", "open": []}}}, open(os.path.join(folder, TW.OPEN), "w", encoding="utf-8"))
TW.write_open(folder, draft, place, "full", found, dict(status, **{found[0]["key"]: "Accepted"}), copy=os.path.join(tmp, "Kestrel Volume II draft 2 edited.docx"))
e = sent()[os.path.basename(draft)]
check("an answer takes its line away; the time read stays; the copy is named; the other draft is kept",
      [x["rule"] for x in e["open"]] == ["wordy", "claims", "fig_spelling"] and e["reviewed"] == "2026-12-20 09:00:00"
      and e["copy"] == "Kestrel Volume II draft 2 edited.docx" and "Other.docx" in sent(), e)
TW.write_open(folder, draft, place, "full", found, status)
check("the copy's name stays with the next answer", sent()[os.path.basename(draft)]["copy"].endswith("edited.docx"))


def word(text=None, **more):
    entry = dict({"draft": "v2", "at": "2026-12-24T10:00:00", "by": "Avery Finch", "kinds": [
        {"rule": "quotes", "found": 6, "fixed": 5, "left": 1, "hand": False}, {"rule": "serial_comma", "found": 2, "fixed": 2, "left": 0, "hand": False},
        {"rule": "passive", "found": 3, "fixed": 1, "left": 2, "hand": True}, {"rule": "xref_stale", "found": 2, "fixed": 2, "left": 0, "hand": False},
        {"rule": "doubled", "found": 0, "fixed": 0, "left": 0, "hand": False}, {"rule": "new_rule", "found": 4, "fixed": 4, "left": 0, "hand": False}]}, **more)
    with open(os.path.join(folder, TW.WORD), "w", encoding="utf-8-sig") as fh:
        fh.write(text if text is not None else json.dumps({"format": 1, "drafts": {more.get("name", os.path.basename(draft)): entry}}))


check("no report from Word: nothing to say", TW.facts(folder, "techedit", draft, place) == {})
word(); got = TW.facts(folder, "techedit", draft, place)
check("each line's counts, its rules added up; a rule with nothing found, or not known, is not said",
      got["word"] == {"numbers": "Done in Word, Dec 24, by Avery Finch: 7 fixed, 1 left. Copy Review checks it on the next draft.",
                      "plain": "Done in Word, Dec 24, by Avery Finch: 1 fixed, 2 left. Copy Review checks it on the next draft."}, got)
check("... and in all", got["word_says"] == "In Word, Dec 24, by Avery Finch: 8 fixed, 3 left.", got["word_says"])
check("cross-references are on Check a draft's line", list(TW.facts(folder, "formatting", draft, place)["word"]) == ["xrefs"])
check("acronyms have none", TW.facts(folder, "acronyms", draft, place) == {})
word(name="Kestrel Volume II draft 2 edited.docx", draft="")
check("the edited copy's report is this draft's", TW.facts(folder, "techedit", draft, place) != {})
word(name="Renamed in Word.docx")
check("a renamed file is known by the draft it names", TW.facts(folder, "techedit", draft, place) != {})
word(name="Kestrel Volume III.docx", draft="v9")
check("another draft's report is not shown", TW.facts(folder, "techedit", draft, place) == {})
word(at="2026-12-19T10:00:00")
check("a report from before Copy Review read the draft is not shown", TW.facts(folder, "techedit", draft, place) == {})
for what, text in (("damaged", '{"format": 1, "dra'), ("newer", '{"format": 2, "drafts": {}}'), ("another shape", '[1, 2]'), ("odd entries", '{"format": 1, "drafts": {"a": 3}}'), ("empty", "")):
    word(text)
    check(f"Word's file {what}: read as not there", TW.facts(folder, "techedit", draft, place) == {})
word(kinds=[{"rule": ["quotes"], "found": 1}, 7, {"rule": "quotes", "found": "many", "fixed": None}])
check("odd counts say nothing", TW.facts(folder, "techedit", draft, place) == {})
with open(os.path.join(folder, TW.OPEN), "w", encoding="utf-8") as fh:
    fh.write('{"format": 2, "drafts": {"x": 1}}')
check("a newer version's list for Word is not written over", TW.write_open(folder, draft, place, "full", found, status) is False
      and json.load(open(os.path.join(folder, TW.OPEN), encoding="utf-8"))["format"] == 2)
os.remove(os.path.join(folder, TW.OPEN))
word(); got = TW.facts(folder, "techedit", draft, place)
check("with no list sent, Word's report is still shown", bool(got))


class Rec:                                                # the work record as Copy Review left it
    def __init__(self, left):
        self.e = {"lines": {line: {"left": left, "total": 2 if left else 0} for job, line, _w, _r in WL.CHECKED if job == "techedit"}}

    def job(self, job, place):
        return self.e

    def earlier(self, job, place):
        return None


for left in (0, 1):
    a, b = DL.status("techedit", {}, Rec(left), place), DL.status("techedit", got, Rec(left), place)
    check(f"done in Word changes no count and no state ({left} left)", all(a[k] == b[k] for k in ("done", "of", "part", "state", "says")) and b["word"] and not a["word"], (a["says"], b["says"]))
row = next(x for x in b["lines"] if x["line"] == "numbers")
check("the line carries the words, still not done", row["word"].startswith("Done in Word") and not row["done"] and not any("word" in x for x in a["lines"]))
check("the board says it after what is done and before what is next, so a long line does not hide it", " done, 6 answered so far. In Word, Dec 24, by Avery Finch: 8 fixed, 3 left. Next: " in SB.job_row(b)["says"] and "Word" not in SB.job_row(a)["says"], SB.job_row(b)["says"])

says = {r for r, m in RS.WRITING_META.items() if "Word:" in m[2]}
check("Rules names a Word tool for just the kinds the window fixes", says == set(TW.FIXES) - {"banned"}, says ^ (set(TW.FIXES) - {"banned"}))
check("every kind the window fixes is a rule on a line", not [r for r in TW.FIXES if r not in TW.LINE])
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
