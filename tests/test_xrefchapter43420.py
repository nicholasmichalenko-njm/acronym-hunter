"""4.342.0: chapter-style numbers (Table 2-7) in the cross-reference check are one number, not Tables 2 to 7; ranges and
lists of them count every one; and a plain range (Tables 3-5) still reads as a range. Made-up Kestrel drafts."""
import os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docxw
import finalcheck as FC
import xrefcheck as X

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
CH = [f"2-{k}" for k in range(1, 7)]
PLAIN = [str(k) for k in range(1, 7)]
EN, NB = "\u2013", "\u2011"


def draft(captions, *mentions, kind="Table"):
    """A draft with these captions, each beside its own table, and these sentences; the path."""
    d = docxw.Doc()
    d.heading("2 Kestrel", 1)
    for m in mentions:
        d.para(m)
    for c in captions:
        d.table(["Item", "kg"], [["Radiator", "12"]], [3000, 2000]); d.para(f"{kind} {c}. Kestrel masses")
        d.para("Next.")
    p = os.path.join(tmp, f"d{len(os.listdir(tmp))}.docx"); d.save(p)
    return p


def found(captions, *mentions, **kw):
    """The problems' own words, cut to what and which."""
    out = []
    for q in X.check(draft(captions, *mentions, **kw))["problems"]:
        if q["kind"].endswith("not found"):
            out.append(q["text"].split(",")[0].replace("the text mentions ", "") + " not found")
        else:
            out.append(q["text"].split(" is not referred")[0] + " unmentioned" if "never" in q["kind"] else q["kind"])
    return out


def clean(name, captions, *mentions, **kw):
    got = found(captions, *mentions, **kw)
    check(name, got == [], got)


def gives(name, want, captions, *mentions):
    got = found(captions, *mentions)
    check(name, got == want, got)


# the reported fault
clean("Tables 2-1 to 2-6, each mentioned on its own", CH, *[f"Table {n} lists the masses." for n in CH])
clean("... with an en dash", CH, *[f"Table {n.replace('-', EN)} lists the masses." for n in CH])
clean("... with a dot (2.1)", [n.replace("-", ".") for n in CH], *[f"Table {n.replace('-', '.')} lists it." for n in CH])
clean("... captions typed with an en dash", [n.replace("-", EN) for n in CH], *[f"Table {n} lists it." for n in CH])
gives("a chapter number with no caption is one problem, not six", ["Table 2-7 not found"], CH, "See Tables 2-1 to 2-6 and Table 2-7.")
gives("... and in a draft numbered 1, 2, 3", ["Table 2-7 not found"], ["1", "2"], "Tables 1 and 2 list it; see Table 2-7.")
# ranges of chapter numbers
for words in ("Tables 2-1 to 2-6", "Tables 2-1 through 2-6", f"Tables 2-1{EN}2-6", f"Tables 2-1 {EN} 2-6", "Tables 2-1 - 2-6",
              f"Tables 2{EN}1 to 2{EN}6", f"Tables 2{NB}1 to 2{NB}6", "Table 2-1 to Table 2-6", "Table 2-1 through Table 2-6",
              f"Tables 2-1{EN}6", "Tables 2-1 to 6"):
    clean(f"a range: {ascii(words)}", CH, f"{words} list the masses.")
gives("a range past the last caption names the missing one", ["Table 2-7 not found"], CH, "Tables 2-1 to 2-7 list it.")
gives("a range that stops short leaves the rest unmentioned", ["Table 2-6 unmentioned"], CH, "Tables 2-1 to 2-5 list it.")
clean("a range over two chapters", ["2-1", "2-2", "2-3", "3-1", "3-2"], "Tables 2-1 to 3-2 list it.")
clean("a range with a letter (A1 to A3)", ["A1", "A2", "A3"], "Tables A1 to A3 list it.")
# lists
clean("a list of chapter numbers", ["2-1", "2-2", "2-3"], "Tables 2-1, 2-2 and 2-3 list it.")
clean("... with a comma before and", ["2-1", "2-2", "2-3"], "Tables 2-1, 2-2, and 2-3 list it.")
clean("a list with a range in it", CH, "Tables 2-1, 2-3 to 2-5, and 2-6 list it, after Table 2-2.")
# plain numbers read as before
for words in ("Tables 1 to 6", "Tables 1 through 6", "Tables 1-6", "Tables 1 - 6", f"Tables 1{EN}6", "Tables 1-3 and 4-6", "Table 1-6"):
    clean(f"a plain range: {ascii(words)}", PLAIN, f"{words} list the masses.")
gives("a plain range past the last caption", ["Table 7 not found"], PLAIN, "Tables 1-7 list it.")
gives("a second table on its own after a mention stays its own", ["Figure 2 not found"], ["1"], "Table 1 and Figure 2 show it.")
gives("a dash before an amount is not a range", [], ["2-1"], f"See Table 2-1 {EN} 40 hours of work.")
gives("... nor in a plain draft", [], ["1"], f"See Table 1 {EN} 40 hours of work.")
gives("a dash before a chapter number is a range, so a missing end is named", ["Table 2-3 not found"], ["2-1", "2-2"], f"See Table 2-1{EN}2-3.")
clean("numbers with a zero in front", ["2-01", "2-02", "2-03"], "Tables 2-01 to 2-03 list it.")
gives("backwards: both ends read, nothing made up", ["Table 2-2 unmentioned"], ["2-1", "2-2", "2-3"], "Tables 2-3 to 2-1 list it.")

# a non-breaking hyphen Word keeps as its own mark, not as text
p = draft(["2-1"], "Table 2@1 lists it.")
q = os.path.join(tmp, "nb.docx")
with zipfile.ZipFile(p) as a, zipfile.ZipFile(q, "w") as b:
    for i in a.namelist():
        t = a.read(i)
        if i == "word/document.xml":
            assert b"2@1" in t
            t = t.replace(b"2@1", b"2</w:t><w:noBreakHyphen/><w:t>1")
        b.writestr(i, t)
check("Word's own non-breaking hyphen", X.check(q)["problems"] == [], X.check(q)["problems"])

# where it shows: Submission Check
def line(captions, *mentions):
    return next(x for x in FC.run({"name": "Volume I", "docx": draft(captions, *mentions)})["lines"] if x["check"] == "Numbering and cross-references")


good = line(CH, *[f"Table {n} lists the masses." for n in CH])
check("Submission Check passes the made-up draft", good["status"] == FC.PASS, good)
bad = line(CH, "Tables 2-1 to 2-6 list it; see Table 2-7.")
check("... and still fails a real miss", bad["status"] == FC.FAIL and "Table 2-7" in bad["detail"], bad)
n = sum(checks)
print(f"CHAPTER NUMBERS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
