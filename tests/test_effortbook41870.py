"""4.187.0 (ER6, claude/stationkeeper-overview-direction.md, "ER6: the rest of Overview in the effort workbook"): the
effort's own workbook gains the tabs Customer, Customer people, Team, Data calls, Customer Q&A, Deliverables and Wall of
Truth, read and written live as the ER2 tabs are; Customer and Solicitation number on the Effort tab are read back into
the effort's list. A row can be added in Excel with the fewest cells that make sense or in the app; a row with less is
kept and listed; a row taken out in Excel loses nothing. Fictional data only (the Kestrel set)."""
import datetime, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import effortbook as EB, effortbookfile as EF, effortrec as R, workspace as W
import custinfo as CI, custqa as QA, datacalls as DC, deliverables as DV, walloftruth as WT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def effort(tag):
    d = os.path.join(tmp, tag); os.makedirs(d)
    lst = os.path.join(d, "Kestrel_Effort_List.xlsx")
    ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
    return ws, lst, "Kestrel"


def edit(path, fn, by="R. Diaz"):
    wb = openpyxl.load_workbook(path)
    fn(wb)
    wb.properties.lastModifiedBy = by
    wb.save(path); wb.close()


def tab(path, name):
    wb = openpyxl.load_workbook(path)
    rs = [list(r) for r in wb[name].iter_rows(values_only=True)]
    wb.close()
    return [dict(zip(rs[0], r)) for r in rs[1:] if any(v not in (None, "") for v in r)]


def head(path, name):
    wb = openpyxl.load_workbook(path)
    h = [c.value for c in wb[name][1]]
    wb.close()
    return h


SHOWN = {EF.CUSTOMER: "Kestrel Range Office", EF.SOLICITATION: "KRO-26-R-0042"}
PUT = []


def put(vals):
    PUT.append(dict(vals))
    SHOWN.update(vals)


def tick(ws, lst, name, **k):
    return EB.tick(ws, lst, name, who="pat", shown=dict(SHOWN), put_shown=put, **k) or {}


def settle(ws, lst, name):
    n = 0
    while n < 6 and EB.tick(ws, lst, name, who="pat", shown=dict(SHOWN), put_shown=put) is not None:
        n += 1
    return n


def add_row(name, **cells):
    def fn(wb):
        ws_ = wb[name]
        h = [c.value for c in ws_[1]]
        ws_.append([cells.get(x) for x in h])
    return fn


def set_cell(name, find_col, find, col, value):
    def fn(wb):
        ws_ = wb[name]
        h = [c.value for c in ws_[1]]
        for r in ws_.iter_rows(min_row=2):
            if r[h.index(find_col)].value == find:
                r[h.index(col)].value = value
    return fn


def drop_row(name, find_col, find):
    def fn(wb):
        ws_ = wb[name]
        h = [c.value for c in ws_[1]]
        for r in list(ws_.iter_rows(min_row=2)):
            if r[h.index(find_col)].value == find:
                ws_.delete_rows(r[0].row)
                return
    return fn


def all_of(*fns):
    def fn(wb):
        for f in fns:
            f(wb)
    return fn


NEW = ["Customer", "Customer people", "Effort Response Team", "Data calls", "Customer Q&A", "Deliverables", "Wall of Truth"]

# ------------------------------------------------------------------ the first write
ws, LST, NAME = effort("one")
rec = R.Record(ws.root)
CI.set_fact(rec, "Buying office", "Kestrel Range Contracting, Bldg 4", who="Pat Lee", replace=True)
c1 = CI.add_contact(rec, "Dana Ortiz", role="Contracting Officer", title="CO", org="KRO", email="d.ortiz@kestrel.example", phone="555-0100")
rec = R.Record(ws.root)
rec.add_member("Pat Lee", "Proposal Manager"); rec.add_member("J. Garcia", "Volume lead")
d1 = DC.add(rec, "Three past performance write-ups, 300 words each", section="2.1 Past Performance", owner="J. Garcia", due="2026-11-20")
q1 = QA.add(rec, "Is the page limit per volume or for the whole proposal?", quote="Proposals shall not exceed 50 pages.", doc="RFP",
            section="L.4", page="12", category="Format and submission")
v1 = DV.add(rec, "Volume I Technical", owner="Pat Lee", limit="30 pages")
w1 = WT.add(rec, "Cleared staff", "142", kind="Number", context=["cleared staff", "cleared employees"])
rec = R.Record(ws.root)
import contactcard as CC
c2 = CC.save_card(rec, dict(CC.blank(), email=[{"label": "Main", "value": "contracts@kestrel.example", "source": {}}]))
BOOK = EB.book_path(LST, NAME)
r = tick(ws, LST, NAME)
check("a person captured with an e-mail and no name is a row, not a cell in error", not EB.refused(ws)
      and any(x["Email"] == "contracts@kestrel.example" and x["ID"] == c2 for x in tab(BOOK, "Customer people")), EB.refused(ws))
wb = openpyxl.load_workbook(BOOK)
names = wb.sheetnames
check("the seven new tabs come after Decisions and before Allowed values",
      names == ["Read me", "Effort", "Calendar", "Tasks", "Meetings", "Topics", "Notes", "Acronyms", "Decisions"] + NEW + ["Allowed values"], names)
check("each new tab is an Excel table with the header in view and a hidden ID column",
      all(len(wb[n].tables) == 1 and wb[n].freeze_panes == "A2" and wb[n].column_dimensions["A"].hidden and wb[n]["A1"].value == "ID"
          for n in NEW))
rm = " ".join(str(x[0] or "") for x in wb["Read me"].iter_rows(values_only=True))
check("the Read me says how to fill each new tab", all(f"{n} tab:" in rm for n in NEW), rm[-900:])
wb.close()
check("Customer: Fact, Value, From, Where to look", head(BOOK, "Customer") == ["ID", "Fact", "Value", "From", "Where to look"], head(BOOK, "Customer"))
check("Customer people: Name, Role, Title, Organization, Email, Phone",
      head(BOOK, "Customer people") == ["ID", "Name", "Role", "Title", "Organization", "Email", "Phone"])
check("Team: Name, Role", head(BOOK, "Effort Response Team") == ["ID", "Name", "Role"])
check("Data calls: Code, What we need, For section, Requirement, How much, Example, Owner, Due, Status, Answer, Note",
      head(BOOK, "Data calls") == ["ID", "Code", "What we need", "For section", "Requirement", "How much", "Example", "Owner", "Due",
                                   "Status", "Answer", "Note"], head(BOOK, "Data calls"))
check("Customer Q&A: No., Question, RFP text, Document, Section, Page, Paragraph, Category, Status, Owner, Answer, Answer came in, Note",
      head(BOOK, "Customer Q&A") == ["ID", "No.", "Question", "RFP text", "Document", "Section", "Page", "Paragraph", "Category", "Status",
                                     "Owner", "Answer", "Answer came in", "Note"], head(BOOK, "Customer Q&A"))
check("Deliverables: Name, Kind, Owner, Status, Due, Format, Page limit, Done (%), Notes",
      head(BOOK, "Deliverables") == ["ID", "Name", "Kind", "Owner", "Status", "Due", "Format", "Page limit", "Done (%)", "Notes"],
      head(BOOK, "Deliverables"))
check("Wall of Truth: What, Value, Kind, Appears beside, Wrong forms, Owner, Source, Notes, Last confirmed",
      head(BOOK, "Wall of Truth") == ["ID", "What", "Value", "Kind", "Appears beside", "Wrong forms", "Owner", "Source", "Notes",
                                      "Last confirmed"], head(BOOK, "Wall of Truth"))
CF = tab(BOOK, "Customer")
facts = [x["Fact"] for x in CF]
check("Customer lists every fact of Customer information but the three on the Effort tab, in the page's order",
      facts == [l for l in CI.LABELS if l not in CI.SHARED], facts)
bo = next(x for x in CF if x["Fact"] == "Buying office")
check("... a filled fact has its value, who typed it, and where to look", bo["Value"] == "Kestrel Range Contracting, Bldg 4"
      and "Pat Lee" in (bo["From"] or "") and "SF 33" in (bo["Where to look"] or ""), bo)
P = tab(BOOK, "Customer people")
P = [x for x in P if x["ID"] != c2]
check("the customer's person is a row", len(P) == 1 and P[0]["ID"] == c1 and P[0]["Name"] == "Dana Ortiz" and P[0]["Role"] == "Contracting Officer"
      and P[0]["Email"] == "d.ortiz@kestrel.example" and P[0]["Phone"] == "555-0100" and P[0]["Organization"] == "KRO", P)
TM = tab(BOOK, "Effort Response Team")
check("the team is a row a person", [(x["Name"], x["Role"]) for x in TM] == [("Pat Lee", "Proposal Manager"), ("J. Garcia", "Volume lead")], TM)
D = tab(BOOK, "Data calls")
check("the data call is a row with its code, a real due date and its status", len(D) == 1 and D[0]["ID"] == d1 and D[0]["Code"] == "DC-1"
      and D[0]["Due"] in (datetime.datetime(2026, 11, 20), datetime.date(2026, 11, 20)) and D[0]["Status"] == "Draft", D)
Q = tab(BOOK, "Customer Q&A")
check("the question is a row with its number and the customer's wording", len(Q) == 1 and Q[0]["ID"] == q1 and Q[0]["No."] == 1
      and Q[0]["RFP text"] == "Proposals shall not exceed 50 pages." and Q[0]["Category"] == "Format and submission" and Q[0]["Page"] == "12", Q)
V = tab(BOOK, "Deliverables")
check("the deliverable is a row", len(V) == 1 and V[0]["ID"] == v1 and V[0]["Kind"] == "Volume" and V[0]["Status"] == "Not started"
      and V[0]["Page limit"] == "30 pages", V)
T = tab(BOOK, "Wall of Truth")
check("the truth is a row, its context words as a list", len(T) == 1 and T[0]["ID"] == w1 and T[0]["Value"] == "142"
      and T[0]["Appears beside"] == "cleared staff, cleared employees" and T[0]["Kind"] == "Number" and T[0]["Last confirmed"], T)
ef = {x["Fact"]: x for x in tab(BOOK, "Effort")}
check("Customer and Solicitation number on the Effort tab now say they can be changed there", "change it there" not in (ef[EF.CUSTOMER]["About"] or "")
      and ef[EF.CUSTOMER]["Value"] == "Kestrel Range Office", ef[EF.CUSTOMER])
wb = openpyxl.load_workbook(BOOK)
dv = {(str(x.sqref)[:1], x.type) for x in wb["Data calls"].data_validations.dataValidation}
check("Excel refuses a data call status off the list and a word for its due date", ("J", "list") in dv and ("I", "date") in dv, dv)
dv = {(str(x.sqref)[:1], x.type) for x in wb["Customer Q&A"].data_validations.dataValidation}
check("... and a category or status off the list on Customer Q&A", ("I", "list") in dv and ("J", "list") in dv, dv)
wb.close()
check("a tick with nothing changed does nothing", settle(ws, LST, NAME) == 0 and EB.tick(ws, LST, NAME, who="pat", shown=dict(SHOWN), put_shown=put) is None)

# ------------------------------------------------------------------ adding in Excel: the fewest cells
edit(BOOK, all_of(
    add_row("Customer people", Name="Lee Park", Role="Contract Specialist", Email="l.park@kestrel.example"),
    add_row("Effort Response Team", Name="Ana Ruiz"),
    add_row("Data calls", **{"What we need": "Org chart for the transition team"}),
    add_row("Customer Q&A", Question="May résumés be in an appendix?"),
    add_row("Deliverables", Name="Attachment J-2 Pricing"),
    add_row("Wall of Truth", What="Years supporting the customer", Value="12"),
    set_cell("Customer", "Fact", "NAICS", "Value", "541330")), by="Ana Ruiz")
r = tick(ws, LST, NAME)
rec = R.Record(ws.root)
lp = next((c for c in rec.data.get("contacts", []) if c.get("name") == "Lee Park"), None)
check("a person typed with a name comes in with the role and e-mail", lp is not None and lp.get("role") == "Contract Specialist"
      and lp.get("email") == "l.park@kestrel.example" and CI.contacts(rec)[-1]["email"] == "l.park@kestrel.example", lp)
check("a team member typed with a name comes in", any(m["name"] == "Ana Ruiz" for m in rec.team()), rec.team())
dc = next((c for c in DC.items(rec) if c["question"].startswith("Org chart")), None)
check("a data call typed with what we need comes in as DC-2, a Draft, by who saved the workbook",
      dc is not None and DC.code_of(dc) == "DC-2" and dc["status"] == "Draft" and dc["who"] == "Ana Ruiz", dc)
qa = next((q for q in QA.items(rec) if q["question"].startswith("May r")), None)
check("a question typed alone comes in last, a Draft, category Other", qa is not None and qa["n"] == 2 and qa["status"] == "Draft"
      and qa["category"] == "Other", qa)
dv_ = next((d for d in DV.items(rec) if d["name"] == "Attachment J-2 Pricing"), None)
check("a deliverable typed with a name comes in, its kind read from the name", dv_ is not None and dv_["kind"] == "Attachment"
      and dv_["status"] == "Not started", dv_)
wt = next((t for t in WT.items(rec) if t["label"] == "Years supporting the customer"), None)
check("a truth typed with what and a value comes in, a number by its value, its own words as context", wt is not None and wt["value"] == "12"
      and wt["kind"] == "Number" and wt["context"] == ["years supporting the customer"], wt)
check("a customer fact typed in Value is the fact, typed by who saved the workbook", CI.fact(rec, "NAICS")["value"] == "541330"
      and CI.fact(rec, "NAICS")["by"] == "Ana Ruiz", CI.fact(rec, "NAICS"))
check("... the timeline says what came in", any("data calls: 1 added" in e["text"] and "Ana Ruiz" in e["text"] for e in rec.events(limit=3)),
      [e["text"] for e in rec.events(limit=3)])
settle(ws, LST, NAME)
D = tab(BOOK, "Data calls")
check("... and the app fills in the code, the ID and the status in the workbook", any(x["Code"] == "DC-2" and x["ID"] == dc["id"]
      and x["Status"] == "Draft" for x in D), D)
check("... and the question's number", any(x["No."] == 2 and x["ID"] == qa["id"] for x in tab(BOOK, "Customer Q&A")))
check("... then quiet", settle(ws, LST, NAME) == 0)

# ------------------------------------------------------------------ changing in Excel
edit(BOOK, all_of(
    set_cell("Data calls", "ID", d1, "Answer", "Kestrel Range support 2019 to 2025; Falcon test 2021 to 2024."),
    set_cell("Customer Q&A", "ID", q1, "Status", "submitted"),
    set_cell("Deliverables", "ID", v1, "Done (%)", 40),
    set_cell("Deliverables", "ID", v1, "Status", "Drafting"),
    set_cell("Wall of Truth", "ID", w1, "Value", "150"),
    set_cell("Effort Response Team", "Name", "J. Garcia", "Role", "Technical volume lead"),
    set_cell("Customer people", "ID", c1, "Phone", "555-0199"),
    set_cell("Effort", "Fact", EF.SOLICITATION, "Value", "KRO-26-R-0042 A1")), by="Ana Ruiz")
tick(ws, LST, NAME)
rec = R.Record(ws.root)
c = DC.get(rec, d1)
check("an answer typed for a data call makes it Answered, with its history", c["answer"].startswith("Kestrel Range") and c["status"] == "Answered"
      and c["history"] and c["history"][-1]["who"] == "Ana Ruiz", c)
q = QA.get(rec, q1)
check("a status typed in any case submits the question, with the day", q["status"] == "Submitted" and q.get("submitted"), q)
d = DV.get(rec, v1)
check("a deliverable's progress and status typed in Excel", d["progress"] == 40 and d["status"] == "Drafting", d)
t = WT.get(rec, w1)
check("a truth's new value keeps the old one, so the check still finds it", t["value"] == "150" and t["old"] and t["old"][-1]["value"] == "142", t)
check("a team member's role changed in Excel", rec.role_of("J. Garcia") == "Technical volume lead", rec.team())
check("a person's phone changed in Excel", rec.contact(c1)["phone"] == "555-0199" and CI.contacts(rec)[0]["phone"] == "555-0199", rec.contact(c1))
check("the solicitation number typed on the Effort tab goes into the effort's list", PUT and PUT[-1].get(EF.SOLICITATION) == "KRO-26-R-0042 A1", PUT)
settle(ws, LST, NAME)
check("... and settles", settle(ws, LST, NAME) == 0 and next(x for x in tab(BOOK, "Effort") if x["Fact"] == EF.SOLICITATION)["Value"] == "KRO-26-R-0042 A1")

# ------------------------------------------------------------------ changing in the app
rec = R.Record(ws.root)
DC.update(rec, d1, status="Placed")
QA.add(rec, "Is oral presentation required?", who="pat")
DV.update(rec, v1, owner="Ana Ruiz")
WT.add(rec, "Facility square footage", "48,000", kind="Number")
rec = R.Record(ws.root)
rec.add_member("B. Okafor", "Pricing")
CI.set_fact(R.Record(ws.root), "Set-aside", "Small business", who="pat", replace=True)
tick(ws, LST, NAME); settle(ws, LST, NAME)
check("a data call changed in the app is changed in the workbook", next(x for x in tab(BOOK, "Data calls") if x["ID"] == d1)["Status"] == "Placed")
check("a question added in the app is a row, numbered 3", any(x["Question"] == "Is oral presentation required?" and x["No."] == 3 for x in tab(BOOK, "Customer Q&A")))
check("a deliverable's owner changed in the app", next(x for x in tab(BOOK, "Deliverables") if x["ID"] == v1)["Owner"] == "Ana Ruiz")
check("a truth and a team member added in the app", any(x["What"] == "Facility square footage" for x in tab(BOOK, "Wall of Truth"))
      and any(x["Name"] == "B. Okafor" for x in tab(BOOK, "Effort Response Team")))
check("a customer fact typed in the app", next(x for x in tab(BOOK, "Customer") if x["Fact"] == "Set-aside")["Value"] == "Small business")

# ------------------------------------------------------------------ a row taken out in Excel
before_q = len(QA.items(R.Record(ws.root)))
edit(BOOK, all_of(drop_row("Data calls", "ID", dc["id"]), drop_row("Customer Q&A", "ID", q1), drop_row("Deliverables", "ID", dv_["id"]),
                  drop_row("Wall of Truth", "ID", wt["id"]), drop_row("Customer people", "Name", "Lee Park"), drop_row("Effort Response Team", "Name", "Ana Ruiz"),
                  drop_row("Customer", "Fact", "NAICS")))
tick(ws, LST, NAME)
import effortbookhold as EH                              # 4.187.2 (OV4): held until the proposal manager removes them
check("rows taken out in Excel are held, one each", sorted(h["tab"] for h in EH.held(R.Record(ws.root)))
      == ["Customer Q&A", "Customer people", "Data calls", "Deliverables", "Effort Response Team", "Wall of Truth"], EH.held(R.Record(ws.root)))
while EH.held(R.Record(ws.root)):
    EH.remove(R.Record(ws.root), 0, EB.TABS)
rec = R.Record(ws.root)
check("a data call, a question, a truth and a person removed leave their lists", DC.get(rec, dc["id"]) is None and QA.get(rec, q1) is None
      and WT.get(rec, wt["id"]) is None and not any(c_["name"] == "Lee Park" for c_ in rec.data["contacts"]))
kept = {x["tab"]: x for x in rec.data.get("removed_in_excel", [])}
check("... and each is kept whole in the effort's record with who and when", {"Data calls", "Customer Q&A", "Wall of Truth", "Customer people"} <= set(kept)
      and kept["Data calls"]["item"]["question"].startswith("Org chart") and kept["Customer Q&A"]["by"] == "R. Diaz", kept)
check("... the questions are numbered again", [q_["n"] for q_ in QA.items(rec)] == list(range(1, before_q)), [q_["n"] for q_ in QA.items(rec)])
check("a deliverable taken out goes where the app's Remove puts it, so it can be put back",
      DV.get(rec, dv_["id"]) is None and any(x["id"] == dv_["id"] for x in DV.removed(rec)))
check("a team member taken out leaves the team", not any(m["name"] == "Ana Ruiz" for m in rec.team()))
check("a customer fact's row taken out does not clear the fact", CI.fact(rec, "NAICS")["value"] == "541330")
settle(ws, LST, NAME)
check("... and its row comes back", any(x["Fact"] == "NAICS" and x["Value"] == "541330" for x in tab(BOOK, "Customer")), tab(BOOK, "Customer"))

# ------------------------------------------------------------------ rows with less than they need
before = json.dumps(R.Record(ws.root).data, sort_keys=True)
edit(BOOK, all_of(
    add_row("Customer people", Role="Technical POC / COR"),                       # no name
    add_row("Effort Response Team", Role="Graphics"),                                            # no name
    add_row("Data calls", Owner="J. Garcia", Status="Someday"),                   # nothing asked, a status off the list
    add_row("Data calls", **{"What we need": "Résumés", "Due": "soon"}),          # a word for a day
    add_row("Customer Q&A", Category="Technical"),                                # no question, no RFP text
    add_row("Deliverables", Owner="Pat Lee"),                                    # no name
    add_row("Wall of Truth", What="Contract value"),                             # no value
    add_row("Customer", Fact="Favourite colour", Value="Blue")))                  # not a fact the app knows
tick(ws, LST, NAME)
ref = EB.refused(ws)
by_tab = {}
for x in ref:
    by_tab.setdefault(x["tab"], []).append(x["column"])
check("each row with less than it needs is listed with the column it lacks",
      by_tab.get("Customer people") == ["Name"] and by_tab.get("Effort Response Team") == ["Name"] and sorted(by_tab.get("Data calls", [])) == ["Due", "Status", "What we need"]
      and by_tab.get("Customer Q&A") == ["Question"] and by_tab.get("Deliverables") == ["Name"] and by_tab.get("Wall of Truth") == ["Value"]
      and by_tab.get("Customer") == ["Fact"], by_tab)
check("... nothing is made of them", json.dumps(R.Record(ws.root).data, sort_keys=True) == before)
settle(ws, LST, NAME)
check("... and each is kept in the workbook as it was typed", any(x["Status"] == "Someday" for x in tab(BOOK, "Data calls"))
      and any(x["Fact"] == "Favourite colour" for x in tab(BOOK, "Customer")) and any(x["Role"] == "Graphics" for x in tab(BOOK, "Effort Response Team")))

# ------------------------------------------------------------------ a workbook of 4.186.0 (before these tabs) and its base
ws2, LST2, NAME2 = effort("older")
rec2 = R.Record(ws2.root)
DC.add(rec2, "Key personnel letters", owner="Pat Lee")
rec2.add_member("Pat Lee", "Proposal Manager")
BOOK2 = EB.book_path(LST2, NAME2)
st0 = EB.state_of(rec2)
old = {k: v for k, v in st0.items() if k not in ("custfacts", "contacts", "team", "datacalls", "custqa", "deliverables", "truths")}
EF.write(BOOK2, old, NAME2, [s["name"] for s in rec2.stages])
wb = openpyxl.load_workbook(BOOK2)
for n in NEW:
    if n in wb.sheetnames:
        wb.remove(wb[n])
wb.save(BOOK2); wb.close()
W.write_json(ws2.p(EB.BASE), {"format": 1, "facts": st0["facts"], "events": st0["events"]})
ws2.set(EB.KEY, {"stamp": EB._stamp(BOOK2), "sha": EB._sha(BOOK2), "readme": 3})
r = tick(ws2, LST2, NAME2)
rec2 = R.Record(ws2.root)
check("the first tick after the update removes nothing", len(DC.items(rec2)) == 1 and len(rec2.team()) == 1)
wb = openpyxl.load_workbook(BOOK2)
check("... and writes the new tabs before Allowed values", all(n in wb.sheetnames for n in NEW)
      and wb.sheetnames.index("Wall of Truth") < wb.sheetnames.index("Allowed values"), wb.sheetnames)
rm_rows = [str(x[0] or "") for x in wb["Read me"].iter_rows(values_only=True)]
check("... and the Read me gains their lines once", sum(1 for x in rm_rows if x.startswith("Effort Response Team tab:")) == 1, rm_rows)
wb.close()
DC.add(R.Record(ws2.root), "A second call")
tick(ws2, LST2, NAME2)
rm_rows = [str(x[0] or "") for x in openpyxl.load_workbook(BOOK2)["Read me"].iter_rows(values_only=True)]
check("... and a later write does not add them again", sum(1 for x in rm_rows if x.startswith("Effort Response Team tab:")) == 1)

# ------------------------------------------------------------------ the effort's list cannot take the customer now
ws3, LST3, NAME3 = effort("locked")
BOOK3 = EB.book_path(LST3, NAME3)
EB.tick(ws3, LST3, NAME3, who="pat", shown=dict(SHOWN), put_shown=put)


def refuse(vals):
    raise PermissionError("the list is open in Excel")


edit(BOOK3, set_cell("Effort", "Fact", EF.CUSTOMER, "Value", "Kestrel Range Office (North)"))
r = EB.tick(ws3, LST3, NAME3, who="pat", shown=dict(SHOWN), put_shown=refuse) or {}
check("a customer typed while the effort's list cannot be saved is not lost: the workbook is not written over, and it is said",
      next(x for x in tab(BOOK3, "Effort") if x["Fact"] == EF.CUSTOMER)["Value"] == "Kestrel Range Office (North)"
      and r.get("state") == "unread" and r.get("said"), r)

print(f"{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
