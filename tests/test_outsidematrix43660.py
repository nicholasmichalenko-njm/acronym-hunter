"""4.366.0 (open item 293, OX-1 and OX-2; claude/stationkeeper-matrix-direction.md, "A matrix made outside the app"): the
rules, without a screen. Their columns are read by heading; a row matches by its words; ours stays on a clash; a
section or status we do not have is asked once; one Undo puts everything back; their file is never changed; and a
matrix that started from theirs is matched when a document is shredded later. Fictional content (Kestrel)."""
import copy, hashlib, json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import assign_ops as AO, compliance as C, matrixdesign as MD, matrixlive as ML, setupdoc as SD
import outside_fixture as K
import outsidelater as OL, outsidematrix as OM, outsideplan as OP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
X = K.book(os.path.join(tmp, "Capture matrix.xlsx"))
before = sha(X)

# ------------------------------------------------------------------ 1. columns
B = OM.read(X)
S = B["sheets"][B["best"]]
roles = OM.roles_for(S, cfg)
got = {S["heads"][c]: r for c, r in roles.items()}
check("with two sheets, the one that reads like a matrix is picked", S["name"] == "Matrix" and len(B["sheets"]) == 2, [s["name"] for s in B["sheets"]])
check("each heading is read as what it is", got == {"Req #": "", "Source": "source", "Para": "ref", "Requirement (verbatim)": "requirement",
      "Type (L/M/C)": "type", "Volume": "volume", "Proposal section": "section", "Owner": "owner", "Status": "status", "Comments": "notes"}, got)
rows, skipped = OM.rows(S, roles)
check("every row with wording is read, with its row in the file", len(rows) == 10 and rows[0]["n"] == 3 and skipped == 0, (len(rows), rows[0]))
want = dict(roles); want[0] = "own"
OM.remember(cfg, S, want)
check("a column changed is remembered for the next file with the same headings", OM.roles_for(OM.read(X)["sheets"][B["best"]], cfg) == want)
check("... in a file of its own, with a format number", json.load(open(os.path.join(cfg, OM.FILE), encoding="utf-8"))["format"] == OM.FORMAT == 1)
alt = K.book(os.path.join(tmp, "alt.xlsx"), rows=[[1.1, "x", "The offeror shall do one thing here."], [2, "y", ""], [None, None, None]],
             heads=["Section", "Assigned To", "Shall Statement"], title="", first="")
S2 = OM.read(alt)["sheets"][0]
r2, sk2 = OM.rows(S2, OM.roles_for(S2, cfg))
check("other headings, and numbers typed as numbers, are read; a row without wording is counted, not used",
      len(r2) == 1 and r2[0]["section"] == "1.1" and r2[0]["owner"] == "x" and sk2 == 1, (r2, sk2))
try:
    OM.read(K.book(os.path.join(tmp, "none.xlsx"), rows=[["a", "b"]], heads=["Color", "Size"], title="", first="")); said = ""
except ValueError as e:
    said = str(e)
check("a workbook with no heading for the wording is refused in plain words", "Requirement" in said, said)

# ------------------------------------------------------------------ 2. the groups on a shredded effort (S05)
M = K.matrix(os.path.join(tmp, "eff"))
ims = K.by_text(M, K.IMS); ims.update(decision="Keep", owner="Our Person", status="Drafted", map="1.2 Vehicle Design", lm="L")
key = K.by_text(M, K.KEY); key["decision"] = "Drop"
R = AO.Review(M)
P = OP.Plan(M, rows, "Capture matrix.xlsx")
g = P.groups()
w = {r["n"]: r for r in P.rows}
check("the repeated row comes in once", len(P.rows) == 9 and len(P.twice()) == 1 and not P.twice()[0]["fields"], [r["n"] for r in P.rows])
check("the repeat's blank is filled from the other copy", w[4]["notes"] == "Second copy", w[4])
check("the row cut short with ... and the row with words left off both match", w[6]["group"] == w[7]["group"] == "match"
      and w[6]["id"] == K.by_text(M, K.VEH)["id"] and w[7]["id"] == ims["id"], (w[6], w[7]))
check("capitals and a reference written another way still match", w[10]["group"] == w[9]["group"] == "match", (w[9], w[10]))
check("close but different words are Words differ, not ticked", w[12]["group"] == "differ" and not w[12]["on"] and w[12]["id"] == K.by_text(M, K.END)["id"], w[12])
check("matches are ticked", all(r["on"] for r in g["match"] if not r["lock"]) and len(g["match"]) == 8, {k: len(v) for k, v in g.items()})
check("a piece marked Not a Requirement is listed and cannot be ticked", w[8]["lock"] and not w[8]["on"] and "Not a Requirement" in w[8]["why"], w[8])
check("a piece nobody marked is shown as such", "Response Instruction (L)" in w[3]["why"], w[3]["why"])
ask = P.sections
check("a section not in our outline is asked once, with its rows", [(a["shown"], a["n"]) for a in ask] == [("3", 1)], ask)
check("... and starts at Leave Unassigned when nothing is like it", ask[0]["pick"] == "", ask)
check("Open is asked once for the whole file", [(s["word"], s["n"]) for s in P.statuses] == [("Open", 2)] and P.statuses[0]["pick"] == "", P.statuses)
cl = {(c["n"], c["field"]): c for c in P.clashes()}
check("where both have a value, ours stays unless theirs is picked", set(cl) == {(7, "section"), (7, "owner")}
      and not any(c["take"] for c in cl.values()) and cl[(7, "owner")]["ours"] == "Our Person", cl)
check("the button's number is the rows ticked", P.count() == 7, P.count())

# ------------------------------------------------------------------ 3. bringing it in, and Undo
was = copy.deepcopy((M.items, SD.setup_of(M), M.outline))
eff = os.path.join(tmp, "eff")
n = P.apply(R, X, os.path.join(eff, "Kestrel_Effort_List.xlsx"))
a = K.by_text(M, K.L51)
check("a match gets their section, owner, status and note", (a["map"], a["owner"], a["status"], a["notes"]) == ("1.1 Mission Architecture", "Rita Okafor", "Drafted", "Second copy"), a)
check("... and is marked with their type", a["decision"] == "Keep" and a["lm"] == "L" and a["piece"] == "instruction", a)
check("the customer's words stay", K.by_text(M, K.VEH)["map"] == "1.2 Vehicle Design" and len(M.items) == 9)
check("ours kept on a clash", (ims["owner"], ims["status"], ims["map"]) == ("Our Person", "Drafted", "1.2 Vehicle Design"), ims)
check("the row with no section is left unassigned", K.by_text(M, K.SITES)["decision"] == "Keep" and not K.by_text(M, K.SITES)["map"])
check("Open came in as Not Started", K.by_text(M, K.SAYS)["status"] == "")
check("Not a Requirement stays that way", key["decision"] == "Drop" and not key["owner"])
check("Words differ, not ticked: nothing changed", not K.by_text(M, K.END)["owner"])
check("an owner on a row leads no section", not SD.setup_of(M)["owners"])
check("what it did is counted", n["rows"] == 7 and n["added"] == 0, n)
kept = os.listdir(os.path.join(eff, "Matrix Versions"))
check("a dated copy of their file is kept with the effort", len(kept) == 1 and kept[0].startswith("Capture matrix") and time.strftime("%Y-%m-%d") in kept[0]
      and sha(os.path.join(eff, "Matrix Versions", kept[0])) == before, kept)
check("their file is not changed", sha(X) == before)
check("the import is one Undo step", len(R.undo) == 1 and R.undo_last() and (M.items, SD.setup_of(M), M.outline) == was)

# ------------------------------------------------------------------ 4. his picks
P = OP.Plan(M, rows, "Capture matrix.xlsx")
P.sections[0]["pick"] = OP.ADD
P.statuses[0]["pick"] = "Drafted"
for r in P.rows:
    if r["group"] == "differ":
        r["on"] = True
for c in P.clashes():
    P.take(c, True)
n = P.apply(R, X, "")
ims = K.by_text(M, K.IMS)
check("theirs taken on a clash", (ims["owner"], ims["map"]) == ("Dana Whitfield", "2 Schedule and People"), ims)
check("a status word goes where he put it", K.by_text(M, K.SAYS)["status"] == "Drafted")
end = K.by_text(M, K.END)
check("Words differ, ticked: their work comes in and the customer's words stay", end["owner"] == "Tom Alvarez" and end["status"] == "Drafted", end)
labs = [C.outline_label(o) for o in M.outline]
check("Add Theirs puts their section in its place in our outline", labs[-1] == "3" and K.by_text(M, K.UPLINK)["map"] == "3" and M.outline[-1]["level"] == 2, M.outline)
check("... and the volumes stay as they were", SD.volumes_of(M)[2] == ["Volume I Technical"], SD.volumes_of(M))

# ------------------------------------------------------------------ 5. not in the RFP, a deleted row, a repeat that disagrees
M = K.matrix(os.path.join(tmp, "eff5"))
import newversion as NV
new = [K.piece(K.SOW2, s, t, i) for i, (s, t) in enumerate(K.TEXT[K.SOW], 1) if t != K.UPLINK]
NV.merge(M, K.SOW, K.SOW2, new, [], [[K.SOW2, "", "", ""]])
M.items += [K.piece(K.SOW2, "4.8.2", "All telemetry downlinks shall be encrypted with approved Type 1 encryption.", 9)]; C.assign_ids(M.items)   # close, but not it
extra = ["20", "Section L", "L.9", "Offerors shall provide a redlined copy of the model contract clauses.", "L", "I", "2", "Tom Alvarez", "Drafted", "Ask Dana"]
two = list(K.ROWS[1]); two[7] = "Marcus Lee"
X5 = K.book(os.path.join(tmp, "five.xlsx"), rows=K.ROWS + [extra, two])
S5 = OM.read(X5)["sheets"][1]
rows5, _ = OM.rows(S5, want)
P = OP.Plan(M, rows5, "five.xlsx")
w = {r["n"]: r for r in P.rows}
check("the row an amendment deleted is listed as not in the RFP as read, and says why", w[11]["group"] == "new" and not w[11]["on"] and "earlier version" in w[11]["why"], w[11])
check("a row the RFP does not have is listed, not ticked", w[13]["group"] == "new" and not w[13]["on"], w[13])
tw = [t for t in P.twice() if t["fields"]]
check("copies that disagree are both shown to pick from", len(tw) == 1 and tw[0]["fields"][0]["field"] == "owner"
      and tw[0]["fields"][0]["values"] == ["Rita Okafor", "Marcus Lee"], P.twice())
tw[0]["fields"][0]["pick"] = 1
w[13]["on"] = True
R = AO.Review(M)
P.apply(R, X5, "")
add = K.by_text(M, extra[3])
check("a row ticked there is added as theirs", add["decision"] == "Keep" and add["file"] == "five.xlsx" and add["owner"] == "Tom Alvarez" and add["map"] == "2 Schedule and People"
      and add["section"] == "L.9" and OP.is_theirs(M, add["id"]), add)
check("the copy he picked is the one used", K.by_text(M, K.L51)["owner"] == "Marcus Lee")
check("their own number comes in as a column of ours when ticked", K.by_text(M, K.L51)["own"] == {"Req #": "5"}, K.by_text(M, K.L51).get("own"))

# ------------------------------------------------------------------ 6. the same words in two places
M = K.matrix(os.path.join(tmp, "eff6"), files=())
M.items += [K.piece(K.SOW, "4.1", K.SITES, 1), K.piece(K.SOW, "4.6", K.SITES, 2)]; C.assign_ids(M.items)
base = dict(OM.rows(S, roles)[0][7])
P = OP.Plan(M, [dict(base)], "x.xlsx")
check("the reference settles a tie", P.rows[0]["group"] == "match" and P.rows[0]["id"] == "4.6-01", P.rows[0])
P = OP.Plan(M, [dict(base, ref="")], "x.xlsx")
check("with no reference to settle it, it waits under Words differ with the places named", P.rows[0]["group"] == "differ" and "4.1" in P.rows[0]["why"] and "4.6" in P.rows[0]["why"], P.rows[0])
P = OP.Plan(M, [dict(base, text="Something else entirely about parking badges for visitors.", ref="4.6")], "x.xlsx")
check("a reference by itself is never enough", P.rows[0]["group"] == "new", P.rows[0])

M = K.matrix(os.path.join(tmp, "eff6b"), files=())
M.items += [K.piece(K.RFP, "L.5.1", K.L51 + " " + K.VEH, 1)]; C.assign_ids(M.items)
P = OP.Plan(M, [dict(r) for r in OM.rows(S, roles)[0] if r["ref"] == "L.5.1"], "x.xlsx")
t = P.twice()[0]
check("two of their rows in one piece of ours are one row", len(P.rows) == 1 and t["n"] == [4, 5, 6] and [f["field"] for f in t["fields"]] == ["status"], t)
P.apply(AO.Review(M), "", "")
it = M.items[0]
check("... and the piece goes in both their sections", SD.item_sections(M, it) == ["1.1 Mission Architecture", "1.2 Vehicle Design"], SD.item_sections(M, it))

# ------------------------------------------------------------------ 7. the live workbook takes the new rows and holds none
M = K.matrix(os.path.join(tmp, "eff7"))
P = OP.Plan(M, rows5, "five.xlsx")
data = os.path.join(tmp, "eff7", "appdata")
M.save(); ML.keep_base(data, M)
R = AO.Review(M)
for r in P.rows:
    r["on"] = r["on"] or r["group"] == "new"
P.apply(R, X5, "")
T = ML.read(M.path)                                    # the workbook as it was before they were saved
PL = ML.plan(M, T, ML.load_base(data), "pat")
check("a reading before the save holds none of the new rows", not PL["hold"] and not PL["gone"] and not PL["drop"], {k: v for k, v in PL.items() if v})
M.save(); ML.keep_base(data, M)
L = C.Matrix(M.path, "Kestrel").load()
check("saved and opened again, the rows, their mark and our own column are there", len(L.items) == len(M.items) and OP.theirs(L) == OP.theirs(M) and OP.theirs(L)
      and K.by_text(L, K.L51)["own"] == {"Req #": "5"}, OP.theirs(L))
check("... with nothing to bring in", not ML.changes(ML.plan(L, ML.read(M.path), ML.load_base(data), "pat"), L))

# ------------------------------------------------------------------ 8. starting from theirs, then shredding (OX-2)
M = K.matrix(os.path.join(tmp, "eff8"), files=(), outline=[])
rows, _ = OM.rows(S, roles)
P = OP.Plan(M, rows, "Capture matrix.xlsx")
check("with nothing shredded every row is ticked", P.starting and P.count() == 9 and {r["group"] for r in P.rows} == {"new"} and not P.clashes(), P.count())
check("... and with no outline their sections start ours", [a["pick"] for a in P.sections] == [OP.ADD] * 4, P.sections)
P.statuses[0]["pick"] = "Drafted"
R = AO.Review(M)
P.apply(R, X, "")
labs = [C.outline_label(o) for o in M.outline]
check("the outline is theirs, in order", labs == ["1.1", "1.2", "2", "3"], labs)
check("the rows are marked From their matrix", len(M.items) == 9 and len(OP.theirs(M)) == 9 and all("From their matrix" in it["loc"] for it in M.items), M.items[0])
check("an M row is an evaluation criterion", SD.kind_of(K.by_text(M, K.KEY)) == "Evaluation")
check("nothing to match before a document is shredded", OL.found(M) is None)
mine = {it["text"]: (it["id"], it["owner"], it["status"], it["notes"], it["map"]) for it in M.items}
K.read(M, (K.RFP, K.SOW))
f = OL.found(M)
check("a document shredded later: how many of their rows are in it", f == {"rows": 9, "found": 8}, f)
P = OL.Later(M)
check("the same groups open", {k: len(v) for k, v in P.groups().items()} == {"match": 8, "differ": 1, "new": 0}, {k: len(v) for k, v in P.groups().items()})
R = AO.Review(M); was = copy.deepcopy((M.items, SD.setup_of(M), M.outline))
P.apply(R)
lost = []
for text, (i, *vals) in mine.items():
    it = next((x for x in M.items if x["id"] == i), None)
    if it is None or [it["owner"], it["status"], it["notes"], it["map"]] != vals:
        lost.append((text, vals, it))
check("no owner, status, note or section is lost", not lost, lost)
veh = K.by_text(M, K.VEH)
check("a matched row takes the customer's exact words, page and place", veh["file"] == K.RFP and veh["loc"] == "p. 3" and veh["place"] and not OP.is_theirs(M, veh["id"]), veh)
check("... and there is one row for it, not two", len(M.items) == 10 and len({it["id"] for it in M.items}) == 10, len(M.items))
check("the row not matched stays, marked", len(OP.theirs(M)) == 1)
check("one Undo puts it all back", R.undo_last() and (M.items, SD.setup_of(M), M.outline) == was)
P = OL.Later(M); P.apply(R)
left = list(OP.theirs(M))
OP.keep(M, left)
check("kept: the mark is gone and the row stays", not OP.theirs(M) and any(it["id"] == left[0] for it in M.items) and OL.found(M) is None)

# ------------------------------------------------------------------ 9. sections that repeat in each of their volumes
rowsv = [dict(base, n=1, text="The offeror shall state the first thing in full.", volume="I", section="1.1"),
         dict(base, n=2, text="The offeror shall state the second thing in full.", volume="II", section="1.1"),
         dict(base, n=3, text="The offeror shall state the third thing in full.", volume="II", section="2 Staffing Plan")]
M = K.matrix(os.path.join(tmp, "eff9"), files=(), outline=[])
P = OP.Plan(M, rowsv, "v.xlsx"); P.apply(AO.Review(M), "", "")
labs = [C.outline_label(o) for o in M.outline]
check("their volumes come with their sections, and no two sections share a name", len(labs) == 5 and len(set(labs)) == 5 and labs[0] == "Volume I" and "2 Staffing Plan" in labs
      and len({it["map"] for it in M.items}) == 3 and SD.volumes_of(M)[0] == "several", labs)
M = K.matrix(os.path.join(tmp, "eff9b"), files=(), outline=[{"num": "1.1", "title": "Mission Architecture", "level": 1}])
P = OP.Plan(M, rowsv, "v.xlsx")
check("one number under two of their volumes, one section of ours: asked, not guessed", [a["shown"] for a in P.sections] == ["Volume I, 1.1", "Volume II, 1.1", "Volume II, 2 Staffing Plan"], P.sections)

# ------------------------------------------------------------------ 10. our own export, and the size of a real one
M = K.matrix(os.path.join(tmp, "eff10"))
for it in M.items:
    it["decision"] = "Keep"
ours = os.path.join(tmp, "ours.xlsx"); MD.export(M, ours, MD.default(), "Kestrel")
check("a file exported from this effort is known as ours; theirs is not", OM.exported_from(ours) == "Kestrel" and OM.exported_from(X) == "")
M = K.matrix(os.path.join(tmp, "eff11"), files=())
N = 25000
M.items = [K.piece("Big.docx", f"3.{k % 90}.{k}", f"The system shall record sample {k} from sensor {k * 7 % 9973} at rate {k % 13} without loss.", k) for k in range(N)]
C.assign_ids(M.items)
big = [dict(base, n=k, text=M.items[k]["text"][:-14] if k % 3 == 0 else M.items[k]["text"].replace("without", "with no") if k % 3 == 1 else M.items[k]["text"], ref="", section="1.1", owner="A") for k in range(N)]
t = time.perf_counter(); P = OP.Plan(M, big, "big.xlsx"); t1 = time.perf_counter() - t
t = time.perf_counter(); P.clashes(); c = P.count(); t2 = time.perf_counter() - t
t = time.perf_counter(); P.apply(AO.Review(M), "", ""); t3 = time.perf_counter() - t
print(f"  25,000 rows: matched in {t1:.1f} s, counted in {t2:.2f} s, brought in in {t3:.1f} s")
check("25,000 rows are matched, each to its own piece", c > 16000 and {k: len(v) for k, v in P.groups().items()}["new"] == 0, {k: len(v) for k, v in P.groups().items()})
check("... in reasonable time", t1 < 60 and t2 < 3 and t3 < 30, (t1, t2, t3))

M = C.Matrix("", ""); M.items = [{"id": "R-1", "text": "One", "decision": "Keep"}, {"id": "R-2", "text": "Two", "decision": "Keep"}]
SD.setup_of(M)[OP.KEY] = {"R-1": {"file": "a.xlsx", "row": 2}, "R-2": {"file": "a.xlsx", "row": 3}}
M.history.clear(); OP.take_out(M, ["R-1"])
check("the history says one row was taken out, and only that", [h[3] for h in M.history] == ["1 row from their matrix taken out"], M.history)

# ------------------------------------------------------------------ from the review of PR 192
H = K.book(os.path.join(tmp, "Heads.xlsx"), rows=[["Words that are long enough to be a requirement.", "one", "two", "three", "L"]],
           heads=["Requirement", "Extra", "Extra", "Extra (2)", "Type"], first="")
hs = OM.read(H)["sheets"][0]
check("no two columns share a name, also when a heading already ends in (2)", len({h.casefold() for h in hs["heads"].values()}) == 5
      and set(OM.rows(hs, {0: "requirement", 1: "own", 2: "own", 3: "own"})[0][0]["own"].values()) == {"one", "two", "three"}, hs["heads"])
got = {h: OM._guess_heads({0: h}, [])[0] for h in ("Parameter", "Performance Parameters", "Response Parameters", "Para", "Para No.", "RFP Paragraph", "Paragraphs", "Proposal Para")}
check("a column of parameters is not taken for a paragraph reference or a section", [got[h] for h in got] == ["", "", "", "ref", "ref", "ref", "ref", "section"], got)
other = os.path.join(cfg, OM.FILE + ".tmp")
with open(other, "w") as f:
    f.write("another copy of Stationkeeper is writing this")
OM.remember(cfg, S, want)
check("remembering the columns never writes over what another copy is writing", os.path.isfile(other) and open(other).read().startswith("another copy")
      and [x for x in os.listdir(cfg) if x.endswith(".tmp")] == [OM.FILE + ".tmp"], os.listdir(cfg))
M = K.matrix(os.path.join(tmp, "held")); it = K.by_text(M, K.IMS); it.update(decision="Keep", map="1.2 Vehicle Design")
P = OP.Plan(M, [dict(next(r for r in rows if r["n"] == 7), section="7 Risk")], "Capture matrix.xlsx")
P.sections[0]["pick"] = OP.ADD
was = [dict(o) for o in M.outline]
n = P.apply(AO.Review(M))
check("ours kept on a section clash: their section is not added to the outline either", it["map"] == "1.2 Vehicle Design" and M.outline == was and n["sections"] == 0, (it["map"], M.outline))

print("OK" if all(checks) else "FAILED", f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
