"""4.177.0 (ER1): the effort's own workbook as a file, <effort>_Effort_Record.xlsx, beside the effort's list
(claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"; Nicholas's answers of 2026-12-11:
"One effort workbook of its own", "Held for the proposal manager", "Two steps, calendar first").

The tabs the app reads and writes:
- Effort: one fact a row. Fact, Value (what people type), In effect (what the app uses; the app fills it), About.
  The due date, its time and zone, the current stage, each stage's planned dates and the proposal manager are held:
  a Value that differs from In effect waits for the proposal manager (effortbook). A row whose Fact the app does not
  know is the person's own: kept, never used.
- Calendar: a hidden ID, then the calendar file's ten columns (effortcal.COLUMNS). The due dates, reviews, meetings,
  orals and milestones. The proposal's due date and the stages' dates are facts on the Effort tab.
- Tasks, Meetings, Topics, Notes (4.182.0, ER2): one row a thing, each with a hidden ID (effortbooktabs).
- Customer, Customer people, Team, Data calls, Customer Q&A, Deliverables, Wall of Truth (4.187.0, ER6; effortbookov).
- Read me (what the workbook is and whose, its format) and Allowed values (the words and forms each column accepts).
A column or a tab of the person's own is kept. A cell the app cannot use is refused in Excel when typed, listed when
read (the same shape bookguard lists) and never changed: the next write leaves its row as it was typed.

scan() reads an open workbook; read() opens the file and scans it; write() writes the app's state into it.
openpyxl only. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, os, uuid

import effortcal as EC

FORMAT = 3                                           # formats.py "effort record workbook"
KIND = "Effort Record"
NAME = "{}_Effort_Record.xlsx"                     # effort-first, as the effort's list and matrix are named
README, EFFORT, CALENDAR, ALLOWED = "Read me", "Effort", "Calendar", "Allowed values"
KIND_LINE, OWNER_LINE, MADE_BY, FORMAT_LINE = "This workbook is", "It belongs to", "Made by", "Format"
OTHER_KINDS = tuple(k.casefold() for k in __import__("bookreadme").KINDS)   # a standards workbook is never taken as this one
EFFORT_COLS = ("Fact", "Value", "In effect", "About")
CAL_COLS = ("ID",) + tuple(EC.COLUMNS)
CAL_KINDS = tuple(EC.EVENT_KINDS)                    # Due, Questions due, Review, Meeting, Orals, Milestone, Other
LAST = 5000                                          # the row Excel's rules reach, as in the standards workbooks

DUE_DATE, DUE_TIME, ZONE = "Proposal due date", "Proposal due time", "Time zone"
STAGE, PM, OPP = "Current stage", "Proposal manager", "Opportunity number"
CUSTOMER, SOLICITATION = "Customer", "Solicitation number"
PLAN_START, PLAN_END = ": planned start", ": planned end"
SHOWN = (CUSTOMER, SOLICITATION)                     # kept in the effort's list; read back into it since 4.187.0 (ER6)

TEXT = (
    "Stationkeeper reads and writes this workbook. You can fill it in with Excel while the app is open.",
    "Effort tab: one fact a row. Type in Value. In effect is what the app is using; the app fills it.",
    "The due date, its time and time zone, the current stage, a stage's planned dates and the proposal manager wait "
    "for the proposal manager when they are typed here. Until they are accepted, In effect keeps the earlier value.",
    "Calendar tab: one row a date. Add, change and remove rows freely; the app reads them at once.",
    "To add a date: type in the first empty row under the Calendar table. Date and What are enough; the app fills the "
    "rest (a blank Kind reads as Other, and the hidden ID is the app's). You can also add it in the app: Calendar, Add a date.",
    "To add a fact of your own: type its name and value under the last row of the Effort table. The app keeps it and does not use it.",
    "A cell the app cannot use is left as you typed it and listed in the app with what it accepts.",
    "Free to change: the file's name; any row; the order of tabs and columns; colours and widths. You can add tabs, "
    "columns and facts of your own; they are kept and the app does not use them.",
    "Please do not change: the name of a tab; the first row of a tab (the column names); the hidden ID column.",
    "Close the workbook when you are done. While it is open in Excel the app cannot save to it; it keeps its change "
    "and saves it when the file is free.",
)
DAY = "a day such as 12/15/2026"
TIME = "a time such as 2:00 PM or 14:00"
WORDS = "a few words: what happens that day"
ABOUT = {
    DUE_DATE: "The day the proposal is due. Held for the proposal manager.",
    DUE_TIME: "The time it is due, such as 2:00 PM. Held for the proposal manager.",
    ZONE: "The time zone of the due time: ET, CT, MT, AZ, PT, AK, HI, UTC or UTC+01:00. Held for the proposal manager.",
    STAGE: "The stage the effort is in. Held for the proposal manager.",
    PM: "Who accepts a changed due date or stage. Held for the proposal manager.",
    OPP: "Your own number for the opportunity. The same value as A number on Effort Settings.",
    CUSTOMER: "Who the proposal is for. The same value as in the customer profile and on Effort Settings.",
    SOLICITATION: "The customer's number for the buy. The same value as in the customer profile and on Effort Settings.",
}
PLAN_ABOUT = "A planned date of this stage. Held for the proposal manager."


def book_path(effort_path, effort_name):
    """The effort's workbook: beside the effort's list."""
    return os.path.join(os.path.dirname(os.path.abspath(effort_path)), NAME.format(effort_name))


# ------------------------------------------------------------------ the facts
def kind(fact, stages=()):
    """What a fact's Value holds: "date", "time", "zone", "stage", "text" or "shown"; None for a fact of the person's own."""
    if fact == DUE_DATE:
        return "date"
    if fact == DUE_TIME:
        return "time"
    if fact == ZONE:
        return "zone"
    if fact == STAGE:
        return "stage"
    if fact in (PM, OPP):
        return "text"
    if fact in SHOWN:
        return "shown"
    for tail in (PLAN_START, PLAN_END):
        if fact.endswith(tail) and fact[:-len(tail)] in stages:
            return "date"
    return None


def held(fact):
    """A fact that waits for the proposal manager when it is typed in Excel."""
    return fact in (DUE_DATE, DUE_TIME, ZONE, STAGE, PM) or fact.endswith(PLAN_START) or fact.endswith(PLAN_END)


def accepts(fact, stages=()):
    """What a fact's Value accepts, in words ("" for anything)."""
    k = kind(fact, stages)
    if k == "date":
        return DAY
    if k == "time":
        return TIME
    if k == "stage":
        return _list(stages)
    return ""


def _list(words):
    words = [str(w) for w in words]
    if not words:
        return ""
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def _typed(v):
    if isinstance(v, datetime.datetime) and v.time() == datetime.time(0, 0):
        v = v.date()
    return " ".join(str(v).split())


def parse(k, v, stages=()):
    """A cell as the app holds it (text): (value, True), or (None, False) when it cannot be used. A blank cell is ""."""
    if k == "date":
        if _blank(v):
            return "", True
        d = EC.parse_date(v)
        return (d.isoformat(), True) if d else (None, False)
    if k == "time":
        t = EC.parse_time(v)
        return (t, True) if t is not None else (None, False)
    if k == "zone":
        return EC._zone(v), True
    if k == "stage":
        if _blank(v):
            return None, True                            # no stage named: nothing is said
        low = " ".join(str(v).split()).casefold()
        s = next((s for s in stages if s.casefold() == low), None)
        return (s, True) if s else (None, False)
    return EC._norm(v, 200), True


def cell(k, value):
    """The app's value as an Excel cell: a real date, a real time, or words."""
    if not value:
        return None
    if k == "date":
        try:
            return datetime.date.fromisoformat(value)
        except ValueError:
            return value
    if k == "time":
        try:
            return datetime.time(int(value[:2]), int(value[3:5]))
        except ValueError:
            return value
    return value


# ------------------------------------------------------------------ reading
def _sheet(wb, name, old=()):
    """The tab by its name, else by a name it had before (4.257.0: Team became Effort Response Team)."""
    for n in (name,) + tuple(old or ()):
        got = next((wb[s] for s in wb.sheetnames if s.strip().casefold() == n.casefold()), None)
        if got is not None:
            return got
    return None


def _rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)] if ws is not None else []


def _head(row):
    return [" ".join(str(h).split()) if h is not None else "" for h in row]


def _readme(rows):
    out = {}
    for r in rows:
        if r and isinstance(r[0], str):
            out[" ".join(r[0].replace(":", " ").split()).casefold()] = r[1] if len(r) > 1 else None
    return out


def tabs():
    """Every tab the app keeps a row at a time: effortbooktabs' four, the acronym tabs of 4.183.0 (ER3) and the
    Overview tabs of 4.187.0 (ER6)."""
    import effortbooktabs as T
    import effortbookacr as BA
    import effortbookov as OV
    return T.TABS + BA.TABS + OV.TABS


def scan(wb, stages=()):
    """An open workbook as the app reads it ("tabs": {key: what effortbooktabs.scan_tab gives} for the other tabs):
    {"kind", "format", "saved_by", "has_effort", "has_calendar", "has_allowed", "facts": {fact: {"value", "effect",
    "raw", "row", "own"}}, "own_facts": [row by column], "effort_own": [columns], "rows": [{"row", "id", "raw",
    "event" (None for a row the app cannot use)}], "cal_own": [columns], "kept_ids": {ids of rows it cannot use},
    "refused": [cell, as bookguard lists one]}."""
    import effortbooktabs as T
    out = {"kind": "", "format": None, "saved_by": "", "facts": {}, "own_facts": [], "effort_own": [], "rows": [],
           "cal_own": [], "kept_ids": set(), "refused": [], "has_allowed": _sheet(wb, ALLOWED) is not None, "tabs": {}}
    try:
        out["saved_by"] = " ".join(str(wb.properties.lastModifiedBy or "").split())
    except Exception:  # noqa: BLE001
        pass
    rm = _readme(_rows(_sheet(wb, README)))
    out["kind"] = " ".join(str(rm.get(KIND_LINE.casefold()) or "").split())
    out["format"] = rm.get(FORMAT_LINE.casefold())
    _scan_effort(_sheet(wb, EFFORT), out, stages)
    _scan_calendar(_sheet(wb, CALENDAR), out)
    ctx = T.context([(n, n) for n in stages], by=out["saved_by"])
    for tab in tabs():                                   # 4.182.0 (ER2): Tasks, Meetings, Topics, Notes; 4.183.0: Acronyms, Decisions
        got = out["tabs"][tab.key] = T.scan_tab(_sheet(wb, tab.name, getattr(tab, "old", ())), tab, ctx)
        out["refused"] += got.pop("refused")
    out["customer"] = __import__("effortbookacr").read_customer(wb)      # 4.183.0 (ER3): the customer's own lists
    return out


def _scan_effort(ws, out, stages):
    rows = _rows(ws)
    out["has_effort"] = bool(rows)
    if not rows:
        return
    head = _head(rows[0])
    low = [h.casefold() for h in head]
    at = {c: low.index(c.casefold()) if c.casefold() in low else None for c in EFFORT_COLS}
    if at["Fact"] is None:
        out["has_effort"] = False
        return
    own = [h for h in head if h and h.casefold() not in [c.casefold() for c in EFFORT_COLS]]
    out["effort_own"] = own

    def get(r, i):
        return r[i] if i is not None and i < len(r) else None

    for n, r in enumerate(rows[1:], 2):
        fact = " ".join(str(get(r, at["Fact"]) or "").split())
        if not fact:
            continue
        extra = {h: get(r, head.index(h)) for h in own}
        k = kind(fact, stages)
        if k is None or fact in out["facts"]:            # a fact of the person's own (or one named twice): kept as it is
            out["own_facts"].append(dict({"Fact": fact, "Value": get(r, at["Value"]), "In effect": get(r, at["In effect"]),
                                          "About": get(r, at["About"])}, **extra))
            continue
        raw = get(r, at["Value"])
        value, ok = parse(k, raw, stages)
        if k == "shown":
            value, ok = EC._norm(raw, 200), True
        effect = None
        if at["In effect"] is not None:
            effect, eok = parse(k, get(r, at["In effect"]), stages)
            effect = effect if eok else None
        out["facts"][fact] = {"value": value, "effect": effect, "raw": raw, "row": n, "own": extra, "ok": ok}
        if not ok:
            out["refused"].append({"tab": EFFORT, "row": n, "column": "Value", "typed": _typed(raw), "raw": _typed(raw),
                                   "allowed": accepts(fact, stages), "name": fact})


def _scan_calendar(ws, out):
    rows = _rows(ws)
    start = next((i for i, r in enumerate(rows[:6]) if {"date", "kind", "what"} & {h.casefold() for h in _head(r)}
                  and len([h for h in _head(r) if h]) >= 2), None)
    out["has_calendar"] = start is not None
    if start is None:
        return
    head = _head(rows[start])
    names = []
    for h in head:
        low = h.casefold()
        names.append("ID" if low == "id" else EC._HEAD.get(low, h))
    seen = set()
    for i, h in enumerate(names):                        # a column named twice: the first one counts
        if h in seen and h in CAL_COLS:
            names[i] = ""
        seen.add(h)
    out["cal_own"] = [h for h in names if h and h not in CAL_COLS]
    kinds = _list(CAL_KINDS) + ". The proposal's due date and the stages' dates are on the Effort tab; a task is a row on the Tasks tab"
    for n, r in enumerate(rows[start + 1:], start + 2):
        raw = {h: v for h, v in zip(names, r) if h}
        if all(_blank(v) for h, v in raw.items() if h != "ID"):
            continue
        rid = " ".join(str(raw.get("ID") or "").split())
        bad = []
        k = EC.kind_of(raw.get("Kind"), raw.get("What"))
        if _blank(raw.get("Kind")):                      # no Kind typed: what the wording says, else Other
            k = k if k in CAL_KINDS and (k != "Meeting" or "meeting" in str(raw.get("What") or "").casefold()) else "Other"
        elif k not in CAL_KINDS:
            bad.append(("Kind", raw.get("Kind"), kinds))
        d = EC.parse_date(raw.get("Date"))
        if d is None:
            bad.append(("Date", raw.get("Date"), DAY))
        st, en = EC.parse_time(raw.get("Start time")), EC.parse_time(raw.get("End time"))
        if st is None:
            bad.append(("Start time", raw.get("Start time"), TIME))
        if en is None:
            bad.append(("End time", raw.get("End time"), TIME))
        if _blank(raw.get("What")) and _blank(raw.get("Kind")):
            bad.append(("What", None, WORDS))            # a day and nothing else: kept and listed, never made up
        ev = None
        if bad:
            name = EC._norm(raw.get("What"), 80)
            for col, v, allowed in bad:
                out["refused"].append({"tab": CALENDAR, "row": n, "column": col, "typed": "" if _blank(v) else _typed(v),
                                       "raw": "" if _blank(v) else _typed(v), "allowed": allowed, "name": name})
            if rid:
                out["kept_ids"].add(rid)
        else:
            ev = {"id": rid, "kind": k, "date": d.isoformat(), "start": st, "end": en, "zone": EC._zone(raw.get("Time zone")),
                  "title": EC._norm(raw.get("What"), 200) or k, "owner": EC._norm(raw.get("Owner"), 80),
                  "stage": EC._norm(raw.get("Stage"), 80), "location": EC._norm(raw.get("Location"), 200),
                  "details": EC._norm(raw.get("Details"), 2000)}
        out["rows"].append({"row": n, "id": rid, "raw": raw, "event": ev})


def read(path, stages=()):
    """The workbook at path as scan() gives it, with "problems": [text] (a workbook that cannot be opened, or one that
    says it is a standards workbook; nothing of such a one is used)."""
    import openpyxl
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as e:  # noqa: BLE001
        return {"problems": [f"The workbook could not be opened ({type(e).__name__})."], "refused": [], "facts": {}, "rows": []}
    try:
        out = scan(wb, stages)
    except Exception as e:  # noqa: BLE001
        return {"problems": [f"The workbook could not be read ({type(e).__name__})."], "refused": [], "facts": {}, "rows": []}
    finally:
        wb.close()
    out["problems"] = []
    if out["kind"].casefold() in OTHER_KINDS:
        out["problems"].append(f"Its Read me tab says it is {out['kind']}, not the effort's record.")
    try:
        if out["format"] is not None and int(out["format"]) > FORMAT:
            out["problems"].append("It was written by a newer Stationkeeper. Update this PC to read it.")
    except (TypeError, ValueError):
        pass
    return out


# ------------------------------------------------------------------ writing
def _fresh(wb, name, index=None, was=()):
    """The app's own tab, written new in the place it had (under its old name too: was)."""
    old = _sheet(wb, name, was)
    if old is not None:
        i = wb.sheetnames.index(old.title)
        wb.remove(old)
        return wb.create_sheet(name, i)
    return wb.create_sheet(name) if index is None else wb.create_sheet(name, index)


def _write_readme(wb, owner, made_by, more=False):
    from openpyxl.styles import Font
    import effortbooktabs as T
    import effortbookacr as BA
    import effortbookov as OV
    ws = _sheet(wb, README)
    if ws is not None and more:                          # a Read me written before the tabs of 4.182.0: their lines, once
        have = " ".join(str(r[0].value or "") for r in ws.iter_rows(max_col=1))
        at = next((r[0].row for r in ws.iter_rows(max_col=1) if str(r[0].value or "").startswith("Calendar tab:")), None)
        if at is not None and T.README[0][:10] not in have:
            ws.insert_rows(at + 2, len(T.README))
            for i, line in enumerate(T.README):
                ws.cell(at + 2 + i, 1).value = line
        at = next((r[0].row for r in ws.iter_rows(max_col=1) if str(r[0].value or "").startswith("Notes tab:")), None)
        if at is not None and BA.README[0][:13] not in have:           # and before those of 4.183.0 (ER3)
            ws.insert_rows(at + 1, len(BA.README))
            for i, line in enumerate(BA.README):
                ws.cell(at + 1 + i, 1).value = line
        have = " ".join(str(r[0].value or "") for r in ws.iter_rows(max_col=1))
        at = next((r[0].row for r in ws.iter_rows(max_col=1) if str(r[0].value or "").startswith(BA.README[-1][:19])), None)
        if at is not None and OV.README[0][:13] not in have:           # and before those of 4.187.0 (ER6)
            ws.insert_rows(at + 1, len(OV.README))
            for i, line in enumerate(OV.README):
                ws.cell(at + 1 + i, 1).value = line
        for r in ws.iter_rows(max_col=1):                # 4.187.2 (OV4): a row deleted is held, no longer taken out
            if str(r[0].value or "").startswith("A row taken out of these tabs"):
                r[0].value = OV.README[-1]
    if ws is None:
        ws = wb.create_sheet(README, 0)
        ws["A1"], ws["B1"] = KIND_LINE, KIND
        ws["A2"], ws["B2"] = OWNER_LINE, owner or ""
        ws["B2"].number_format = "@"
        ws["A1"].font = ws["A2"].font = Font(bold=True)
        for i, line in enumerate(TEXT[:5] + T.README + BA.README + OV.README + TEXT[5:]):
            ws.cell(4 + i, 1).value = line
        ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 18, 40
    found = {}
    for row in ws.iter_rows():
        n = " ".join(str(row[0].value or "").replace(":", " ").split()).casefold() if row else ""
        if n in (MADE_BY.casefold(), FORMAT_LINE.casefold(), KIND_LINE.casefold()):
            found[n] = row[0].row
    if KIND_LINE.casefold() not in found:                # a Read me of the person's own: it says what it is, below
        r = ws.max_row + 2
        ws.cell(r, 1).value, ws.cell(r, 2).value = KIND_LINE, KIND
    nxt = ws.max_row + (2 if MADE_BY.casefold() not in found and FORMAT_LINE.casefold() not in found else 1)
    for words, value in ((MADE_BY, made_by), (FORMAT_LINE, FORMAT)):
        r = found.get(words.casefold())
        if r is None:
            r, nxt = nxt, nxt + 1
        ws.cell(r, 1).value, ws.cell(r, 2).value = words, value
    return ws


def _rule(ws, where, kind_, title, says, src=None, strict=True):
    from openpyxl.worksheet.datavalidation import DataValidation
    if kind_ == "list":
        dv = DataValidation(type="list", formula1=src, allow_blank=True)
    elif kind_ == "date":
        dv = DataValidation(type="date", operator="between", formula1="36526", formula2="73050", allow_blank=True)
    else:
        dv = DataValidation(type="time", operator="between", formula1="0", formula2="0.999988426", allow_blank=True)
    dv.errorStyle, dv.showErrorMessage = "stop", bool(strict)
    dv.errorTitle, dv.error = str(title)[:32], (f"{title} accepts {says}. Or leave the cell blank.")[:255]
    ws.add_data_validation(dv)
    dv.add(where)


def _dress(ws, header, wrap=()):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DCE6F1")
    for i, h in enumerate(header, 1):
        ws.column_dimensions[get_column_letter(i)].width = 60 if h in wrap else max(12, min(40, len(str(h)) + 6))
    for h in wrap:
        if h in header:
            for c in ws[get_column_letter(header.index(h) + 1)][1:]:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"


def _table(ws, name, header):
    """The tab as an Excel table, so a row typed under the last one joins it (his rule of 2026-12-11 12:03 MT). Left
    out when a column of the person's own repeats a name: Excel does not open a table with two columns of one name."""
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo
    names = [str(h or "").strip().casefold() for h in header]
    if "" in names or len(set(names)) != len(names):
        return None
    t = Table(displayName=name, ref=f"A1:{get_column_letter(len(header))}{max(2, ws.max_row)}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True, showColumnStripes=False)
    ws.add_table(t)
    return t


def _formats(ws, first_col, last_col):
    for row in ws.iter_rows(min_row=2, min_col=first_col, max_col=last_col):
        for c in row:
            if isinstance(c.value, datetime.datetime):
                continue
            if isinstance(c.value, datetime.date):
                c.number_format = "m/d/yyyy"
            elif isinstance(c.value, datetime.time):
                c.number_format = "h:mm AM/PM"
            elif isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"                        # words, never a formula


def _locked(path):
    """True when another program (Excel) holds the workbook open for writing."""
    try:
        with open(path, "r+b"):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


def write(path, state, owner, stages=(), typed=(), made_by="Stationkeeper", replace=os.replace, readme_more=False,
          customer=None):
    """Write the app's state into the workbook at path (to a temporary file, then in place). state: {"facts": {fact:
    value}, "order": [fact], "events": [entry]}. typed: the facts waiting for the proposal manager, whose Value cells
    stay as they were typed. A tab, a column and a fact of the person's own are kept; a row the app could not use is
    left as it was typed. customer: {"write": [a customer's list whose tab is written once], "drop": [tab names taken
    out]}. Raises PermissionError when Excel has the workbook open. Returns the ids now in the workbook."""
    import openpyxl
    from openpyxl.utils import get_column_letter, quote_sheetname
    import diag
    wb = None
    if os.path.isfile(path):
        if _locked(path):                                # Excel has it open: say so before the work of writing it
            raise PermissionError(path)
        try:
            wb = openpyxl.load_workbook(path)
        except Exception:  # noqa: BLE001  the caller reads first and never writes over one it could not read
            diag.swallowed()
            raise
    if wb is None:
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
    import effortbooktabs as T
    old = scan(wb, stages)
    _write_readme(wb, owner, made_by, more=readme_more)

    # ---- Effort
    ws = _fresh(wb, EFFORT)
    header = list(EFFORT_COLS) + list(old["effort_own"])
    ws.append(header)
    stage_rows = []
    for fact in state["order"]:
        k = kind(fact, stages)
        truth = state["facts"].get(fact, "")
        o = old["facts"].get(fact)
        if k == "shown":
            value = effect = truth or None
        else:
            effect = cell(k, truth)
            value = o["raw"] if o is not None and (fact in typed or not o["ok"]) else effect
        about = ABOUT.get(fact, PLAN_ABOUT)
        ws.append([fact, value, effect, about] + [(o or {}).get("own", {}).get(h) for h in old["effort_own"]])
        n = ws.max_row
        if k == "date":
            _rule(ws, f"B{n}", "date", fact, DAY)
        elif k == "time":
            _rule(ws, f"B{n}", "time", fact, TIME)
        elif k == "stage":
            stage_rows.append(n)
    for r in old["own_facts"]:
        ws.append([r.get(h) for h in header])
    _dress(ws, header, wrap=("About",))
    _formats(ws, 2, 3)
    _table(ws, "EffortFacts", header)

    # ---- Calendar
    ws_c = _fresh(wb, CALENDAR)
    header = list(CAL_COLS) + list(old["cal_own"])
    ws_c.append(header)
    by_id, loose = {}, []
    for r in old["rows"]:
        if r["event"] is None:
            continue
        if r["id"] and r["id"] not in by_id:
            by_id[r["id"]] = r
        else:
            loose.append(r)
    ids = []
    for e in sorted(state["events"], key=lambda e: (e["date"], e.get("start") or "99", e.get("title") or "")):
        if e["id"] in old["kept_ids"]:
            continue                                     # its row could not be used: left as typed, below
        o = by_id.get(e["id"])
        if o is None:
            o = next((r for r in loose if EC._ekey(r["event"]["kind"], r["event"]["date"], r["event"]["title"])
                      == EC._ekey(e["kind"], e["date"], e["title"])), None)
            if o is not None:
                loose.remove(o)
        ws_c.append([e["id"], cell("date", e["date"]), cell("time", e.get("start")), cell("time", e.get("end")),
                     e.get("zone") or None, e["kind"], e.get("title") or None, e.get("owner") or None, e.get("stage") or None,
                     e.get("location") or None, e.get("details") or None]
                    + [(o or {"raw": {}})["raw"].get(h) for h in old["cal_own"]])
        ids.append(e["id"])
    for r in old["rows"]:
        if r["event"] is None:
            ws_c.append([r["raw"].get(h) for h in header])
    _dress(ws_c, header, wrap=("Details",))
    _formats(ws_c, 2, 4)
    ws_c.column_dimensions["A"].hidden = True
    _table(ws_c, "EffortCalendar", header)

    # ---- Tasks, Meetings, Topics, Notes (4.182.0, ER2): written when the app holds them, before Allowed values
    ctx = T.context([(n, n) for n in stages], state.get("meetings") or ())
    sheets, more = {}, []
    if state.get("topics") is not None:                  # a topic row whose meeting cannot be told stays as it was typed
        got = old["tabs"]["topics"]
        for r, _typed_ in T.place_topics(got["rows"], state.get("meetings") or (), {x["id"]: x["meeting"] for x in state["topics"]}):
            if r["id"]:
                got["kept_ids"].add(r["id"])
    ctx["acr"] = state.get("acr")                        # 4.183.0 (ER3): the list, for the columns the app fills
    for tab in tabs():
        if state.get(tab.key) is None:
            continue
        at = _sheet(wb, ALLOWED)
        sheets[tab.key] = T.write_tab(wb, tab, state[tab.key], old["tabs"][tab.key], ctx,
                                      wb.sheetnames.index(at.title) if at is not None else None)
        more += [(tab,) + r for r in tab.rules(ctx)]
    import effortbookacr as BA
    for name in (customer or {}).get("drop") or ():       # a customer's list removed in the app: its tab goes
        gone = _sheet(wb, name)
        if gone is not None and BA.is_customer(gone.title):
            wb.remove(gone)
    for lst in (customer or {}).get("write") or ():       # a customer's list added in the app: its tab, once
        if _sheet(wb, lst["tab"]) is None:
            at = _sheet(wb, ALLOWED)
            BA.write_customer(wb, lst, wb.sheetnames.index(at.title) if at is not None else None)

    # ---- Allowed values: the words and forms, on one tab the drop-downs read
    ws_a = _fresh(wb, ALLOWED)
    kinds_says = _list(CAL_KINDS)
    table = [(CALENDAR, "Date", DAY), (CALENDAR, "Start time", TIME), (CALENDAR, "End time", TIME),
             (CALENDAR, "Kind", kinds_says) + CAL_KINDS,
             (EFFORT, DUE_DATE, DAY), (EFFORT, DUE_TIME, TIME), (EFFORT, STAGE, _list(stages)) + tuple(stages),
             (EFFORT, "A stage's planned start or end", DAY)]
    table += [(tab.name, col, says) + tuple(ws_ or ()) for tab, col, _k, says, ws_, _s in more]
    width = max(len(r) for r in table)
    ws_a.append(["Tab", "Column", "What it accepts"] + [f"Word {i}" for i in range(1, width - 2)])
    refs = {}
    for n, r in enumerate(table, 2):
        ws_a.append(list(r))
        if len(r) > 3:
            refs[(r[0], r[1])] = f"{quote_sheetname(ALLOWED)}!$D${n}:${get_column_letter(len(r))}${n}"
    ws_a.append([])
    ws_a.append(["The app writes this tab each time it saves the workbook; the drop-downs on the other tabs read it. "
                 "A change made here is written over."])
    _dress(ws_a, ["Tab", "Column", "What it accepts"])
    ws_a.column_dimensions["B"].width, ws_a.column_dimensions["C"].width = 34, 44
    _rule(ws_c, f"B2:B{LAST}", "date", "Date", DAY)
    _rule(ws_c, f"C2:C{LAST}", "time", "Start time", TIME)
    _rule(ws_c, f"D2:D{LAST}", "time", "End time", TIME)
    _rule(ws_c, f"F2:F{LAST}", "list", "Kind", kinds_says + ". The proposal's due date is on the Effort tab",
          refs[(CALENDAR, "Kind")])
    if stages:
        for n in stage_rows:
            _rule(ws, f"B{n}", "list", STAGE, _list(stages), refs[(EFFORT, STAGE)])
    for tab, col, k, says, _w, strict in more:
        c = get_column_letter(tab.cols.index(col) + 2)
        _rule(sheets[tab.key], f"{c}2:{c}{LAST}", k, col, says, refs.get((tab.name, col)), strict)

    order = [s for s in (README, EFFORT, CALENDAR) + tuple(t.name for t in tabs()) if _sheet(wb, s) is not None]   # after _fresh: new names
    order += [s.title for s in wb.worksheets if BA.is_customer(s.title)]
    if not os.path.isfile(path):                         # a new workbook: Read me, Effort, Calendar, the four tabs, Allowed values
        wb._sheets = [_sheet(wb, s) for s in order] + [s for s in wb._sheets if s.title not in order]
    wb.active = 0
    try:
        wb.properties.lastModifiedBy = made_by
    except Exception:  # noqa: BLE001
        pass
    tmp = path + ".tmp.xlsx"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wb.save(tmp)
    wb.close()
    try:
        replace(tmp, path)
    except PermissionError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return ids


def new_id():
    return uuid.uuid4().hex[:10]
