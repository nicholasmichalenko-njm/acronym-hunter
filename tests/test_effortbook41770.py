"""4.177.0 (ER1, claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"): an effort's own
workbook, <effort>_Effort_Record.xlsx, with the tabs Effort (one fact a row) and Calendar. The app reads it when it
changed and writes its own changes, merging row by row; a due date, a stage or the proposal manager typed in Excel
waits for the proposal manager; a cell the app cannot use is listed and never changed. Fictional data only."""
import datetime, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import branding as BR, effortbook as EB, effortcal as EC, effortrec as R, formats as F, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def effort(tag):
    """A fictional effort: (its workspace, the path of its list, its name)."""
    d = os.path.join(tmp, tag); os.makedirs(d)
    lst = os.path.join(d, "Kestrel_Effort_List.xlsx")
    ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
    return ws, lst, "Kestrel"


def rec_of(ws):
    return R.Record(ws.root)


def edit(path, fn, by="R. Diaz"):
    """A person changes the workbook in Excel and saves it."""
    wb = openpyxl.load_workbook(path)
    fn(wb)
    wb.properties.lastModifiedBy = by
    wb.save(path); wb.close()


def rows(path, tab):
    wb = openpyxl.load_workbook(path)
    out = [[c for c in r] for r in wb[tab].iter_rows(values_only=True)]
    wb.close()
    return out


def fact_row(path, fact):
    rs = rows(path, "Effort")
    head = rs[0]
    r = next(r for r in rs[1:] if r[0] == fact)
    return dict(zip(head, r))


def cal(path):
    rs = rows(path, "Calendar")
    return [dict(zip(rs[0], r)) for r in rs[1:] if any(v not in (None, "") for v in r)]


def set_fact(fact, value):
    def fn(wb):
        ws = wb["Effort"]
        for r in ws.iter_rows(min_row=2):
            if r[0].value == fact:
                r[1].value = value
    return fn


def tick(ws, lst, name, **k):
    return EB.tick(ws, lst, name, who="pat", **k) or {}


# ------------------------------------------------------------------ the first write
ws, LST, NAME = effort("one")
rec = rec_of(ws)
rec.set_due("2026-12-15T14:00", "MT")
BR.set_identity(rec, pm="Pat Lee")
rec.data["opportunity"] = "OPP-0042"; rec.save()
kick = EC.add_entry(rec, kind="Meeting", date="2026-11-02", start="09:00", end="10:00", zone="MT", title="Kickoff",
                    owner="Pat Lee", location="Room 4", details="Bring the outline")
BOOK = EB.book_path(LST, NAME)
check("the workbook is the effort's own file, named Effort Record", os.path.basename(BOOK) == "Kestrel_Effort_Record.xlsx", BOOK)
check("... beside the effort's list", os.path.dirname(BOOK) == os.path.dirname(LST))
r = tick(ws, LST, NAME)
check("the first tick writes it", r.get("state") == "written" and os.path.isfile(BOOK), r)
wb = openpyxl.load_workbook(BOOK)
check("its tabs: Read me first, Effort, Calendar, Allowed values", wb.sheetnames[0] == "Read me"
      and {"Effort", "Calendar", "Allowed values"} <= set(wb.sheetnames), wb.sheetnames)
rm = {r_[0]: r_[1] for r_ in wb["Read me"].iter_rows(values_only=True) if r_ and r_[0]}
check("Read me says what it is and whose", rm.get("This workbook is") == "Effort Record" and rm.get("It belongs to") == "Kestrel", rm)
check("... and its format, the number formats.py lists", rm.get("Format") == F.number("effort record workbook") == EB.FORMAT, rm)
check("the Effort tab's columns", [c.value for c in wb["Effort"][1]][:4] == ["Fact", "Value", "In effect", "About"])
check("the Calendar tab's columns: a hidden ID, then the calendar file's ten",
      [c.value for c in wb["Calendar"][1]] == ["ID"] + list(EC.COLUMNS) and wb["Calendar"].column_dimensions["A"].hidden)
dvs = wb["Calendar"].data_validations.dataValidation
kind_dv = [d for d in dvs if "F2" in str(d.sqref)]
check("Kind refuses a word off its list, with a message", kind_dv and kind_dv[0].type == "list" and kind_dv[0].errorStyle == "stop"
      and kind_dv[0].showErrorMessage and "Kind accepts" in (kind_dv[0].error or ""), [(d.type, str(d.sqref)) for d in dvs])
check("Date refuses what is not a day", any(d.type == "date" and "B2" in str(d.sqref) and d.showErrorMessage for d in dvs))
av = [r_ for r_ in wb["Allowed values"].iter_rows(values_only=True)]
kinds_row = next(r_ for r_ in av if r_[0] == "Calendar" and r_[1] == "Kind")
check("Allowed values lists the kinds", "Meeting" in kinds_row and "Review" in kinds_row and "Task" not in kinds_row, kinds_row)
# his rule of 2026-12-11 12:03 MT: "allow someone to add things to it from either it or the app itself and be inuitive"
tb_e, tb_c = list(wb["Effort"].tables.values()), list(wb["Calendar"].tables.values())
check("each tab is an Excel table, so a row typed under the last one joins it", len(tb_e) == 1 and len(tb_c) == 1
      and tb_c[0].ref == f"A1:K{wb['Calendar'].max_row}" and tb_e[0].ref == f"A1:D{wb['Effort'].max_row}", (tb_e, tb_c))
check("... with the header row kept in view", wb["Calendar"].freeze_panes == "A2" and wb["Effort"].freeze_panes == "A2")
rm_text = " ".join(str(r_[0]) for r_ in wb["Read me"].iter_rows(values_only=True) if r_ and r_[0])
check("Read me says how to add a row and what the app fills in", "To add a date" in rm_text and "Date and What" in rm_text
      and "the app fills" in rm_text and "To add a fact of your own" in rm_text, rm_text)
wb.close()
d = fact_row(BOOK, "Proposal due date")
check("the due date is a fact, a real date, with what is in effect beside it",
      d["Value"] in (datetime.date(2026, 12, 15), datetime.datetime(2026, 12, 15)) and d["In effect"] == d["Value"], d)
check("... its time and zone are facts too", EC.parse_time(fact_row(BOOK, "Proposal due time")["Value"]) == "14:00"
      and fact_row(BOOK, "Time zone")["Value"] == "MT")
check("the proposal manager, the opportunity number and the current stage are facts",
      fact_row(BOOK, "Proposal manager")["Value"] == "Pat Lee" and fact_row(BOOK, "Opportunity number")["Value"] == "OPP-0042"
      and fact_row(BOOK, "Current stage")["Value"] == "Intake")
check("each stage's planned dates are facts", "Red team: planned start" in [r_[0] for r_ in rows(BOOK, "Effort")])
c = cal(BOOK)
check("the calendar entry is a row with its id", len(c) == 1 and c[0]["ID"] == kick and c[0]["What"] == "Kickoff"
      and c[0]["Kind"] == "Meeting" and EC.parse_time(c[0]["Start time"]) == "09:00", c)
check("nothing waits and nothing is refused", EB.waiting(ws) == [] and EB.refused(ws) == [])
check("a tick with nothing changed does nothing", EB.tick(ws, LST, NAME) is None)

# ------------------------------------------------------------------ people fill it in while the app is open
def add_rows(wb):
    s = wb["Calendar"]
    s.append([None, datetime.date(2026, 11, 20), "1:00 PM", "3:00 PM", "MT", "Review", "Pink team", "Ana Ruiz", "", "Room 2", "Volume I"])
    s.cell(1, 12).value = "Dial-in"                       # a column of the person's own
    s.cell(2, 12).value = "555-0100"
    own = wb.create_sheet("My notes"); own.append(["anything"])
edit(BOOK, add_rows)
r = tick(ws, LST, NAME)
ev = rec_of(ws).data["events"]
pink = next((e for e in ev if e["title"] == "Pink team"), None)
check("a row typed in Excel is on the app's calendar", pink is not None and pink["kind"] == "Review" and pink["date"] == "2026-11-20"
      and pink["start"] == "13:00" and pink["end"] == "15:00" and pink["owner"] == "Ana Ruiz", ev)
check("... and the tick says it read the workbook", any("effort's workbook" in s for s in r.get("said", [])) and r.get("changed"), r)
c = cal(BOOK)
check("the row got its id in the workbook", len(c) == 2 and all(x["ID"] for x in c) and {x["ID"] for x in c} == {e["id"] for e in ev}, c)
check("a column of the person's own is kept, on its row", next(x for x in c if x["What"] == "Kickoff").get("Dial-in") == "555-0100", c)
wb = openpyxl.load_workbook(BOOK)
check("a tab of the person's own is kept", "My notes" in wb.sheetnames and wb["My notes"]["A1"].value == "anything")
wb.close()
check("the timeline says where it came from", any("effort's workbook" in e["text"] for e in rec_of(ws).data["timeline"]))

# the app and Excel change different rows at once: both are kept
rec = rec_of(ws)
EC.update_entry(rec, kick, location="Room 9")
def move_pink(wb):
    s = wb["Calendar"]
    for row in s.iter_rows(min_row=2):
        if row[6].value == "Pink team":
            row[9].value = "Room 7"
edit(BOOK, move_pink)
r = tick(ws, LST, NAME)
ev = {e["title"]: e for e in rec_of(ws).data["events"]}
c = {x["What"]: x for x in cal(BOOK)}
check("the app's change and Excel's change to different rows are both kept",
      ev["Kickoff"]["location"] == "Room 9" and ev["Pink team"]["location"] == "Room 7"
      and c["Kickoff"]["Location"] == "Room 9" and c["Pink team"]["Location"] == "Room 7", (ev, c))

# the same row changed in both places: the workbook's is kept, and said
rec = rec_of(ws)
EC.update_entry(rec, kick, details="App words")
def kick_details(wb):
    for row in wb["Calendar"].iter_rows(min_row=2):
        if row[6].value == "Kickoff":
            row[10].value = "Excel words"
edit(BOOK, kick_details)
r = tick(ws, LST, NAME)
check("changed in both places: the workbook's is kept", next(e for e in rec_of(ws).data["events"] if e["id"] == kick)["details"] == "Excel words")
check("... and the person is told", any("both places" in s and "Kickoff" in s for s in r.get("said", [])), r.get("said"))

# a row taken out in Excel goes; an entry removed in the app goes from the workbook
def drop_pink(wb):
    s = wb["Calendar"]
    for row in s.iter_rows(min_row=2):
        if row[6].value == "Pink team":
            s.delete_rows(row[0].row)
            return
edit(BOOK, drop_pink)
tick(ws, LST, NAME)
import effortbookhold as EH                              # 4.187.2 (OV4): held until the proposal manager removes it
check("a row taken out in Excel is held for the proposal manager", [h["label"] for h in EH.held(rec_of(ws))] == ["Pink team, 2026-11-20"]
      and "Pink team" in [e["title"] for e in rec_of(ws).data["events"]], EH.held(rec_of(ws)))
EH.remove(rec_of(ws), 0, EB.TABS)
tick(ws, LST, NAME)
check("... and once removed it leaves the app's calendar", [e["title"] for e in rec_of(ws).data["events"]] == ["Kickoff"])
rec = rec_of(ws)
orals = EC.add_entry(rec, kind="Orals", date="2027-01-12", title="Orals")
tick(ws, LST, NAME)
check("an entry added in the app is a row", sorted(x["What"] for x in cal(BOOK)) == ["Kickoff", "Orals"])
EC.remove_event(rec_of(ws), orals)
tick(ws, LST, NAME)
check("an entry removed in the app leaves the workbook", [x["What"] for x in cal(BOOK)] == ["Kickoff"], cal(BOOK))

# adding in Excel takes the fewest cells: a day and what happens
def short_row(wb):
    wb["Calendar"].append([None, datetime.date(2026, 11, 5), None, None, None, None, "Site visit"])
    wb["Calendar"].append([None, datetime.date(2026, 11, 6)])
edit(BOOK, short_row)
tick(ws, LST, NAME)
sv = next((e for e in rec_of(ws).data["events"] if e["title"] == "Site visit"), None)
check("a row with only Date and What is an entry (its Kind reads as Other)", sv is not None and sv["kind"] == "Other" and sv["date"] == "2026-11-05", sv)
check("a row with a day and nothing else is kept and listed with what it lacks, never dropped or made up",
      [(x["column"], x["typed"]) for x in EB.refused(ws)] == [("What", "")] and "few words" in EB.refused(ws)[0]["allowed"]
      and not any(e["date"] == "2026-11-06" for e in rec_of(ws).data["events"])
      and any(x["Date"] in (datetime.date(2026, 11, 6), datetime.datetime(2026, 11, 6)) and not x["What"] for x in cal(BOOK)), (EB.refused(ws), cal(BOOK)))
def fill_what(wb):
    for row in wb["Calendar"].iter_rows(min_row=2):
        if row[1].value in (datetime.date(2026, 11, 6), datetime.datetime(2026, 11, 6)) and not row[6].value:
            row[6].value = "Badge pickup"
edit(BOOK, fill_what)
tick(ws, LST, NAME)
check("... and once What is typed it is an entry", any(e["title"] == "Badge pickup" for e in rec_of(ws).data["events"]) and EB.refused(ws) == [])
wb = openpyxl.load_workbook(BOOK)
check("the table grows with the rows the app writes", list(wb["Calendar"].tables.values())[0].ref == f"A1:L{wb['Calendar'].max_row}",
      list(wb["Calendar"].tables.values())[0].ref)
wb.close()
for t_ in ("Site visit", "Badge pickup"):
    EC.remove_event(rec_of(ws), next(e["id"] for e in rec_of(ws).data["events"] if e["title"] == t_))
tick(ws, LST, NAME)

# a row copied and pasted in Excel carries the first one's hidden id: it is a new entry, not the same one
def paste(wb):
    s = wb["Calendar"]
    src = [c_.value for c_ in s[2]]
    src[1] = datetime.date(2026, 11, 9); src[6] = "Kickoff, part two"
    s.append(src)
edit(BOOK, paste)
tick(ws, LST, NAME)
ev = rec_of(ws).data["events"]
check("a pasted row with a copied id is a new entry", sorted(e["title"] for e in ev) == ["Kickoff", "Kickoff, part two"]
      and len({e["id"] for e in ev}) == 2, ev)
check("... and its id in the workbook is its own", len({x["ID"] for x in cal(BOOK)}) == 2)

# a fact that is not held comes in at once
edit(BOOK, set_fact("Opportunity number", "OPP-0099"))
tick(ws, LST, NAME)
check("the opportunity number typed in Excel is read at once", rec_of(ws).data["opportunity"] == "OPP-0099")
check("... and nothing waits for it", EB.waiting(ws) == [])

# ------------------------------------------------------------------ a due date typed in Excel waits
edit(BOOK, set_fact("Proposal due date", datetime.date(2026, 12, 18)), by="Ana Ruiz")
r = tick(ws, LST, NAME)
check("a due date typed in Excel does not change the effort's due date", rec_of(ws).data["due"] == "2026-12-15T14:00")
wt = EB.waiting(ws)
check("it waits, with what is in effect, what was typed and who saved it", len(wt) == 1 and wt[0]["fact"] == "Proposal due date"
      and wt[0]["now"] == "2026-12-15" and wt[0]["typed"] == "2026-12-18" and wt[0]["by"] == "Ana Ruiz" and wt[0].get("since"), wt)
check("... and the tick says so", any("waiting for the proposal manager" in s and "Proposal due date" in s for s in r.get("said", [])), r.get("said"))
rec = rec_of(ws); EC.update_entry(rec, kick, owner="Sam Ito")        # the app writes the workbook while it waits
tick(ws, LST, NAME)
d = fact_row(BOOK, "Proposal due date")
check("the typed cell is left as typed while it waits; In effect says what the app uses",
      EC.parse_date(d["Value"]) == datetime.date(2026, 12, 18) and EC.parse_date(d["In effect"]) == datetime.date(2026, 12, 15), d)
check("... and it still waits, since the same moment", EB.waiting(ws) and EB.waiting(ws)[0]["since"] == wt[0]["since"])
got = EB.accept(ws, LST, NAME, "Proposal due date", who="Pat Lee")
check("the proposal manager accepts it: the due date changes", got is True and rec_of(ws).data["due"] == "2026-12-18T14:00", got)
check("... nothing waits", EB.waiting(ws) == [])
d = fact_row(BOOK, "Proposal due date")
check("... and In effect follows", EC.parse_date(d["In effect"]) == datetime.date(2026, 12, 18) == EC.parse_date(d["Value"]), d)
check("... and the timeline names who typed it and who accepted", any("Ana Ruiz" in e["text"] and "Due date" in e["text"]
                                                                   for e in rec_of(ws).data["timeline"]), rec_of(ws).data["timeline"][-3:])

edit(BOOK, set_fact("Proposal due time", "5:00 PM"))
tick(ws, LST, NAME)
check("a due time typed in Excel waits too", [x["fact"] for x in EB.waiting(ws)] == ["Proposal due time"] and EB.waiting(ws)[0]["typed"] == "17:00")
got = EB.keep(ws, LST, NAME, "Proposal due time", who="Pat Lee")
check("the proposal manager keeps what is in effect: the cell is put back", got is True and EB.waiting(ws) == []
      and EC.parse_time(fact_row(BOOK, "Proposal due time")["Value"]) == "14:00" and rec_of(ws).data["due"] == "2026-12-18T14:00")

# a stage and the proposal manager wait as well
edit(BOOK, lambda wb: (set_fact("Current stage", "Red team")(wb), set_fact("Red team: planned start", datetime.date(2026, 11, 30))(wb),
                       set_fact("Proposal manager", "Ana Ruiz")(wb)))
tick(ws, LST, NAME)
rec = rec_of(ws)
check("a stage, a stage's date and the proposal manager typed in Excel wait",
      sorted(x["fact"] for x in EB.waiting(ws)) == ["Current stage", "Proposal manager", "Red team: planned start"]
      and rec.stage()["name"] == "Intake" and BR.identity(rec)["pm"] == "Pat Lee", EB.waiting(ws))
check("accepting the stage moves the effort", EB.accept(ws, LST, NAME, "Current stage", who="Pat Lee") is True
      and rec_of(ws).stage()["name"] == "Red team")
check("accepting the date plans the stage", EB.accept(ws, LST, NAME, "Red team: planned start", who="Pat Lee") is True
      and next(s for s in rec_of(ws).stages if s["name"] == "Red team")["planned"] == "2026-11-30")
EB.keep(ws, LST, NAME, "Proposal manager", who="Pat Lee")
check("... and the proposal manager stays", BR.identity(rec_of(ws))["pm"] == "Pat Lee" and fact_row(BOOK, "Proposal manager")["Value"] == "Pat Lee")

# the proposal manager's own change in the app is not held (and is written)
rec_of(ws).set_due("2026-12-21T12:00", "ET")
tick(ws, LST, NAME)
d = fact_row(BOOK, "Proposal due date")
check("a due date set in the app is written, never held", EB.waiting(ws) == [] and EC.parse_date(d["Value"]) == datetime.date(2026, 12, 21)
      and fact_row(BOOK, "Time zone")["Value"] == "ET", (d, EB.waiting(ws)))

# ------------------------------------------------------------------ a cell the app cannot use
def bad(wb):
    s = wb["Calendar"]
    s.append([None, "soon", "", "", "", "Meeting", "Vendor call", "", "", "", ""])
    s.append([None, datetime.date(2026, 12, 1), "", "", "", "Task", "Order binders", "", "", "", ""])
    set_fact("Red team: planned end", "after the review")(wb)
edit(BOOK, bad)
r = tick(ws, LST, NAME)
rf = EB.refused(ws)
check("cells the app cannot use are listed by tab, row and column", sorted((x["tab"], x["column"], x["typed"]) for x in rf)
      == [("Calendar", "Date", "soon"), ("Calendar", "Kind", "Task"), ("Effort", "Value", "after the review")], rf)
check("... each with what it accepts", all(x["allowed"] for x in rf) and any("Tasks" in x["allowed"] or "Meeting" in x["allowed"] for x in rf), rf)
check("... and the tick says so", any("could not be used" in s for s in r.get("said", [])), r.get("said"))
check("their rows are not on the app's calendar", not any(e["title"] in ("Vendor call", "Order binders") for e in rec_of(ws).data["events"]))
rec = rec_of(ws); EC.add_entry(rec, kind="Milestone", date="2026-12-05", title="Draft freeze")
tick(ws, LST, NAME)
c = cal(BOOK)
check("the app's next write leaves those rows as typed", any(x["What"] == "Vendor call" and x["Date"] == "soon" for x in c)
      and any(x["What"] == "Order binders" and x["Kind"] == "Task" for x in c) and any(x["What"] == "Draft freeze" for x in c), c)
check("... and the fact's cell as typed", fact_row(BOOK, "Red team: planned end")["Value"] == "after the review")
check("... and they are still listed", len(EB.refused(ws)) == 3, EB.refused(ws))
def fix(wb):
    for row in wb["Calendar"].iter_rows(min_row=2):
        if row[6].value == "Vendor call":
            row[1].value = datetime.date(2026, 12, 3)
edit(BOOK, fix)
tick(ws, LST, NAME)
check("a cell put right in Excel is read", any(e["title"] == "Vendor call" and e["date"] == "2026-12-03" for e in rec_of(ws).data["events"])
      and len(EB.refused(ws)) == 2)

# ------------------------------------------------------------------ a row of the person's own on the Effort tab
def own_fact(wb):
    wb["Effort"].append(["Contracting officer", "J. Okafor", None, None])
edit(BOOK, own_fact)
tick(ws, LST, NAME)
rec = rec_of(ws); rec.data["opportunity"] = "OPP-0100"; rec.save()
tick(ws, LST, NAME)
check("a fact of the person's own is kept when the app writes", fact_row(BOOK, "Contracting officer")["Value"] == "J. Okafor"
      and fact_row(BOOK, "Opportunity number")["Value"] == "OPP-0100")

# ------------------------------------------------------------------ Excel has it open
real = EB._replace
def locked(_a, _b):
    raise PermissionError("open in Excel")
EB._replace = locked
rec = rec_of(ws); EC.add_entry(rec, kind="Meeting", date="2026-12-08", title="Stand-up")
r = tick(ws, LST, NAME)
check("while Excel has it open the change waits, and the tick says so", r.get("state") == "waiting"
      and any("open in Excel" in s for s in r.get("said", [])), r)
check("... and no temporary file is left beside it", not [f for f in os.listdir(os.path.dirname(BOOK)) if ".tmp" in f], os.listdir(os.path.dirname(BOOK)))
EB._replace = real
r = tick(ws, LST, NAME)
check("... and is written once it is free", r.get("state") == "written" and any(x["What"] == "Stand-up" for x in cal(BOOK)), r)

# ------------------------------------------------------------------ a workbook that cannot be read is never written over
with open(BOOK, "rb") as f:
    good = f.read()
with open(BOOK, "wb") as f:
    f.write(b"not a workbook")
rec = rec_of(ws); EC.add_entry(rec, kind="Meeting", date="2026-12-09", title="Sync")
r = tick(ws, LST, NAME)
with open(BOOK, "rb") as f:
    now = f.read()
check("a workbook that cannot be opened is not written over, and it is said", now == b"not a workbook" and r.get("state") == "unread"
      and any("could not be" in s for s in r.get("said", [])), r)
with open(BOOK, "wb") as f:
    f.write(good)
tick(ws, LST, NAME)
check("... once it reads again, the waiting change is written", any(x["What"] == "Sync" for x in cal(BOOK)))

# a standards workbook under this name is not taken as the effort's record
ws4, LST4, _n = effort("four")
import standardsbook as SB, prodrules as PRL
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
SB.write(EB.book_path(LST4, NAME), PRL.load(cfg)["company"], [])
before = open(EB.book_path(LST4, NAME), "rb").read()
r = tick(ws4, LST4, NAME)
check("a workbook that says it is Global Standards is not read or written as the effort's record",
      r.get("state") == "unread" and open(EB.book_path(LST4, NAME), "rb").read() == before, r)

# ------------------------------------------------------------------ a second PC: the workbook is the record
ws2 = W.Workspace(os.path.join(tmp, "one", "appdata_pc2"), "Kestrel"); os.makedirs(ws2.root, exist_ok=True)
r = tick(ws2, LST, NAME)
rec2 = rec_of(ws2)
check("a PC that never saw the effort takes the due date in effect from the workbook, with nothing waiting",
      rec2.data["due"] == "2026-12-21T12:00" and rec2.data["zone"] == "ET" and not [x for x in EB.waiting(ws2) if x["fact"].startswith("Proposal due")], (rec2.data["due"], EB.waiting(ws2)))
check("... and the calendar, the stage and the proposal manager", {e["title"] for e in rec2.data["events"]} == {e["title"] for e in rec_of(ws).data["events"]}
      and rec2.stage()["name"] == "Red team" and BR.identity(rec2)["pm"] == "Pat Lee")
check("... with the same ids as the first PC", {e["id"] for e in rec2.data["events"]} == {e["id"] for e in rec_of(ws).data["events"]})
rec2.set_due("2026-12-22T12:00", "ET")                      # accepted or set on the second PC
tick(ws2, LST, NAME)
tick(ws, LST, NAME)
check("a due date set on one PC reaches the other through In effect, without waiting",
      rec_of(ws).data["due"] == "2026-12-22T12:00" and EB.waiting(ws) == [], (rec_of(ws).data["due"], EB.waiting(ws)))

# a workbook a person made by hand, for an effort with nothing set: the calendar comes in, the due date waits
ws3, LST3, _n = effort("three")
wb = openpyxl.Workbook(); s = wb.active; s.title = "Calendar"
s.append(list(EC.COLUMNS)); s.append([datetime.date(2027, 2, 1), "", "", "", "Review", "Red team", "", "", "", ""])
e_ = wb.create_sheet("Effort"); e_.append(["Fact", "Value"]); e_.append(["Proposal due date", datetime.date(2027, 3, 1)])
wb.properties.lastModifiedBy = "Sam Ito"
wb.save(EB.book_path(LST3, NAME)); wb.close()
r = tick(ws3, LST3, NAME)
check("a workbook made by hand: its calendar rows come in", [e["title"] for e in rec_of(ws3).data["events"]] == ["Red team"], r)
check("... its due date waits", rec_of(ws3).data["due"] == "" and [x["fact"] for x in EB.waiting(ws3)] == ["Proposal due date"])
check("... and the app adds its tabs and columns without losing the rows", {"Read me", "Allowed values"} <= set(openpyxl.load_workbook(EB.book_path(LST3, NAME)).sheetnames)
      and [x["What"] for x in cal(EB.book_path(LST3, NAME))] == ["Red team"])

# what the workbook holds cannot be kept (a gate, a locked record): said once for that saving, not at every tick
ws5, LST5, _n = effort("kept")
tick(ws5, LST5, NAME)
edit(EB.book_path(LST5, NAME), set_fact("Opportunity number", "OPP-77"))
_apply = EB.apply
def _boom(*a, **k): raise RuntimeError("held")
EB.apply = _boom
r1 = EB.tick(ws5, LST5, NAME); r2 = EB.tick(ws5, LST5, NAME)
EB.apply = _apply
check("what could not be kept is said once", r1 and r1["state"] == "unread" and len(r1["said"]) == 1 and r2["said"] == [], (r1, r2))
r3 = EB.tick(ws5, LST5, NAME)
check("... and is read at the next tick that can keep it", rec_of(ws5).data.get("opportunity") == "OPP-77", r3)

# Excel has the workbook open: the writer stops before it does the work of writing, and leaves no file behind
import effortbookfile as EF
_locked = EF._locked; EF._locked = lambda p: True
_p5 = EB.book_path(LST5, NAME)
try:
    EF.write(_p5, EB.state_of(rec_of(ws5)), NAME); _raised = False
except PermissionError:
    _raised = True
EF._locked = _locked
check("a workbook open in Excel stops the writer at once, with no temporary file", _raised and not os.path.exists(_p5 + ".tmp.xlsx"))
check("... and one that is not open is not taken for locked", EF._locked(_p5) is False)

# ------------------------------------------------------------------ the pieces
st = EB.state_of(rec_of(ws))
check("state_of: facts by name and the calendar's entries", st["facts"]["Proposal due date"] == "2026-12-22" and st["facts"]["Proposal due time"] == "12:00"
      and all(set(EC.ENTRY_FIELDS) <= set(e) for e in st["events"]), st["facts"])
check("the held facts are the due date, its time and zone, the stage, the stages' dates and the proposal manager",
      all(EB.held(k) for k in ("Proposal due date", "Proposal due time", "Time zone", "Current stage", "Proposal manager", "Red team: planned end"))
      and not EB.held("Opportunity number"))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
