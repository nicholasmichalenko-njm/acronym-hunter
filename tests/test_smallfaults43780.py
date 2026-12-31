"""4.378.0 (open item 311): small faults written down over earlier releases, in the core modules. Each check is named by its
row on the open items page. Fictional (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw
import wordedit as WE
import xrefcheck as X

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- D104: every place of a term is counted
def count(text, more=""):
    m, out = A.build_matcher(), {}
    A.match_chunks(out, [("a.docx (para 1)", text)] + ([("a.docx (para 2)", more)] if more else []), m)
    return out


THREE = "The Wi-Fi link and the xApp use mA. The Wi-Fi radio, the xApp and eMASS draw mA. U.S. teams (C2) keep eMASS."
MORE = "In the U.S. a Wi-Fi link, an xApp, eMASS and 5G (5G) run at mA near C2 (C2)."
got = count(THREE, MORE)
for t, n in (("Wi-Fi", 3), ("xApp", 3), ("mA", 3), ("eMASS", 3), ("U.S.", 2), ("C2", 2), ("5G", 2)):
    d = got.get(t) or {}
    check(f"D104: {t} is counted at every place", d.get("count") == n, d.get("count"))
    check(f"D104: ... and both paragraphs are listed for {t}", len(d.get("locations") or []) == (1 if t == "5G" else 2), d.get("locations"))
check("D104: a unit after a number is still counted once", count("It draws 30 mA. The mA limit.")["mA"]["count"] == 2)

# ---------------------------------------------------------------- D44: a List of Tables is not captions
TOC = ('<w:p><w:pPr>{style}</w:pPr>{begin}<w:r><w:t>Table 2-1. Kestrel masses</w:t></w:r><w:r><w:tab/><w:t>4</w:t></w:r></w:p>'
       '<w:p><w:pPr>{style}</w:pPr><w:r><w:t>Table 2-2. Kestrel power</w:t></w:r><w:r><w:tab/><w:t>5</w:t></w:r>{end}</w:p>')
BEGIN = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\h \\z \\c "Table" </w:instrText></w:r>'
         '<w:r><w:fldChar w:fldCharType="separate"/></w:r>')
END = '<w:r><w:fldChar w:fldCharType="end"/></w:r>'


def draft(front):
    d = docxw.Doc()
    d.heading("2 Kestrel", 1); d.para("Table 2-1 gives the masses and Table 2-2 the power.")
    for n, t in (("2-1", "masses"), ("2-2", "power")):
        d.para(f"Table {n}. Kestrel {t}"); d.table(["Item", "kg"], [["Radiator", "12"]], [3000, 2000]); d.para("Next.")
    p = os.path.join(tmp, f"d{len(os.listdir(tmp))}.docx"); d.save(p)
    q = p[:-5] + "_toc.docx"
    with zipfile.ZipFile(p) as z, zipfile.ZipFile(q, "w") as out:
        for n in z.namelist():
            b = z.read(n)
            if n == "word/document.xml":
                b = b.replace(b"<w:body>", b"<w:body>" + front.encode(), 1)
            out.writestr(n, b)
    return q


check("the draft with no list has nothing wrong", not X.check(draft(""))["problems"], X.check(draft(""))["problems"])
for how, front in (("a contents field", TOC.format(style="", begin=BEGIN, end=END)),
                   ("the Table of Figures style, its field gone", TOC.format(style='<w:pStyle w:val="TableofFigures"/>', begin="", end=""))):
    r = X.check(draft(front))
    check(f"D44: a List of Tables ({how}) is not a second set of captions", not r["problems"] and r["captions"]["Table"] == ["2-1", "2-2"], r)
    r = X.check(draft(front.replace("2-2", "2-9")))
    check(f"D44: ... nor a mention of a table ({how})", not r["problems"], r["problems"])

# ---------------------------------------------------------------- D67: an old .xls is read from Excel's own copy, no PDF is made
import docintake as DI, office_pdf as OP, oldexcel as OX, openpyxl
asked = []


def excel(cmd, env, timeout):
    """Excel, as far as the script goes: it saves the kind the script asks for."""
    asked.append((cmd[-1], timeout, env["SK_LIST"].split("\t")[1]))
    wb = openpyxl.Workbook(); wb.active.append(["The contractor shall deliver the Kestrel radiator within 30 days."]); wb.save(asked[-1][2] + ".xlsx")


_convert = OX.convert
keep = OX.convert, OP.make
OP.make = lambda *_a, **_k: 1 / 0
old = os.path.join(tmp, "Kestrel prices.xls"); open(old, "wb").write(b"\xd0\xcf\x11\xe0" + b"0" * 600)
OX.convert = lambda path, **k: _convert(path, runner=excel, **k)
got = DI.read(old)
check("D67: an old .xls is read from the copy Excel makes of it", any("Kestrel radiator" in str(x) for x in got), got)
script, wait, book = asked[-1]
check("D67: ... an .xlsx even when the book has macros, since the app reads no .xlsm, and no PDF",
      "SaveAs($out + '.xlsx', 51)" in script and ".xlsm" not in script and "ExportAsFixedFormat" not in script, script[-700:])
check("D67: ... waiting a minute at most, and nothing is left in the temporary folder", wait <= 60 and not os.path.exists(os.path.dirname(book)), (wait, book))
OX.convert = lambda *_a, **_k: (_ for _ in ()).throw(ValueError("Excel is not here"))
check("D67: with no Excel the file is still added, with no text", DI.read(old) == [], DI.read(old))
OX.convert, OP.make = keep

# ---------------------------------------------------------------- D45: a template opens as Windows opens one, a new document
calls = []
was, had, WE.sys_platform = getattr(os, "startfile", None), hasattr(os, "startfile"), "win32"
os.startfile = lambda *a: calls.append(a)
WE.open_in_word(r"C:\Kestrel\Cover.dotx"); WE.open_in_word(r"C:\Kestrel\Cover.docx")
check("D45: a template gives a new document, a document itself", [c[2] for c in calls] == [r'/t"C:\Kestrel\Cover.dotx"', r'"C:\Kestrel\Cover.docx"'], calls)
if had:
    os.startfile = was
else:
    del os.startfile

# the one way to open a file is openfile (found on his PC: a right-click on Documents still went to Notepad). These open folders, or a list in Notepad.
ours = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skqt")
folders = {"openfile", "backuppage", "docstatus", "doctree", "fullexport", "grsendback", "mainwin", "prodfixpage", "recordpage", "trainerpage"}
direct = {f[:-3]: s.count("openUrl(") for f in os.listdir(ours) if f.endswith(".py") for s in [open(os.path.join(ours, f), encoding="utf-8").read()] if "openUrl(" in s}
check("D45: no page hands a file to Windows by itself", set(direct) == folders and all(n == 1 for n in direct.values()), direct)

# ---------------------------------------------------------------- D47: a meaning is read whole, or not at all
import custdefs as CD


def meaning(text):
    return [(k, x["definition"]) for k, v in CD.extract([("a.docx (para 1)", text)]).items() for x in v]


for text, want in (("The American College of Obstetricians and Gynecologists (ACOG) agrees.", [("ACOG", "American College of Obstetricians and Gynecologists")]),
                   ("Work is done in accordance with (IAW) the plan.", [("IAW", "in accordance with")])):
    check(f"D47: {want[0][0]} is read whole", meaning(text) == want, meaning(text))

# ---------------------------------------------------------------- D42: questions and answers, dates, choices kept, types
import docversions as DV, duedate as DD, onpurpose as OPU, owntypes as OT, qaanswers as QA, effortrec as R
import draftrename as DR, symbolread as SR, techword as TW
rec = R.Record(os.path.join(tmp, "qa")); row = lambda no, a: {"no": no, "question": "Is the limit 20 pages?", "answer": a, "ref": ""}
QA.take(rec, [row("1", "Yes."), row("2", "Yes."), row("3", "No, 30 pages.")], "Set 1.xlsx", version="v1")
check("D42 e: the same question and answer twice in a file is kept once, another answer is kept", [x["answer"] for x in QA.items(rec)] == ["Yes.", "No, 30 pages."], QA.items(rec))
for due, words, same in (("2027-01-15", "January 15, 2027, 2:00 p.m.", True), ("2027-01-15T14:00", "January 15, 2027", True), ("2027-01-15", "January 16, 2027", False)):
    lib = DV.Library(os.path.join(tmp, f"due{due.replace(':', '')}{len(words)}{same}", "documents")).load(); f = os.path.join(tmp, "rfp.txt"); open(f, "w").write(words)
    lib.add(f, [{"s": "", "t": "", "x": f"Proposals are due no later than {words}.", "l": "para 1"}], doc_name="Kestrel RFP")
    x = DD.pick(os.path.join(tmp, f"due{due.replace(':', '')}{len(words)}{same}"), due, "")
    check(f"D42 h: {due} set and {words} read " + ("agree" if same else "differ"), bool(x.now_iso) != same, x)
tx = "Crews of the U.S. Navy fly the GCS in every season. They rest."
at = OPU._places([tx], "GCS", "Ground Control Station")
check("D42 i: a sentence is not cut at U.S.", at and all(p["sentence"].startswith("Crews of the U.S. Navy fly") for p in at), at)
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg); own = os.path.join(cfg, OT.FILE); open(own, "w").write("{ not json")
OT.apply(cfg)
check("D42 z: a list of types that cannot be read is kept beside the new one, and said once",
      open(own + ".unread").read() == "{ not json" and "could not be read" in OT.why() and OT.why() == "")
OT.add("effort", "Memo"); OT.rename("effort", "Memo", "Letter"); OT.remove("effort", "Letter"); OT.add("effort", "Note"); OT.rename("effort", "Note", "Letter")
check("D42 ac: a type given the name of one taken off keeps the other's earlier names", OT.now("effort", "Memo") == "Letter" and OT.now("effort", "Note") == "Letter", OT.names("effort"))
check("D42 ah: nothing fixed in Word says only what is left", (TW._says({"fixed": 0, "left": 3}), TW._says({"fixed": 2, "left": 1})) == ("3 left", "2 fixed, 1 left"))

# ---------------------------------------------------------------- D108: a sign beside its number; a full disk while drafts are joined
L = (0, 0, 300, 20)


def read(text, *signs):
    return [r[1] for r in SR.place([(L, text, .9, "read")], [(b, x, c) for b, x, c in signs])]


check("D108 (1): Q after a number is the ohm sign the second reader saw", read("SHUNT 100 Q", ((150, 0, 300, 20), "\u03a9", .95)) == ["SHUNT 100 \u03a9"])
check("D108 (1): ... a Q after a word stays", read("PLAN Q", ((250, 0, 300, 20), "\u03a9", .95))[0] == "PLAN Q")
check("D108 (1): = read for the less-or-equal sign", read("GAP = 12 mm", ((95, 0, 140, 20), "\u2264", .95)) == ["GAP \u2264 12 mm"])
check("D108 (1): a sign and its number take the mark read before them", read("HOLE \u00a9 1.250", ((150, 0, 300, 20), "\u00d81.250", .95)) == ["HOLE \u00d81.250"])


lib = DV.Library(os.path.join(tmp, "full", "documents")).load()
two = [lib.add(draft(""), [{"x": n}], sha=n, doc_name=n)[0] for n in ("Heron one", "Heron two")]
before, lib.save = [(d["id"], len(d["versions"])) for d in lib.all], lambda *_a, **_k: (_ for _ in ()).throw(OSError("full"))
try:
    DR.merge(lib, None, None, two[1], two[0]); said = ""
except OSError as e:
    said = str(e)
check("D108 (4): joining two drafts with a full disk leaves both as they were", said == "full" and [(d["id"], len(d["versions"])) for d in lib.all] == before, (said, lib.all))

# ---------------------------------------------------------------- D65, D68, D75: prepared copies; D79: a Word copy keeps its row; D106: styles
import threading, incoming as IN, redlinecopy as RC, redlineprep as RP, templatelib as TL, workspace as W

root = os.path.join(tmp, "Kestrel"); os.makedirs(root)
ws = W.Workspace(W.data_dir_for(os.path.join(root, "Kestrel_Effort_List.xlsx")), "Kestrel")
many = [threading.Thread(target=lambda k=k: [ws.save_choice(f"T{k}-{n}", {"definition": "x"}) for n in range(12)]) for k in range(6)]
[t.start() for t in many]; [t.join() for t in many]
check("D65: choices saved at the same moment are all kept", len(ws.load_choices()) == 72, len(ws.load_choices()))
red = os.path.join(root, "Redlines"); os.makedirs(red); copy = os.path.join(red, "Plan - redline copy - 2026-12-31.docx")
open(copy, "w").write("as it was")
try:
    with RP._whole(copy) as new:
        open(new, "w").write("half"); raise OSError("stopped")
except OSError:
    pass
check("D65: a stop halfway leaves the copy that was there, and nothing beside it", open(copy).read() == "as it was" and os.listdir(red) == [os.path.basename(copy)], os.listdir(red))
line = lambda text, x0, x1, y0=700, y1=709: {"text": text, "box": (x0, y0, x1, y1), "size": 9.0}     # noqa: E731
doc = {"pages": [{"lines": [line("1 The mass is 12 m2", 90, 159.7), line(".", 160.3, 161.3, 707, 708), line(".", 400, 401)]}]}
got = RC.ends_on(doc, [{"kind": "text", "page": 1, "lines": [(0, k)]} for k in range(3)])
check("D68: the full stop after a raised figure is on its line; a mark far away is not", [p["lines"] for p in got] == [[(0, 0), (0, 1)], [(0, 2)]]
      and RC.join_lines(["1 The mass is 12 m2", "."]) == "1 The mass is 12 m2.", got)
mine = os.path.join(root, "Volume I.docx"); d = docxw.Doc(); d.para("Kestrel flies."); d.save(mine)
made = RP.word_copy(mine, red)["path"]
check("D75: a copy the app prepared names the file it was made from, where it is now", RP.made_from(made) == {"name": "Volume I.docx", "path": mine} and RP.made_from(mine) is None, RP.made_from(made))
d.para("More."); d.save(mine)
check("D75: ... changed since: named, not offered", RP.made_from(made) == {"name": "Volume I.docx", "path": ""}, RP.made_from(made))
lib = DV.Library(ws.p("documents")).load(); dd, _v = lib.add(mine, [{"x": "Kestrel flies."}], doc_name="Volume I", draft=True)
dd["draft"] = True; lib.save(); ver = dd["versions"][-1]["id"]
wait = os.path.join(root, "Volume I - not the current draft 2026-12-31 0900.docx"); open(wait, "w").write("x")
IN.note(ws, {"doc": dd["id"], "version": ver, "edits": [{"key": "k"}], "pictures": []}, copy=wait)
was, IN.check = IN.check, lambda *_a: None
IN.arrived(ws, lib, dd)
check("D79: the draft's problems are gone and the Word copy is there: its row still says so", IN.row_words(ws, dd) == IN.COPY_WAITS and IN.copy_of(ws, dd) == wait, IN.row_words(ws, dd))
os.remove(wait); IN.arrived(ws, lib, dd)
check("D79: ... and is quiet once the copy is gone", IN.row_words(ws, dd) == "")
IN.check = was
st = TL.Library(os.path.join(tmp, "lib")); look = {"type": "paragraph", "font": "Arial", "size": 10}; st.add("style", "Kestrel Note", look)
check("D106: the Styles gallery mark alone does not make another version of a style; another size does",
      [st.match("style", "Kestrel Note", dict(look, **x))[0] for x in ({"qformat": True}, {"qformat": True, "size": 11})] == ["same", "variant"])

# ---------------------------------------------------------------- D72 (3): a style with no saved ID keeps one ID in the workbook
import standardsbook as SB
own = {"styles": [{"name": "Kestrel Note", "size": 10}, {"name": "Kestrel Body", "size": 11}]}
rows = SB.rows_of(own, "Styles")
own = own if rows else SB.put_rows({}, "Styles", [("Kestrel Note", {"size": 10}), ("Kestrel Body", {"size": 11})])
ids = lambda c: [r["ID"] for r in SB.book_rows(c)[0]["Styles"]]      # noqa: E731
check("D72: the same IDs at every save, and no two alike", ids(own) == ids(own) and len(set(ids(own))) == 2, ids(own))
taken = dict(own, book_meta={"Styles": {"Kestrel Body": {"id": ids(own)[0]}}})
check("D72: ... never one another row has", len(set(ids(taken))) == 2 and ids(taken)[1] == ids(own)[0], ids(taken))

# ---------------------------------------------------------------- from the review of PR 206
import types, draftvols as DVO, effortnumber as EN
full = lambda: (_ for _ in ()).throw(OSError("full"))      # noqa: E731
saved = []; lst = types.SimpleNamespace(internal_no="A1", pending=False); lst.save = lambda: saved.append(lst.internal_no)
one = types.SimpleNamespace(data={"opportunity": "A1"}, save=full)
try:
    EN.put(None, one, lst, "A2"); said = ""
except OSError as e:
    said = str(e)
check("D103: the record cannot be saved: the number in the list goes back too", (said, saved, lst.internal_no, one.data["opportunity"]) == ("full", ["A2", "A1"], "A1", "A1"), (said, saved, one.data))
kept = {"a_number": "A2614"}; kset = types.SimpleNamespace(get=kept.get, set=kept.__setitem__)
lst.internal_no = ""; one.data["opportunity"] = ""
check("D103: no number in the list or the record: the one in the settings stays", EN.fill(kset, one, lst) is False and kept == {"a_number": "A2614"}, kept)
was = OPU._all, OPU.choices, OPU.check, OPU._volume, DVO.drafts
OPU._all = lambda _w: {"I": [{}], "II": [{}], "III": [{}]}; OPU.choices = lambda _w, v: v
OPU.check = lambda _c, f: full() if f == "bad" else []; OPU._volume = lambda _r, f, _n: {"draft": f}
DVO.drafts = lambda *_a: [{"volume": "II", "file": "bad"}, {"volume": "III", "file": "good"}]
check("D42 g: a draft that cannot be read does not leave out the volumes after it", OPU._others(None, "I", "") == {"III": {"draft": "good"}}, OPU._others(None, "I", ""))
OPU._all, OPU.choices, OPU.check, OPU._volume, DVO.drafts = was

print(("SMALL FAULTS 43780 PASS" if all(checks) else "SMALL FAULTS 43780 FAIL"), f"({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
