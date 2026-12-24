"""4.182.0 (ER2, claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"): the effort's own
workbook gains the tabs Tasks, Meetings, Topics and Notes, read and written live as the Calendar tab is. A row can be
added in Excel with the fewest cells that make sense or in the app; a row with less is kept and listed; a workbook and
a base written before these tabs lose nothing. Fictional data only."""
import datetime, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import effortbook as EB, effortbookfile as EF, effortbooktabs as TB, effortcal as EC, effortrec as R, meetings as MT, workspace as W

ER6 = ["Customer", "Customer people", "Effort Response Team", "Data calls", "Customer Q&A", "Deliverables", "Wall of Truth"]   # 4.187.0 (ER6): the Overview tabs come after Decisions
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


def tick(ws, lst, name, **k):
    return EB.tick(ws, lst, name, who="pat", **k) or {}


def settle(ws, lst, name):
    """Tick until nothing is left to do; the number of ticks that did something."""
    n = 0
    while n < 6 and EB.tick(ws, lst, name, who="pat") is not None:
        n += 1
    return n


def row_of(ws_, head, **cells):
    return [cells.get(h) for h in head]


def add_row(name, **cells):
    def fn(wb):
        ws_ = wb[name]
        head = [c.value for c in ws_[1]]
        ws_.append([cells.get(h) for h in head])
    return fn


def set_cell(name, find_col, find, col, value):
    def fn(wb):
        ws_ = wb[name]
        head = [c.value for c in ws_[1]]
        for r in ws_.iter_rows(min_row=2):
            if r[head.index(find_col)].value == find:
                r[head.index(col)].value = value
    return fn


def drop_row(name, find_col, find):
    def fn(wb):
        ws_ = wb[name]
        head = [c.value for c in ws_[1]]
        for r in list(ws_.iter_rows(min_row=2)):
            if r[head.index(find_col)].value == find:
                ws_.delete_rows(r[0].row)
                return
    return fn


# ------------------------------------------------------------------ the first write
ws, LST, NAME = effort("one")
rec = R.Record(ws.root)
t1 = rec.add_task("Chase the past performance forms", owner="J. Garcia", due="2026-11-20", about="Volume III", notes="Two are late.\nAsk again Friday.")
m1 = MT.add_meeting(rec, "Kickoff", "2026-11-02", start="09:00", end="10:00", zone="MT", participants=["Pat Lee", "J. Garcia"],
                    notes="Agenda\n- Outline\n- Themes")
tp1 = MT.add_topic(rec, m1, "Confirm the page limit with contracts", owner="Pat Lee", target="1.1 Technical Approach")
n1 = rec.add_note("The customer prefers charts over tables.", who="Pat Lee")
q1 = rec.add_note("Is the SOW the latest one?", question=True, who="J. Garcia")
BOOK = EB.book_path(LST, NAME)
r = tick(ws, LST, NAME)
wb = openpyxl.load_workbook(BOOK)
check("the workbook's tabs, in order: Read me, Effort, Calendar, Tasks, Meetings, Topics, Notes, (4.183.0) Acronyms, Decisions, Allowed values",
      wb.sheetnames == ["Read me", "Effort", "Calendar", "Tasks", "Meetings", "Topics", "Notes", "Acronyms", "Decisions"] + ER6 + ["Allowed values"], wb.sheetnames)
check("each new tab is an Excel table with the header kept in view and a hidden ID column",
      all(len(wb[n].tables) == 1 and wb[n].freeze_panes == "A2" and wb[n].column_dimensions["A"].hidden and wb[n]["A1"].value == "ID"
          for n in ("Tasks", "Meetings", "Topics", "Notes")))
check("Tasks: Title, Owner, Due date, Due time, Stage, Status, About, Notes",
      [c.value for c in wb["Tasks"][1]] == ["ID", "Title", "Owner", "Due date", "Due time", "Stage", "Status", "About", "Notes"])
check("Meetings: Date, Start time, End time, Time zone, Title, Who came, Notes",
      [c.value for c in wb["Meetings"][1]] == ["ID", "Date", "Start time", "End time", "Time zone", "Title", "Who came", "Notes"])
check("Topics: Meeting, Topic, Kind, Owner, Status, Points at",
      [c.value for c in wb["Topics"][1]] == ["ID", "Meeting", "Topic", "Kind", "Owner", "Status", "Points at"])
check("Notes: Note, About, Who, When, Kind, Status, Answer, with Name, Topics and Sent To (4.330.0)",
      [c.value for c in wb["Notes"][1]] == ["ID", "Note", "Name", "Topics", "About", "Who", "When", "Kind", "Status", "Answer", "Sent To"], [c.value for c in wb["Notes"][1]])
rm = " ".join(str(r_[0] or "") for r_ in wb["Read me"].iter_rows(values_only=True))
check("Read me says how to add a task, a meeting, a topic and a note", all(x in rm for x in ("Tasks tab:", "Meetings tab:", "Topics tab:", "Notes tab:")))
dvs = {str(dv.sqref): dv for dv in wb["Tasks"].data_validations.dataValidation}
check("Excel refuses a status off the list and a word for a due date", any(dv.type == "list" and dv.showErrorMessage for dv in dvs.values())
      and any(dv.type == "date" for dv in dvs.values()), list(dvs))
tdv = [dv for dv in wb["Topics"].data_validations.dataValidation if str(dv.sqref).startswith("B")]
check("the Topics tab offers the meetings in a drop-down and refuses nothing typed there", len(tdv) == 1 and tdv[0].type == "list"
      and not tdv[0].showErrorMessage, tdv)
wb.close()
T = tab(BOOK, "Tasks")
check("the task is a row: its title, owner, a real date, its stage by name and its status",
      len(T) == 1 and T[0]["ID"] == t1 and T[0]["Title"] == "Chase the past performance forms" and T[0]["Owner"] == "J. Garcia"
      and EC.parse_date(T[0]["Due date"]) == datetime.date(2026, 11, 20) and T[0]["Stage"] == "Intake" and T[0]["Status"] == "Not started"
      and T[0]["Notes"] == "Two are late.\nAsk again Friday.", T)
M = tab(BOOK, "Meetings")
check("the meeting is a row with its notes in one cell", len(M) == 1 and M[0]["ID"] == m1 and M[0]["Title"] == "Kickoff"
      and M[0]["Who came"] == "Pat Lee, J. Garcia" and M[0]["Notes"] == "Agenda\n- Outline\n- Themes", M)
TP = tab(BOOK, "Topics")
check("the topic is a row that names its meeting by date and title", len(TP) == 1 and TP[0]["ID"] == tp1 and TP[0]["Meeting"] == "2026-11-02 Kickoff"
      and TP[0]["Kind"] == "Topic" and TP[0]["Status"] == "Open" and TP[0]["Points at"] == "1.1 Technical Approach", TP)
N = tab(BOOK, "Notes")
check("the note and the question are rows: who, when, kind and status", len(N) == 2 and {n["ID"] for n in N} == {n1, q1}
      and next(n for n in N if n["ID"] == q1)["Kind"] == "Question" and next(n for n in N if n["ID"] == q1)["Status"] == "Open"
      and next(n for n in N if n["ID"] == n1)["Status"] is None and isinstance(N[0]["When"], datetime.datetime), N)
check("a tick with nothing changed does nothing", EB.tick(ws, LST, NAME, who="pat") is None)

# ------------------------------------------------------------------ adding in Excel: the fewest cells
edit(BOOK, add_row("Tasks", Title="Order the binders"))
r = tick(ws, LST, NAME)
rec = R.Record(ws.root)
new = next((t for t in rec.data["tasks"] if t["title"] == "Order the binders"), None)
check("a task typed with only a title comes in: Not started, in the current stage, added by who saved the workbook",
      new is not None and new["status"] == "Not started" and new["stage"] == rec.data["stage"] and new["by"] == "R. Diaz", new)
check("... the effort's timeline says so, with who last saved the workbook",
      any("tasks: 1 added" in e["text"] and "R. Diaz" in e["text"] for e in rec.events(limit=3)), [e["text"] for e in rec.events(limit=3)])
T = tab(BOOK, "Tasks")
check("... and the app fills its ID, stage and status in the workbook", any(t["Title"] == "Order the binders" and t["ID"] == new["id"]
      and t["Status"] == "Not started" and t["Stage"] == "Intake" for t in T), T)
check("... and nothing is left to do", settle(ws, LST, NAME) == 0)

def typed(wb):
    add_row("Meetings", Date=datetime.datetime(2026, 11, 9), Title="Pink team debrief")(wb)
    add_row("Topics", Meeting="Pink team debrief", Topic="Rework the risk table", Kind="Action", Owner="J. Garcia")(wb)
    add_row("Notes", Note="Printer needs toner before the red team.")(wb)
edit(BOOK, typed, by="Ana Ruiz")
r = tick(ws, LST, NAME)
rec = R.Record(ws.root)
pm = next((m for m in rec.data["meetings"] if m["title"] == "Pink team debrief"), None)
check("a meeting typed with a date and a title comes in", pm is not None and pm["date"] == "2026-11-09" and pm["by"] == "Ana Ruiz", pm)
check("... and is on the effort's calendar, as one made in the app is", pm is not None and any(e["id"] == pm["event"] and e["kind"] == "Meeting"
      and e["date"] == "2026-11-09" for e in rec.data["events"]))
check("a topic typed in the same save, naming the new meeting by its title, is that meeting's", pm is not None and len(pm["topics"]) == 1
      and pm["topics"][0]["text"] == "Rework the risk table" and pm["topics"][0]["kind"] == "Action" and pm["topics"][0]["status"] == "open", pm)
nn = next((n for n in rec.data["notes"] if n["text"].startswith("Printer")), None)
check("a note typed alone comes in: who is the person who saved the workbook, when is now",
      nn is not None and nn["who"] == "Ana Ruiz" and nn["at"][:10] == datetime.date.today().isoformat() and not nn["question"], nn)
check("... two ticks at most, then quiet", settle(ws, LST, NAME) <= 1 and EB.tick(ws, LST, NAME, who="pat") is None)
TP = tab(BOOK, "Topics")
check("the workbook now names the topic's meeting by date and title and holds its ID",
      any(t["Topic"] == "Rework the risk table" and t["Meeting"] == "2026-11-09 Pink team debrief" and t["ID"] for t in TP), TP)
C = tab(BOOK, "Calendar")
check("... and the Calendar tab has the meeting's date", any(c["What"] == "Pink team debrief" and c["Kind"] == "Meeting" for c in C), C)
N = tab(BOOK, "Notes")
check("... and the note's row has its ID, who and when", any(n["Note"].startswith("Printer") and n["ID"] == nn["id"] and n["Who"] == "Ana Ruiz"
      and isinstance(n["When"], datetime.datetime) for n in N), N)

# ------------------------------------------------------------------ changing in Excel
def changes(wb):
    set_cell("Tasks", "Title", "Order the binders", "Status", "done")(wb)
    set_cell("Topics", "Topic", "Confirm the page limit with contracts", "Status", "Considered")(wb)
    set_cell("Notes", "ID", q1, "Status", "Resolved")(wb)
    set_cell("Notes", "ID", q1, "Answer", "Yes, amendment 2.")(wb)
    set_cell("Meetings", "Title", "Kickoff", "Date", datetime.datetime(2026, 11, 3))(wb)
edit(BOOK, changes, by="Ana Ruiz")
tick(ws, LST, NAME)
rec = R.Record(ws.root)
t = rec.task(new["id"])
check("a status typed in Excel (any case) marks the task done, with when", t["status"] == "Done" and t["done"], t)
tp = MT.topic(rec, m1, tp1)
check("a topic marked Considered in Excel is considered, by who saved the workbook", tp["status"] == "considered" and tp["by"] == "Ana Ruiz" and tp["at"], tp)
q = next(n for n in rec.data["notes"] if n["id"] == q1)
check("a question marked Resolved with an answer is resolved", q["resolved"].endswith("Ana Ruiz") and q["answer"] == "Yes, amendment 2.", q)
m = MT.get(rec, m1)
check("a meeting's date changed in Excel moves the meeting and its calendar entry, and its topics stay with it",
      m["date"] == "2026-11-03" and len(m["topics"]) == 1 and next(e for e in rec.data["events"] if e["id"] == m["event"])["date"] == "2026-11-03", m)
settle(ws, LST, NAME)
check("... the Topics tab follows the meeting's new date", any(x["Meeting"] == "2026-11-03 Kickoff" for x in tab(BOOK, "Topics")), tab(BOOK, "Topics"))
check("... and the Calendar tab too", any(c["What"] == "Kickoff" and EC.parse_date(c["Date"]) == datetime.date(2026, 11, 3) for c in tab(BOOK, "Calendar")))

# ------------------------------------------------------------------ changing in the app
rec = R.Record(ws.root)
rec.update_task(t1, status="In progress", owner="Pat Lee")
MT.add_topic(rec, m1, "Send the outline to the authors", owner="J. Garcia")
MT.update_meeting(rec, m1, notes="Agenda\n- Outline\n- Themes\n- Schedule")
tick(ws, LST, NAME)
T = tab(BOOK, "Tasks")
check("a task changed in the app is changed in the workbook", next(x for x in T if x["ID"] == t1)["Status"] == "In progress"
      and next(x for x in T if x["ID"] == t1)["Owner"] == "Pat Lee", T)
check("a topic added in the app is a row", any(x["Topic"] == "Send the outline to the authors" for x in tab(BOOK, "Topics")))
check("meeting notes changed in the app are in the cell", next(x for x in tab(BOOK, "Meetings") if x["ID"] == m1)["Notes"].endswith("- Schedule"))

# ------------------------------------------------------------------ both changed, and a row taken out
rec = R.Record(ws.root)
rec.update_task(t1, owner="A. Chen")
edit(BOOK, lambda wb: (set_cell("Tasks", "ID", t1, "Owner", "B. Okafor")(wb), drop_row("Notes", "ID", n1)(wb)))
r = tick(ws, LST, NAME)
rec = R.Record(ws.root)
check("a row changed in both places keeps the workbook's values, and the app says so", rec.task(t1)["owner"] == "B. Okafor"
      and any("changed in both" in s.casefold() or "Tasks: Chase" in s for s in r.get("said", [])), r.get("said"))
import effortbookhold as EH                              # 4.187.2 (OV4): held until the proposal manager removes it
check("a row taken out of the workbook, untouched in the app, is held", any(n["id"] == n1 for n in rec.data["notes"])
      and [h["id"] for h in EH.held(rec)] == [n1], EH.held(rec))
EH.remove(rec, 0, EB.TABS)
check("... and goes when the proposal manager removes it", not any(n["id"] == n1 for n in R.Record(ws.root).data["notes"]))
settle(ws, LST, NAME)

# ------------------------------------------------------------------ rows with less than they need
def lacking(wb):
    add_row("Tasks", Owner="J. Garcia", Status="Done")(wb)                      # no title
    add_row("Tasks", Title="Book the room", Status="Someday")(wb)               # a status off the list
    add_row("Tasks", Title="Print the forms", **{"Due date": "soon"})(wb)       # a word for a date
    add_row("Meetings", Title="Gold team")(wb)                                  # no date
    add_row("Topics", Topic="Who signs the forms", Meeting="Standup")(wb)       # no such meeting
    add_row("Topics", Topic="An orphan")(wb)                                    # no meeting at all
    add_row("Notes", Who="Pat Lee")(wb)                                         # no note
before = json.dumps(R.Record(ws.root).data, sort_keys=True)
edit(BOOK, lacking)
r = tick(ws, LST, NAME)
ref = EB.refused(ws)
by_tab = {}
for x in ref:
    by_tab.setdefault(x["tab"], []).append(x["column"])
check("each row with less than it needs is listed with the column it lacks", sorted(by_tab.get("Tasks", [])) == ["Due date", "Status", "Title"]
      and by_tab.get("Meetings") == ["Date"] and by_tab.get("Topics") == ["Meeting", "Meeting"] and by_tab.get("Notes") == ["Note"], by_tab)
check("... with what the cell accepts", any(x["column"] == "Status" and "Not started, In progress or Done" in x["allowed"] for x in ref), ref)
check("... nothing is made of them", json.dumps(R.Record(ws.root).data, sort_keys=True) == before)
settle(ws, LST, NAME)
T = tab(BOOK, "Tasks")
check("... and each is kept in the workbook as it was typed", any(x["Title"] is None and x["Owner"] == "J. Garcia" for x in T)
      and any(x["Title"] == "Book the room" and x["Status"] == "Someday" for x in T) and any(x["Due date"] == "soon" for x in T)
      and any(x["Topic"] == "An orphan" for x in tab(BOOK, "Topics")) and any(x["Title"] == "Gold team" for x in tab(BOOK, "Meetings")), T)
edit(BOOK, lambda wb: (set_cell("Tasks", "Title", "Book the room", "Status", None)(wb), set_cell("Topics", "Topic", "An orphan", "Meeting", "kickoff")(wb)))
tick(ws, LST, NAME)
rec = R.Record(ws.root)
check("a row put right comes in", any(t["title"] == "Book the room" for t in rec.data["tasks"])
      and any(t["text"] == "An orphan" for t in MT.get(rec, m1)["topics"]), [t["title"] for t in rec.data["tasks"]])
check("... and leaves the list", len(EB.refused(ws)) == len(ref) - 2, EB.refused(ws))
settle(ws, LST, NAME)

# ------------------------------------------------------------------ a column of the person's own, long notes, odd text
long_notes = "\n".join(f"Line {i}: the team agreed the schedule holds." for i in range(400))
def own(wb):
    ws_ = wb["Tasks"]
    ws_.cell(1, ws_.max_column + 1).value = "Charge code"
    head = [c.value for c in ws_[1]]
    for r_ in ws_.iter_rows(min_row=2):
        if r_[0].value == t1:
            r_[head.index("Charge code")].value = "KES-114"
    set_cell("Meetings", "ID", m1, "Notes", long_notes)(wb)
    add_row("Tasks", Title="Reserve the print shop", **{"Charge code": "KES-200"})(wb)
edit(BOOK, own)
tick(ws, LST, NAME); settle(ws, LST, NAME)
rec = R.Record(ws.root)
rec.add_note("=SUM(A1:A3) is what the cost sheet uses", who="Pat Lee")
rec.update_task(t1, status="Done")
tick(ws, LST, NAME)
T = tab(BOOK, "Tasks")
check("a column of the person's own is kept through the app's writes", next(x for x in T if x["ID"] == t1).get("Charge code") == "KES-114"
      and next(x for x in T if x["ID"] == t1)["Status"] == "Done", T)
check("... and so is its cell on a row typed in the same save, before the row had an ID",
      next(x for x in T if x["Title"] == "Reserve the print shop").get("Charge code") == "KES-200", T)
rec = R.Record(ws.root)
rec.data["tasks"].append(dict(rec.task(t1), id="words1", title="Call the printer", due="next week")); rec.save()
tick(ws, LST, NAME); settle(ws, LST, NAME)
check("a task whose due date the app holds as words is a row with no date, is not listed as a cell in error, and keeps its words",
      any(x["Title"] == "Call the printer" and x["Due date"] is None for x in tab(BOOK, "Tasks")) and not any(x["tab"] == "Tasks" and x["name"] == "Call the printer" for x in EB.refused(ws))
      and R.Record(ws.root).task("words1")["due"] == "next week")
check("400 lines of meeting notes come in whole", MT.get(R.Record(ws.root), m1)["notes"] == long_notes)
wb = openpyxl.load_workbook(BOOK)
cellv = next(c for r_ in wb["Notes"].iter_rows(min_row=2) for c in r_ if isinstance(c.value, str) and c.value.startswith("=SUM"))
wb.close()
edit(BOOK, add_row("Tasks", Title="Touch the file"))
tick(ws, LST, NAME); settle(ws, LST, NAME)
check("a note that starts with an equals sign is words, never a formula, and stays whole", cellv.data_type == "s"
      and any(n["text"] == "=SUM(A1:A3) is what the cost sheet uses" for n in R.Record(ws.root).data["notes"]))
rec = R.Record(ws.root)
rec.add_note("Bell\x07 and a form feed\x0c in a pasted note", who="Pat Lee")
r = tick(ws, LST, NAME)
check("a note with characters a workbook cannot hold is still written", r.get("state") == "written" and settle(ws, LST, NAME) == 0, r)
check("... and the record keeps the note as it was", any("\x07" in n["text"] for n in R.Record(ws.root).data["notes"]))

# ------------------------------------------------------------------ a workbook and a base written before these tabs (4.177.0)
ws2, LST2, NAME2 = effort("older")
rec2 = R.Record(ws2.root)
ta = rec2.add_task("Draft the cover letter", owner="Pat Lee")
ma = MT.add_meeting(rec2, "Kickoff", "2026-11-02")
MT.add_topic(rec2, ma, "Pick the template")
rec2.add_note("Use the blue cover.")
BOOK2 = EB.book_path(LST2, NAME2)
st0 = EB.state_of(rec2)
EF.write(BOOK2, {k: st0[k] for k in ("facts", "order", "events")}, NAME2, [s["name"] for s in rec2.stages])   # as 4.177.0 wrote it
W.write_json(ws2.p(EB.BASE), {"format": 1, "facts": st0["facts"], "events": st0["events"]})
ws2.set(EB.KEY, {"stamp": EB._stamp(BOOK2), "sha": EB._sha(BOOK2)})
check("(a workbook of 4.177.0 has no Tasks tab)", "Tasks" not in openpyxl.load_workbook(BOOK2).sheetnames)
r = tick(ws2, LST2, NAME2)
rec2 = R.Record(ws2.root)
check("the first tick after the update removes nothing", len(rec2.data["tasks"]) == 1 and len(rec2.data["meetings"]) == 1
      and len(rec2.data["meetings"][0]["topics"]) == 1 and len(rec2.data["notes"]) == 1)
wb = openpyxl.load_workbook(BOOK2)
check("... and writes the four tabs, before Allowed values", wb.sheetnames == ["Read me", "Effort", "Calendar", "Tasks", "Meetings", "Topics", "Notes",
                                                                                "Acronyms", "Decisions"] + ER6 + ["Allowed values"], wb.sheetnames)
rm_rows = [str(r_[0] or "") for r_ in wb["Read me"].iter_rows(values_only=True)]
check("... and the Read me gains their lines once", sum(1 for x in rm_rows if x.startswith("Tasks tab:")) == 1, rm_rows)
wb.close()
check("... with the task, the meeting, the topic and the note in them", len(tab(BOOK2, "Tasks")) == 1 and len(tab(BOOK2, "Meetings")) == 1
      and len(tab(BOOK2, "Topics")) == 1 and len(tab(BOOK2, "Notes")) == 1)
R.Record(ws2.root).add_note("A second note.")
tick(ws2, LST2, NAME2)
rm_rows = [str(r_[0] or "") for r_ in openpyxl.load_workbook(BOOK2)["Read me"].iter_rows(values_only=True)]
check("... and a later write does not add them again", sum(1 for x in rm_rows if x.startswith("Tasks tab:")) == 1)

# a workbook another PC wrote, read here for the first time (no base): the rows of both are kept
ws3, LST3, NAME3 = effort("other")
rec3 = R.Record(ws3.root)
rec3.add_task("Ours alone")
BOOK3 = EB.book_path(LST3, NAME3)
os.makedirs(os.path.dirname(BOOK3), exist_ok=True)
__import__("shutil").copyfile(BOOK2, BOOK3)
tick(ws3, LST3, NAME3); settle(ws3, LST3, NAME3)
rec3 = R.Record(ws3.root)
check("a workbook read for the first time: its rows and the app's are both kept",
      {t["title"] for t in rec3.data["tasks"]} == {"Ours alone", "Draft the cover letter"} and len(rec3.data["meetings"]) == 1
      and {t["Title"] for t in tab(BOOK3, "Tasks")} == {"Ours alone", "Draft the cover letter"}, [t["title"] for t in rec3.data["tasks"]])

# a meeting taken out in Excel takes its topics with it; a topic row left behind is listed, not lost silently
edit(BOOK2, drop_row("Meetings", "Title", "Kickoff"))
tick(ws2, LST2, NAME2); settle(ws2, LST2, NAME2)
check("a meeting taken out of the workbook is held", [h["tab"] for h in EH.held(R.Record(ws2.root))] == ["Meetings"], EH.held(R.Record(ws2.root)))
EH.remove(R.Record(ws2.root), 0, EB.TABS)
settle(ws2, LST2, NAME2)
rec2 = R.Record(ws2.root)
check("a meeting taken out of the workbook goes once removed, with its calendar entry", rec2.data["meetings"] == [] and not any(e.get("kind") == "Meeting" for e in rec2.data["events"]))
check("... and its topic's row, which now names no meeting, is listed", any(x["tab"] == "Topics" and x["column"] == "Meeting" for x in EB.refused(ws2)), EB.refused(ws2))

# ------------------------------------------------------------------ the pieces
check("a When cell: a real date and time, text, a day alone; a word is refused",
      TB._when(datetime.datetime(2026, 12, 15, 13, 59, 59, 999000)) == ("2026-12-15T14:00", True) and TB._when("12/15/2026 2:00 PM") == ("2026-12-15T14:00", True)
      and TB._when("2026-12-15") == ("2026-12-15T00:00", True) and TB._when("") == ("", True) and TB._when("later") == (None, False))
import formats as FM
check("the workbook's format number is 3 (4.330.0, the Notes tab's three columns)",
      EB.FORMAT == FM.number("effort record workbook") == 3)
print(f"{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
