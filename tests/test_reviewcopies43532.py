"""4.353.2 (open item D61): a prepared Word file is never written over by another one. Two reviewers' PDFs put into the
same Word draft on the same day give two copies, each with its own reviewer's comments; two PDFs with the same name from
two folders do too; a copy worked on in Word since it was made is kept. The same PDF again, its copy not touched since,
is made again in place. Fictional (the Kestrel comments set)."""
import hashlib, os, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import redlinecopy as RC, redlineprep as RP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def second(src, dst):
    """Another reviewer's PDF: the same page and marks, other bytes."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    with open(dst, "ab") as f:
        f.write(b"\n% the second reviewer\n")
    return dst


def edit(docx):
    """The copy saved again with a change, as Word would."""
    with zipfile.ZipFile(docx, "a") as z:
        z.writestr("customXml/edited.xml", "<edited/>")


tmp = tempfile.mkdtemp()
COM = os.path.join(ROOT, "test_samples", "comments")
ONE = os.path.join(tmp, "one", "Volume I - Carter.pdf"); os.makedirs(os.path.dirname(ONE)); shutil.copyfile(os.path.join(COM, "C01_prose_commented.pdf"), ONE)
TWO = second(ONE, os.path.join(tmp, "two", "Volume I - Okafor.pdf"))
MINE = os.path.join(tmp, "Volume I.docx"); shutil.copyfile(os.path.join(COM, "C01_prose.docx"), MINE)

# ---- two reviewers into one Word draft
f = os.path.join(tmp, "Redlines")
a = RP.into_word(ONE, MINE, f); was = sha(a["path"])
b = RP.into_word(TWO, MINE, f)
check("the second reviewer's comments go into a copy of their own", a["path"] != b["path"] and len(RC.copies(f)) == 2, RC.copies(f))
check("... the first reviewer's copy is as it was", os.path.isfile(a["path"]) and sha(a["path"]) == was)
check("... each copy says whose PDF it holds", (RC.sidecar(a["path"]) or {}).get("source") == "Volume I - Carter.pdf"
      and (RC.sidecar(b["path"]) or {}).get("source") == "Volume I - Okafor.pdf")
check("... the state of each PDF names its own copy", RP.state(f, ONE)["copy"] == a["path"] and RP.state(f, TWO)["copy"] == b["path"])
c = RP.into_word(ONE, MINE, f)
check("the first PDF again, its copy not touched since: made again in place, no third copy", c["path"] == a["path"] and len(RC.copies(f)) == 2, RC.copies(f))
c = RP.into_word(TWO, MINE, f)
check("... and the second PDF again finds its own copy", c["path"] == b["path"] and len(RC.copies(f)) == 2, RC.copies(f))
edit(a["path"]); was = sha(a["path"])
c = RP.into_word(ONE, MINE, f)
check("the first copy worked on in Word, then the PDF again: the work is kept, a new copy is made",
      c["path"] not in (a["path"], b["path"]) and sha(a["path"]) == was and len(RC.copies(f)) == 3, RC.copies(f))
check("... and the new one is the PDF's newest", RP.state(f, ONE)["copy"] == c["path"], RP.state(f, ONE))
other = os.path.join(tmp, "other", "Volume I.docx"); os.makedirs(os.path.dirname(other)); shutil.copyfile(MINE, other); edit(other)
n = len(RC.copies(f))
c = RP.into_word(TWO, other, f)
check("the same PDF into another Word file of the same name: a copy of its own", c["path"] != b["path"] and len(RC.copies(f)) == n + 1, RC.copies(f))

# ---- a Word file made from the PDF: two PDFs of one name
g = os.path.join(tmp, "Redlines two")
SAME = second(ONE, os.path.join(tmp, "three", os.path.basename(ONE)))
a = RP.prepare(ONE, g); was = sha(a["path"])
b = RP.prepare(SAME, g)
check("two reviewers' PDFs with the same name each keep their Word file", a["path"] != b["path"] and sha(a["path"]) == was, RC.copies(g))
c = RP.prepare(ONE, g)
check("... the first again, not touched since: made again in place", c["path"] == a["path"] and len(RC.copies(g)) == 2, RC.copies(g))
edit(a["path"]); was = sha(a["path"])
c = RP.prepare(ONE, g)
check("... worked on in Word since: kept, and a new one is made", c["path"] != a["path"] and sha(a["path"]) == was, RC.copies(g))
os.remove(b["path"] + RC.SIDE)
was = sha(b["path"])
c = RP.prepare(SAME, g)
check("a copy with no record of its own is never written over", c["path"] != b["path"] and sha(b["path"]) == was, RC.copies(g))

n = sum(checks)
print(f"TEST REVIEWCOPIES 43532 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
