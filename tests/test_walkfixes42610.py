"""4.261.0 (open item 209, the parked walk fixes; his card picks of 2026-12-20 14:55, 14:56 and 15:00 MT), without screens:
OP2 the Excel changes waiting for the proposal manager, named; OP3 a workbook Excel holds, said while it holds; OP4 a person
captured again matches the one on the list (name or e-mail); OP6 Done (%) over 100 refused, "24/7" a fact; OP7 a site
visit keeps the customer's own words; SP1 Department trimmed to the name; SP2 a phone with no area code read from the
sentence; SP3 a team question keeps the section we answer it in; MP3 an M or work piece gets a section from the crosswalk.
Fictional data only (the Kestrel set)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import authorq as AQ, branding as BR, captures as CP, contactcard as CC, custinfo as CI, effortbook as EB
import effortbookov as OV, effortrec as R, keydatemark as KM, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ------------------------------------------------------------------ OP6
D = OV._Deliverables()
check("OP6: Done (%) 40 and 0.4 (a percent cell) read as 40", D._pct(40) == "40" and D._pct(0.4) == "40" and D._pct("40%") == "40")
check("OP6: Done (%) 150 is refused (listed), not cut to 100", D._pct(150) is None and D._pct("150%") is None, D._pct(150))
check("OP6: ... and below 0 too", D._pct(-5) is None)
check("OP6 review: a percent cell with 150% (1.5) is refused, 7.5% (0.075) reads 8", D._pct(1.5) is None and D._pct(0.075) == "8"
      and D._pct(40.0) == "40", (D._pct(1.5), D._pct(0.075)))
got, bad = D.parse({"Name": "Volume I Technical", "Done (%)": 150}, {})
check("OP6: the row with 150 is not added and says what the cell takes", got is None and bad and bad[0][0] == "Done (%)"
      and "0 to 100" in bad[0][2], (got, bad))
T = OV._Truths()
g, _b = T.parse({"What": "Help desk", "Value": "24/7"}, {})
check("OP6: '24/7' with no Kind is a Fact, not a Number", g and g["kind"] == "Fact", g)
g, _b = T.parse({"What": "Cleared staff", "Value": "142"}, {})
check("OP6: '142' with no Kind is still a Number", g and g["kind"] == "Number", g)
g, _b = T.parse({"What": "Contract value", "Value": "$1.2M"}, {})
check("OP6: '$1.2M' is still a Number", g and g["kind"] == "Number", g)

# ------------------------------------------------------------------ OP2, OP3
d = os.path.join(tmp, "book"); os.makedirs(d)
LST = os.path.join(d, "Kestrel_Effort_List.xlsx")
ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
rec = R.Record(ws.root); rec.set_due("2027-02-15T14:00", "MT"); BR.set_identity(rec, pm="Pat Lee")
EB.tick(ws, LST, "Kestrel", who="pat")
BOOK = EB.book_path(LST, "Kestrel")
check("OP2: nothing waits: no names", EB.waiting_names(ws) == "")


def set_fact(fact, value):
    wb = openpyxl.load_workbook(BOOK)
    for r in wb["Effort"].iter_rows(min_row=2):
        if r[0].value == fact:
            r[1].value = value
    wb.properties.lastModifiedBy = "R. Diaz"
    wb.save(BOOK); wb.close()


set_fact("Proposal manager", "Dana Ruiz")
EB.tick(ws, LST, "Kestrel", who="pat")
check("OP2: one waiting change is named", EB.waiting_names(ws) == "Proposal manager", EB.waiting(ws))
set_fact("Current stage", "Red team")
set_fact("Time zone", "ET")
EB.tick(ws, LST, "Kestrel", who="pat")
names = EB.waiting_names(ws)
check("OP2: several are named, the last with 'and'", names.count(",") >= 0 and " and " in names and "Proposal manager" in names
      and "Current stage" in names, names)
check("OP2: past three, the rest are counted", EB.waiting_names(ws, most=1).endswith(f"and {len(EB.waiting(ws)) - 1} more"),
      EB.waiting_names(ws, most=1))

check("OP3: a workbook the app could write is not 'held'", not EB.held_by_excel(ws))
real = EB._replace


def locked(_a, _b):
    raise PermissionError("open in Excel")


EB._replace = locked
r_ = R.Record(ws.root); r_.data["opportunity"] = "OPP-0099"; r_.save()
EB.tick(ws, LST, "Kestrel", who="pat", force=True)
check("OP3: while Excel holds the workbook and a change waits to be written, it is held", EB.held_by_excel(ws))
EB.tick(ws, LST, "Kestrel", who="pat", force=True)
check("OP3: ... and stays held at the next tick (said for as long as it holds)", EB.held_by_excel(ws))
EB._replace = real
EB.tick(ws, LST, "Kestrel", who="pat", force=True)
check("OP3: once Excel lets go and it is written, it is not held", not EB.held_by_excel(ws))
check("OP3: the words say the workbook is open in Excel and when the changes go in", "open in Excel" in EB.OPEN_WORDS
      and "when it closes" in EB.OPEN_WORDS)

# ------------------------------------------------------------------ OP4
crec = R.Record(os.path.join(tmp, "c")); os.makedirs(crec.folder)
kim = CC.save_card(crec, {"name": "Kim Reyes", "title": "Contracting Officer", "org": "", "phone": [],
                          "email": [{"label": "Main", "value": "kim.reyes@kro.example"}], "address": [], "sources": {}})
check("OP4: the same name matches, case and a title aside", CC.match(crec, "kim reyes") == kim and CC.match(crec, "Ms. Kim Reyes") == kim)
check("OP4: the same e-mail matches, with another way of writing the name", CC.match(crec, "K. Reyes", ["KIM.REYES@kro.example"]) == kim)
check("OP4: another person does not", CC.match(crec, "Lee Park", ["lee.park@kro.example"]) is None and CC.match(crec, "", []) is None)

# ------------------------------------------------------------------ OP7
class Mx:
    def __init__(self, items):
        self.items, self.headings, self.outline, self.pending = items, [], [], False
        self.setup = {}


krec = R.Record(os.path.join(tmp, "k")); os.makedirs(krec.folder)
it = {"id": "P1", "file": "L.pdf", "text": "An Industry Day will be held on 01/20/2027 at 10:00 AM CT."}
M = Mx([it])
eid = KM.file_event(krec, M, it, "visit", KM.read(it["text"]), source={"doc": "L.pdf", "page": "4"})
e = next(x for x in krec.data["events"] if x["id"] == eid)
check("OP7: a site visit marked in Shred keeps the customer's own words as its title", e["title"] == "Industry Day", e["title"])
it2 = {"id": "P2", "file": "L.pdf", "text": "A pre-proposal conference is planned for 02/01/2027."}
e2 = KM.file_event(krec, M, it2, "visit", KM.read(it2["text"]))
check("OP7: ... a pre-proposal conference too", next(x for x in krec.data["events"] if x["id"] == e2)["title"] == "Pre-proposal conference")
it3 = {"id": "P3", "file": "L.pdf", "text": "The event is on 02/03/2027."}
e3 = KM.file_event(krec, M, it3, "visit", KM.read(it3["text"]))
check("OP7: words that name none keep the kind's name", next(x for x in krec.data["events"] if x["id"] == e3)["title"] == "Site visit or industry day")

# ------------------------------------------------------------------ SP1, SP2
s = "This solicitation is issued by the Department of the Kestrel Range, Office of Procurement, for the program office."
check("SP1: Department is trimmed to the department's name", CI.guess("Department", s) == "Department of the Kestrel Range", CI.guess("Department", s))
check("SP1: 'Department: ...' takes what follows", CI.guess("Department", "Department: Kestrel Range Office. Agency: KRO.") == "Kestrel Range Office")
check("SP1: other facts are as before", CI.guess("Paying office", s) == s)
check("SP1 review: the name stops at the end of its sentence",
      CI.department("The Department of the Navy. The Contracting Officer is here") == "Department of the Navy"
      and CI.department("U.S. Department of the Kestrel Range will") == "U.S. Department of the Kestrel Range")
check("SP2 review: 'Tel.' and 'phone no.' read the number", R.info_pieces("Tel. 555-0142") == [("Phone", "555-0142")]
      and R.info_pieces("phone no. 555-0142") == [("Phone", "555-0142")], R.info_pieces("phone no. 555-0142"))
c = CP.contact_guess("Questions shall be sent to Kim Reyes, Contracting Officer, at kim.reyes@kro.example or by phone at 555-0142.")
check("SP2: the contact's phone is read from the sentence", c["phone"] == "555-0142" and c["email"] == "kim.reyes@kro.example"
      and c["name"] == "Kim Reyes", c)
check("SP2: a clause number with no word for a phone is not one", CP.contact_guess("Questions go by e-mail. See part 204-7012.")["phone"] == "")
check("SP2: a full number still reads as before", CP.contact_guess("Call (505) 555-0199.")["phone"] == "(505) 555-0199")

# ------------------------------------------------------------------ SP3
qrec = R.Record(os.path.join(tmp, "q")); os.makedirs(qrec.folder)
qid = AQ.from_shred(qrec, "Who owns the thermal test?", "L.4.2", "P9", "L.pdf", author="Dana Ruiz", section="1.2 Management")
q = next(x for x in AQ.items(qrec) if x["id"] == qid)
check("SP3: the Question log shows the customer's reference and our section", AQ.about_text(qrec, q) == "Shred, L.4.2, for 1.2 Management",
      AQ.about_text(qrec, q))
check("SP3: from the name given (Settings)", q["author"] == "Dana Ruiz")

# ------------------------------------------------------------------ MP3
import crossplace as XP, setupdoc as SD  # noqa: E402


class Mm:
    def __init__(self):
        self.headings = [{"num": "L.4", "title": "Volume II Management", "file": "L.docx"},
                         {"num": "L.4.1", "title": "Integrated Master Schedule", "file": "L.docx"},
                         {"num": "M.3", "title": "Integrated Master Schedule", "file": "M.docx"}]
        self.items = [{"id": "L1", "section": "L.4.1", "section_title": "Integrated Master Schedule", "file": "L.docx",
                       "text": "The Offeror shall provide an IMS.", "map": "", "decision": "Keep"},
                      {"id": "M1", "section": "M.3", "section_title": "Integrated Master Schedule", "file": "M.docx",
                       "text": "The Government will evaluate the schedule's realism.", "map": "", "decision": "Keep",
                       "type": "Evaluation"}]
        self.outline = [{"num": "1", "title": "Technical", "level": 1}, {"num": "2", "title": "Management", "level": 1},
                        {"num": "2.1", "title": "Delivery Plan", "level": 2}]
        self.setup, self.pending = {}, False


import compliance as C  # noqa: E402
mm = Mm()
check("MP3: before, the M piece has no suggestion of its own (numbered by L, other words)", C.suggest_map(mm.items[1], mm.outline)[0] == "")
SD.place(mm, "L1", "2.1 Delivery Plan")
check("MP3: the M piece takes the section its L's pieces are placed in", XP.section_for(mm, mm.items[1]) == "2.1 Delivery Plan",
      XP.section_for(mm, mm.items[1]))
import assignlinks as AL  # noqa: E402
row = next(r for r in AL.rows(mm, show="all") if r["id"] == "M1")
check("MP3: Matrix lists it as the suggestion", row["suggested"] == "2.1 Delivery Plan", row)
mm.outline.append({"num": "L.4.1", "title": "Integrated Master Schedule", "level": 2})
mm.items[0]["map"] = ""; SD.setup_of(mm)["copies"] = {}
check("MP3: with its L not placed, the section the L's own number suggests",
      XP.section_for(mm, mm.items[1]) == C.outline_label(mm.outline[-1]), XP.section_for(mm, mm.items[1]))
_k0 = XP._key(mm)
mm.items[0]["section"] = mm.items[0]["section"] + "9"
check("MP3 review: a piece's section changed (an amendment read again) makes the crosswalk be read again", XP._key(mm) != _k0)
mm.items[0]["section"] = mm.items[0]["section"][:-1]
check("MP3: an L piece is as before", XP.section_for(mm, mm.items[0]) == C.suggest_map(mm.items[0], mm.outline)[0])

n = sum(checks)
print(f"WALK FIXES 4.261.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
