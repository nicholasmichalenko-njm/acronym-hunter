"""4.197.0 (FU4; claude/stationkeeper-acronyms-direction.md, "First use: ...", design 4; his answer FUD1 of 2026-12-14
18:47 MT, "Either place, one set of answers"). The app writes every finding of a volume with its answer to
first_use_fixes.json (format 2) as answers change; the Word form writes its own answers to first_use_word.json; the
app reads that file back and the later answer wins. A fix made in Word is Fixed in Word. A format 1 file is read and
carried over. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import firstusefix as FX
import formats

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


class WS:
    def __init__(self):
        self.d = {}

    def get(self, k, default=None):
        return self.d.get(k, default)

    def set(self, k, v):
        self.d[k] = json.loads(json.dumps(v))


def finding(kind, term, where, para=2):
    return {"term": term, "definition": f"{term} words", "kind": kind, "para": para, "first": (para - 1, 4, 7),
            "spelled": [], "where": where, "edits": [{"para": para, "context": where, "at": 4, "find": term,
                                                      "replace": f"{term} words ({term})"}]}


effort = os.path.join(tempfile.mkdtemp(), "Kestrel")             # its Stationkeeper Data folder is beside it, in this temp folder
data = FX.path(effort)
os.makedirs(os.path.dirname(data), exist_ok=True)
ws = WS()
F1 = finding("before", "KGS", "The KGS links each site.")
F2 = finding("again", "KPO", "The Kestrel Program Office (KPO) meets weekly.", 3)
F3 = finding("once", "QRV", "The Quick Response Vehicle (QRV) weighs 40 kg.", 4)
U = {"term": "ZNT", "definition": "", "kind": "unlisted", "para": 5, "first": (4, 0, 3), "spelled": [], "where": "ZNT relay"}
ALL = [F1, F2, F3, U]

# 1. a format 1 file (Stationkeeper 4.155.0 to 4.196.0) with another volume: read and carried over
with open(data, "w", encoding="utf-8") as fh:
    json.dump({"format": 1, "written": "2026-12-10 09:00", "volumes": {"Management": {"draft": "Mgmt.docx", "checked": "2026-12-10 09:00",
               "fixes": [{"term": "KPO", "definition": "Kestrel Program Office", "kind": "before", "para": 1,
                          "where": "The KPO signs off.", "edits": []}]}}}, fh)
FX.answer(ws, "Technical", F1, FX.FIX)
FX.answer(ws, "Technical", F2, FX.LEAVE)
p = FX.write_shared(effort, ws, "Technical", os.path.join(effort, "Tech.docx"), ALL)
d = json.load(open(p, encoding="utf-8"))
check("written as format 2", d.get("format") == 2 == FX.FORMAT, d.get("format"))
tech = d["volumes"].get("Technical", {})
check("every finding of the volume is written, with its key and answer (the unlisted one is not)",
      [(x["term"], x["answer"]) for x in tech.get("findings", [])] == [("KGS", "fix"), ("KPO", "leave"), ("QRV", "")]
      and all(x["key"] == FX.key(f) for x, f in zip(tech["findings"], ALL)), tech)
check("each answer has the time it was given", all(x.get("answered") for x in tech["findings"][:2])
      and not tech["findings"][2].get("answered"))
check("each finding keeps its edits and the words around it (the sentence the Word form shows)",
      tech["findings"][0]["edits"] and tech["findings"][0]["where"] == "The KGS links each site.")
mg = d["volumes"].get("Management", {})
check("the format 1 volume is carried over: its fixes become findings answered Fix",
      [(x["term"], x["answer"]) for x in mg.get("findings", [])] == [("KPO", "fix")] and mg.get("draft") == "Mgmt.docx", mg)
check("a format 1 file is kept beside it once, as it was", os.path.exists(p + ".before-format-2"))

# 2. the Word form's own file: read back, the later answer wins
wp = FX.word_path(effort)
check("the Word file sits beside it", os.path.dirname(wp) == os.path.dirname(p) and os.path.basename(wp) == "first_use_word.json")
check("no Word file: nothing changes", FX.merge_word(ws, effort, "Technical") == 0)
t_app = FX.answered(ws, "Technical")[FX.key(F1)]
with open(wp, "w", encoding="utf-8") as fh:
    json.dump({"format": 1, "volumes": {"Technical": {"answers": {
        FX.key(F1): {"answer": "leave", "at": "2000-01-01 00:00:00"},        # older than the app's Fix: the app's stands
        FX.key(F2): {"answer": "fixed", "at": "2999-01-01 00:00:00"},        # fixed in Word, after the app's Leave
        FX.key(F3): {"answer": "fix", "at": "2999-01-01 00:00:00"},          # answered only in Word
        "again|ZZZ|gone": {"answer": "leave", "at": "2999-01-01 00:00:00"}}}}}, fh)
n = FX.merge_word(ws, effort, "Technical")
got = FX.answers(ws, "Technical")
check("Word's newer answers are taken (3 of 4; the gone finding is kept too)", n == 3 and got.get(FX.key(F2)) == FX.FIXED
      and got.get(FX.key(F3)) == FX.FIX, (n, got))
check("an older Word answer does not undo the app's", got.get(FX.key(F1)) == FX.FIX and FX.answered(ws, "Technical")[FX.key(F1)] == t_app)
check("read again: nothing new", FX.merge_word(ws, effort, "Technical") == 0)
p = FX.write_shared(effort, ws, "Technical", os.path.join(effort, "Tech.docx"), ALL)
tech = json.load(open(p, encoding="utf-8"))["volumes"]["Technical"]
check("the shared file now carries Fixed in Word and Word's Fix", [x["answer"] for x in tech["findings"]] == ["fix", "fixed", "fix"])
check("a broken Word file is left alone", (open(wp, "w").write("{not json"), FX.merge_word(ws, effort, "Technical"))[1] == 0)

# a newer app's file is never dropped
with open(p, "w", encoding="utf-8") as fh:
    json.dump({"format": 3, "volumes": {"Other": {"findings": [], "new": True}}}, fh)
p = FX.write_shared(effort, ws, "Technical", os.path.join(effort, "Tech.docx"), ALL)
d = json.load(open(p, encoding="utf-8"))
check("a newer format's file keeps its other volumes", d["volumes"].get("Other", {}).get("new") is True, d)

# 3. the format number is listed and the words
check("formats.py lists the first-use answers file at 2", formats.FORMATS.get("first use answers", ("", "", 0))[2] == 2)
check("Fixed in Word is a word of its own", FX.WORDS.get(FX.FIXED) == "Fixed in Word" and FX.WORDS.get(FX.FIX) == "Fix")

print(f"FIRST USE WORD 4197 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
