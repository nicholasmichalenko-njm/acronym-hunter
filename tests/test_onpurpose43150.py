"""4.315.0 (BD-E): choices made on purpose (onpurpose.py): kept with the term and its sentence, found again in a reworked draft, said when
undone, put back as a tracked change in a copy, and shown as Word comments that Stationkeeper can take out again. Fictional content."""
import json, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import acrfix as F, docxw, effort as E, onpurpose as OP, setupcomments as SC, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def draft(name, *paras):
    d = docxw.Doc(); d.heading("1 Kestrel", 1)
    for p in paras:
        d.para(p)
    p = os.path.join(tmp, name); d.save(p); return p


def texts(path):
    with zipfile.ZipFile(path) as z:
        from lxml import etree
        return [F._text(p) for p in F._paras(etree.fromstring(z.read("word/document.xml")))]


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
V, T, M = "Volume I", "GCS", "Ground Control Station"
s1 = "Our team flies the kestrel from one GCS in every season."
s2 = "The Ground Control Station (GCS) sits beside the runway and holds two seats."
s3 = "Crews rest between flights."
d1 = draft("one.docx", s1, s2, s3)
at = {t: i for i, t in enumerate(texts(d1))}
a = s1.index("GCS")
c = OP.mark(ws, V, d1, T, M, at[s1], a, a + 3, "The summary is read by executives", "Dana Reed")
b = s2.index("Ground")
OP.mark(ws, V, d1, T, M, at[s2], b, b + len("Ground Control Station (GCS)"), "", "Dana Reed")
got = OP.choices(ws, V)
check("a choice keeps the sentence, how it is written, why, who and the draft", (c["sentence"], c["how"], c["written"], c["reason"], c["who"], c["draft"], c["first"])
      == (s1, "term", "GCS", "The summary is read by executives", "Dana Reed", "one.docx", True), c)
check("two choices for one term; the second is spelled out", [x["how"] for x in got] == ["term", "both"], got)
check("another volume has none", OP.choices(ws, "Volume II") == [])
st = lambda p, v=V: [r["state"] for r in OP.check(OP.choices(ws, v), p)]
check("the same draft: both kept", st(d1) == ["kept", "kept"], OP.check(got, d1))

d2 = draft("two.docx", "In every season our team flies the kestrel from just one GCS.", s2.replace("two seats", "three seats"), s3)
check("reworked sentences, the choices still there: no false alarm", st(d2) == ["kept", "kept"], OP.check(got, d2))

now = "Our team flies the kestrel from one Ground Control Station (GCS) in every season."
d3 = draft("three.docx", s3, now, "The GCS sits beside the runway and holds two seats.")
r = OP.check(got, d3)
check("undone: said with what it was and what it is now", [x["state"] for x in r] == ["undone", "undone"] and r[0]["was"] == "GCS" and r[0]["now"] == "Ground Control Station (GCS)"
      and r[1]["was"] == "Ground Control Station (GCS)" and r[1]["now"] == "GCS", r)
out = os.path.join(tmp, "three back.docx"); before = open(d3, "rb").read()
F.fix(d3, out, [OP.put_back(x) for x in r])
tx = texts(out)
check("put back: both read as they were", s1 in tx and s2 in tx, tx)
check("... as tracked changes, in a copy; the draft is not written", b"<w:ins " in zipfile.ZipFile(out).read("word/document.xml") and open(d3, "rb").read() == before)
check("... and the copy checks as kept", st(out) == ["kept", "kept"])

d4 = draft("four.docx", s3, "The kestrel is flown by two people.")
check("the term is gone: said, with nothing to put back", st(d4) == ["gone", "gone"] and OP.put_back(OP.check(got, d4)[0]) is None)
d5 = draft("five.docx", "The Ground Control Station (GCS) is new.", "Much later in the text a person reads about the GCS again.")
r = OP.check(got, d5)
check("a sentence that was cut: the first use answers for a choice about the first use", r[0]["state"] == "undone" and r[0]["now"] == "Ground Control Station (GCS)", r)
check("... and a choice about a later place is gone, never a guess", r[1]["state"] in ("kept", "gone"), r)
d6 = draft("six.docx", s1.replace("GCS", "ground-control stations (GCSs)"), s2)
r = OP.check(got, d6)
check("a plural, hyphens and capitals are still the term's words", r[0]["state"] == "undone" and r[0]["now"] == "ground-control stations (GCSs)", r)
twin = draft("twin.docx", s1.replace("GCS", M + " (GCS)"), s1)
check("two sentences alike, one with the choice: kept", st(twin)[0] == "kept", OP.check(got, twin))
d7 = draft("seven.docx", s1.replace("GCS", M), s2)
check("the words alone, where the acronym stood, is undone too", OP.check(got, d7)[0]["now"] == M and st(d7)[0] == "undone")

# before: the comments
cop = os.path.join(tmp, "with comments.docx")
n = OP.with_comments(d2, cop, OP.choices(ws, V))
says = SC.comments_of(cop)
check("a copy with a comment on each choice, by Stationkeeper", n == 2 and [x[0] for x in says] == ["Stationkeeper"] * 2, says)
check("... it says what was chosen, why and by whom", "On purpose" in says[0][1] and "GCS" in says[0][1] and "read by executives" in says[0][1] and "Dana Reed" in says[0][1], says)
check("... the words of the draft do not change", texts(cop) == texts(d2) and SC.count(cop) == 2 and SC.count(d2) == 0)
more = os.path.join(tmp, "again.docx"); OP.with_comments(cop, more, OP.choices(ws, V))
check("made again from a copy that has them: not twice", SC.count(more) == 2, SC.comments_of(more))
import shutil
mix = os.path.join(tmp, "mix.docx"); shutil.copy(d2, mix); SC.AUTHOR, was = "Sam Ito", SC.AUTHOR
SC.add_at(mix, {at[s1]: ["Check this"]}); SC.AUTHOR = was
OP.with_comments(mix, more, OP.choices(ws, V)); OP.take_out(more)
check("taken out: a person's own comment stays", SC.comments_of(more) == [("Sam Ito", "Check this")] and texts(more) == texts(d2), SC.comments_of(more))

# the macros' file
p = OP.write_shared(path, ws, V, d2)
sh = json.load(open(p, encoding="utf-8"))
row = sh["volumes"][V]["choices"][0]
check("the macros' file: each choice still in the draft, its place and its comment", sh["format"] == 1 and len(sh["volumes"][V]["choices"]) == 2 and row["context"][row["at"]:].startswith("GCS")
      and row["comment"].startswith("On purpose"), row)
import leftovers as LO, donefacts as DF
w1 = os.path.join(tmp, "with words.docx"); OP.with_comments(d1, w1, OP.choices(ws, V))
r = LO.check(w1)
check("Submission Check: comments on choices are named, apart from a person's and from the setup's references",
      r["counts"][LO.CHOICE] == 2 and not r["counts"][LO.REFS] and not r["counts"][LO.COMMENT] and "First Use" in LO.WHY[LO.CHOICE], r["counts"])
check("... in its one line", LO.summary(r) == "2 comments by Stationkeeper on choices", LO.summary(r))
OP.write_shared(path, ws, V, d3, undone=2)
check("the board: choices undone are still to answer, for the draft they were read in", DF.undone(path, V, "three.docx") == 2
      and DF.undone(path, V, "four.docx") == 0 and DF.undone(path, "Volume II", "three.docx") == 0)
OP.unmark(ws, V, got[0]); check("taken back", len(OP.choices(ws, V)) == 1 and OP.choices(ws, V)[0]["how"] == "both")
ws.set(OP.KEY, "damaged"); check("a damaged setting reads as none", OP.choices(ws, V) == [])
n = sum(checks); print(f"{n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
