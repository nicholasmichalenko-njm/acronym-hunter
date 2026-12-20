"""4.183.0 (ER3, claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"): the effort's acronym
list is the Acronyms tab of the effort's workbook, the decisions made on one place are the Decisions tab, and each of
the customer's own lists is a tab whose name starts "Customer list". An older Effort List is carried over once and kept
as a dated copy; the effort keeps its name and its app data folder. Fictional data only."""
import datetime, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import acrflags as FL, effort as E, effortbook as EB, effortbookacr as BA, effortbookfile as EF, workspace as W

ER6 = ["Customer", "Customer people", "Effort Response Team", "Data calls", "Customer Q&A", "Deliverables", "Wall of Truth"]   # 4.187.0 (ER6): the Overview tabs come after Decisions
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def effort(tag, terms=(("TT&C", "Telemetry, Tracking and Command"), ("GCS", "Ground Control Station"))):
    d = os.path.join(tmp, tag); os.makedirs(d)
    lst = os.path.join(d, "Kestrel_Effort_List.xlsx")
    L = E.EffortList(lst, "Kestrel", client="Kestrel Systems Command", solicitation="KSC-27-R-0042")
    for t, dfn in terms:
        L.add_or_update(t, Definition=dfn, Type="Acronym")
    L.pending = True
    L.save()
    ws = W.Workspace(W.data_dir_for(lst), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
    return ws, lst, "Kestrel"


def edit(path, fn, by="R. Diaz"):
    wb = openpyxl.load_workbook(path)
    fn(wb)
    wb.properties.lastModifiedBy = by
    wb.save(path); wb.close()
    os.utime(path, (time.time() + edit.n, time.time() + edit.n)); edit.n += 2


edit.n = 2


def tab(path, name):
    wb = openpyxl.load_workbook(path)
    rs = [list(r) for r in wb[name].iter_rows(values_only=True)]
    wb.close()
    return [dict(zip(rs[0], r)) for r in rs[1:] if any(v not in (None, "") for v in r)]


def tick(ws, lst, name, **k):
    return EB.tick(ws, lst, name, who="pat", **k) or {}


def settle(ws, lst, name):
    n = 0
    while n < 6 and EB.tick(ws, lst, name, who="pat") is not None:
        n += 1
    return n


def add_row(sheet, **cells):
    def fn(wb):
        ws_ = wb[sheet]
        head = [c.value for c in ws_[1]]
        ws_.append([cells.get(h) for h in head])
    return fn


def set_cell(sheet, key, col, value, keycol="Term"):
    def fn(wb):
        ws_ = wb[sheet]
        head = [c.value for c in ws_[1]]
        for row in ws_.iter_rows(min_row=2):
            if row[head.index(keycol)].value == key:
                row[head.index(col)].value = value
    return fn


def drop_row(sheet, key, keycol="Term"):
    def fn(wb):
        ws_ = wb[sheet]
        head = [c.value for c in ws_[1]]
        for row in list(ws_.iter_rows(min_row=2)):
            if row[head.index(keycol)].value == key:
                ws_.delete_rows(row[0].row)
    return fn


def the_list(lst):
    return E.EffortList(lst).load()


# ------------------------------------------------------------------ the older Effort List is carried over once
check("the list's saved format is 5 (4.211.1, UO-B: Written out; was 4 from 4.183.0)", E.FORMAT == 5 and __import__("formats").number("effort acronym list") == 5)
ws, lst, name = effort("carry")
book = EB.book_path(lst, name)
check("before the effort is opened the Effort List is the workbook beside its folders", E.store(lst) == lst and os.path.isfile(lst))
r = tick(ws, lst, name)
kept = [f for f in os.listdir(ws.root) if f.startswith("Kestrel_Effort_List before ")]
check("opening the effort carries the list over: the app's copy is in the app data folder",
      os.path.isfile(os.path.join(ws.root, E.APP_COPY)) and E.store(lst) == os.path.join(ws.root, E.APP_COPY))
check("... the old workbook is no longer beside the effort's folders", not os.path.isfile(lst), os.listdir(os.path.dirname(lst)))
check("... and is kept under a dated name in the app data folder", len(kept) == 1 and datetime.date.today().isoformat() in kept[0], kept)
check("... the status line says so, with the copy's name", any("Acronyms tab" in s and kept[0] in s for s in r.get("said", [])), r.get("said"))
L = the_list(lst)
check("the list reads as it did, under the same name", list(L.order) == ["TT&C", "GCS"] and L.client == "Kestrel Systems Command"
      and L.rows["GCS"]["Definition"] == "Ground Control Station", L.order)
check("the list is present for the rest of the app", E.present(lst) and not E.open_in_excel(lst))
check("a second tick carries nothing over again and says nothing", settle(ws, lst, name) <= 1 and len([f for f in os.listdir(ws.root) if " before " in f]) == 1)
import effortrelink as RL, effortcheck as CK, effortsummary as SM, effortpkg as PK
check("the effort is still found from its folder, by the name its list had", RL.find_list(os.path.dirname(lst)) == lst, RL.find_list(os.path.dirname(lst)))
check("... and from that name", RL.find_list(lst) == lst and not RL.missing({"path": lst}))
check("Check this effort does not call the list missing", not [i for i in CK.check(ws, lst) if i["kind"].startswith("list_")], CK.check(ws, lst))
check("the Efforts page does not call the effort missing", SM.summary("Kestrel", {"path": lst})["missing"] is False)
items, _size = PK.plan(lst, ws.root)
arcs = [a for a, _p in items]
check("a backup package carries the list once, under the name it had",
      "list/Kestrel_Effort_List.xlsx" in arcs and not [a for a in arcs if a.endswith(E.APP_COPY)], arcs[:6])

man = PK.save(os.path.join(tmp, "Kestrel backup"), "Kestrel", lst, ws.root)
Lx = the_list(lst); Lx.add_or_update("LATER", Definition="added after the backup"); Lx.save()
PK.unpack(man["path"], os.path.dirname(lst), W.data_dir_for)
check("a backup package put back over the effort writes over the app's copy, and leaves no Effort List beside it",
      "LATER" not in the_list(lst).rows and list(the_list(lst).order) == ["TT&C", "GCS"] and not os.path.isfile(lst), os.listdir(os.path.dirname(lst)))

ws2, lst2, _ = effort("empty", terms=())
tick(ws2, lst2, name)
check("an Effort List with no term is carried over without a dated copy", os.path.isfile(E.app_copy(lst2)) and not os.path.isfile(lst2)
      and not [f for f in os.listdir(ws2.root) if " before " in f], os.listdir(ws2.root))

ws3, lst3, _ = effort("open")
lock = os.path.join(os.path.dirname(lst3), "~$strel_Effort_List.xlsx")
open(lock, "w").close()
r = tick(ws3, lst3, name)
check("an Effort List open in Excel is left where it is, and the status line asks to close it",
      os.path.isfile(lst3) and not os.path.isfile(E.app_copy(lst3)) and any("open in Excel" in s for s in r.get("said", [])), r.get("said"))
wb = openpyxl.load_workbook(EB.book_path(lst3, name)); names3 = wb.sheetnames; wb.close()
check("... the workbook is written without the Acronyms tab until then", "Acronyms" not in names3 and "Calendar" in names3, names3)
r = tick(ws3, lst3, name, force=True)
check("... and it is asked once", not any("open in Excel" in s for s in r.get("said", [])), r.get("said"))
os.remove(lock)
r = tick(ws3, lst3, name, force=True)
check("closed, it is carried over and its tab is written", os.path.isfile(E.app_copy(lst3)) and len(tab(EB.book_path(lst3, name), "Acronyms")) == 2,
      r.get("said"))

old = E.EffortList(lst, "Kestrel"); old_at = lst
import shutil
shutil.copy2(os.path.join(ws.root, kept[0]), lst)       # a PC on an older version saves an Effort List again
r = tick(ws, lst, name)
check("an Effort List written again by an older version is said once and not read",
      any("older Stationkeeper" in s for s in r.get("said", [])) and os.path.isfile(lst) and E.store(lst) != lst, r.get("said"))
r = tick(ws, lst, name, force=True)
check("... once", not any("older Stationkeeper" in s for s in r.get("said", [])))
os.remove(lst)

# ------------------------------------------------------------------ the Acronyms tab
rows = tab(book, "Acronyms")
check("the Acronyms tab has a row a term, A to Z", [x["Term"] for x in rows] == ["GCS", "TT&C"], rows)
check("... with the list's columns and no column for the effort, the customer or the solicitation",
      list(rows[0])[:7] == ["ID", "Term", "Definition", "Type", "Alt forms", "Status", "Notes"] and "Client" not in rows[0] and "Found in" in rows[0], list(rows[0]))
wb = openpyxl.load_workbook(book)
sh = wb["Acronyms"]
check("it is an Excel table with the ID column hidden", "EffortAcronyms" in sh.tables and sh.column_dimensions["A"].hidden)
check("Status offers In the list or Not a term", any("F2" in str(dv.sqref) for dv in sh.data_validations.dataValidation))
check("the tabs are in order, the acronym tabs before Allowed values",
      wb.sheetnames == ["Read me", "Effort", "Calendar", "Tasks", "Meetings", "Topics", "Notes", "Acronyms", "Decisions"] + ER6 + ["Allowed values"], wb.sheetnames)
readme = " ".join(str(r[0].value or "") for r in wb["Read me"].iter_rows(max_col=1))
check("the Read me says how to add a term, a decision and a customer's list",
      all(w in readme for w in ("Acronyms tab:", "Decisions tab:", "Customer list tabs:")))
wb.close()

edit(book, add_row("Acronyms", Term="SATCOM"))
r = tick(ws, lst, name)
L = the_list(lst)
check("a term typed under the table is in the list", "SATCOM" in L.rows and L.rows["SATCOM"]["Status"] == E.IN, r)
check("... the status line says it was read", any("acronyms: 1 added" in s for s in r.get("said", [])), r.get("said"))
check("... the list's history says where it came from and who saved the workbook",
      any(h[2] == "SATCOM" and "effort's workbook" in h[3] and "R. Diaz" in h[3] for h in L.history), L.history[-2:])
settle(ws, lst, name)
check("... and its row has its ID", any(x["Term"] == "SATCOM" and x["ID"] == "SATCOM" for x in tab(book, "Acronyms")))

edit(book, add_row("Acronyms", Term="TLM (Tlm)", Definition="Telemetry", Status="not a term"))
tick(ws, lst, name); settle(ws, lst, name)
L = the_list(lst)
check("a term typed with a form in brackets is the term with an alt form", "TLM" in L.rows and "Tlm" in L.rows["TLM"]["Alt forms"], L.rows.get("TLM"))
check("... its Status is read whatever its case", L.rows["TLM"]["Status"] == E.NOT)

edit(book, set_cell("Acronyms", "GCS", "Definition", "Ground Control Segment"))
tick(ws, lst, name)
L = the_list(lst)
check("a definition changed in the workbook is the list's definition", L.rows["GCS"]["Definition"] == "Ground Control Segment")
check("... the one before is not kept as another definition", L.rows["GCS"]["Other definitions"] == "", L.rows["GCS"]["Other definitions"])

L.add_or_update("EIRP", Definition="Effective Isotropic Radiated Power"); L.save()
tick(ws, lst, name)
check("a term added in the app is a row of the tab", any(x["Term"] == "EIRP" for x in tab(book, "Acronyms")))

edit(book, drop_row("Acronyms", "SATCOM"))
r = tick(ws, lst, name)
L = the_list(lst)
check("a row taken out of the tab leaves the list", "SATCOM" not in L.rows and any("removed" in s for s in r.get("said", [])), r.get("said"))
check("... and the history says it was done in the workbook", any(h[2] == "SATCOM" and "removed" in h[3] and "workbook" in h[3] for h in L.history))

edit(book, set_cell("Acronyms", "EIRP", "Term", "E.I.R.P."))
tick(ws, lst, name); settle(ws, lst, name)
L = the_list(lst)
check("a term renamed in the workbook is renamed in the list, with what it held",
      "EIRP" not in L.rows and L.rows.get("E.I.R.P.", {}).get("Definition") == "Effective Isotropic Radiated Power", list(L.rows))

L = the_list(lst); L.rows["GCS"]["Notes"] = "ask the customer"; L._hist("GCS", "note"); L.save()
edit(book, set_cell("Acronyms", "GCS", "Notes", "defined in the PWS"))
r = tick(ws, lst, name)
check("a row changed in both places keeps the workbook's cells, and it is said",
      the_list(lst).rows["GCS"]["Notes"] == "defined in the PWS" and any("Acronyms: GCS" in s for s in r.get("said", [])), r.get("said"))

edit(book, add_row("Acronyms", Definition="a meaning with no term"))
r = tick(ws, lst, name)
check("a row with no term is kept and listed with what it lacks",
      any(x["tab"] == "Acronyms" and x["column"] == "Term" for x in r.get("refused", [])), r.get("refused"))
settle(ws, lst, name)
check("... and stays in the workbook as typed", any(x.get("Definition") == "a meaning with no term" for x in tab(book, "Acronyms")))
edit(book, drop_row("Acronyms", "a meaning with no term", keycol="Definition")); settle(ws, lst, name)

L = the_list(lst); L.record_scan({"GCS": {"Kestrel PWS.docx"}}, ["Kestrel PWS.docx"]); L.save()
tick(ws, lst, name)
gcs = next(x for x in tab(book, "Acronyms") if x["Term"] == "GCS")
check("the app fills where a term was found", gcs["Found in"] == "Kestrel PWS.docx" and gcs["Scan status"] == "Found", gcs)
edit(book, set_cell("Acronyms", "GCS", "Found in", "typed over"))
tick(ws, lst, name)
check("... and a cell typed over there changes nothing in the list", the_list(lst).rows["GCS"]["Found in"] == "Kestrel PWS.docx")

# ------------------------------------------------------------------ the Decisions tab
f = FL.add(ws, "GCS", "Volume I.docx (section '3.2 Ground')", "Spelled out wrong", "Segment, not Station", words="the Ground Control Station (GCS)")
ex = ws.instance_excludes(); ex["TT&C"] = ["Kestrel PWS.docx, page 4"]; ws.save_instance_excludes(ex)
tick(ws, lst, name)
dec = tab(book, "Decisions")
check("a flag is a row of the Decisions tab", any(x["Term"] == "GCS" and x["Decision"] == "Spelled out wrong" and x["Note"] == "Segment, not Station"
                                                 and x["Section"] == "3.2 Ground" for x in dec), dec)
check("a place left out of the finds is a row too", any(x["Term"] == "TT&C" and x["Decision"] == BA.LEFT and x["Where"] == "Kestrel PWS.docx, page 4" for x in dec), dec)
edit(book, set_cell("Decisions", "GCS", "Note", "Segment, per the PWS"))
tick(ws, lst, name)
check("a flag's note changed in the workbook is the flag's note", FL.flags(ws)[0]["note"] == "Segment, per the PWS" and FL.flags(ws)[0]["id"] == f["id"])
edit(book, add_row("Decisions", Term="TLM", Note="written Tlm in the figures"))
tick(ws, lst, name); settle(ws, lst, name)
check("a term and a note typed there are a flag", any(x["term"] == "TLM" and x["note"] == "written Tlm in the figures" and x["kind"] == "Other" for x in FL.flags(ws)))
edit(book, add_row("Decisions", Term="GCS", Decision=BA.LEFT))
r = tick(ws, lst, name)
check("a place left out with no place is kept and listed", any(x["tab"] == "Decisions" and x["column"] == "Where" for x in r.get("refused", [])), r.get("refused"))
edit(book, lambda wb: (drop_row("Decisions", "TT&C")(wb), drop_row("Decisions", "TLM")(wb)))
tick(ws, lst, name)
check("a row taken out takes the decision with it: the place is found again, the flag is gone",
      "TT&C" not in ws.instance_excludes() and not [x for x in FL.flags(ws) if x["term"] == "TLM"], (ws.instance_excludes(), FL.flags(ws)))
check("... and the other flag stays", [x["term"] for x in FL.flags(ws)] == ["GCS"])

# ------------------------------------------------------------------ the customer's lists
ws.set("client_lists", [{"name": "Kestrel PWS acronyms.xlsx", "rows": [["GCS", "Ground Control Segment"], ["OCS", "Operational Control System"]], "added": "2026-12-12 09:00"}])
r = tick(ws, lst, name)
lists = ws.get("client_lists")
check("a customer's list added in the app gets a tab whose name starts Customer list", lists[0].get("tab") == "Customer list Kestrel PWS acronyms"[:31].rstrip(), lists)
ctab = lists[0]["tab"]
got = tab(book, ctab)
check("... with Term, Definition and Source", got == [{"Term": "GCS", "Definition": "Ground Control Segment", "Source": "Kestrel PWS acronyms.xlsx"},
                                                    {"Term": "OCS", "Definition": "Operational Control System", "Source": "Kestrel PWS acronyms.xlsx"}], got)
edit(book, lambda wb: (wb[ctab].append(["SCN", "Satellite Control Network", None]), setattr(wb[ctab]["E1"], "value", "our note")))
r = tick(ws, lst, name)
check("a term added on that tab is in the customer's list", ["SCN", "Satellite Control Network"] in ws.get("client_lists")[0]["rows"] and r.get("lists") is True, r)
check("... and it is said", any(ctab in s and "3 terms" in s for s in r.get("said", [])), r.get("said"))
L = the_list(lst); L.add_or_update("OCS", Definition="Operational Control System"); L.save()
tick(ws, lst, name); settle(ws, lst, name)
wb = openpyxl.load_workbook(book)
check("the app writes its own tabs again and leaves the customer's tab as it was", wb[ctab]["E1"].value == "our note" and wb[ctab].max_row == 4)
wb.close()

def new_tab(wb):
    sh_ = wb.create_sheet("Customer list CDRL")
    sh_.append(["Acronym", "Meaning"]); sh_.append(["CDRL", "Contract Data Requirements List"]); sh_.append(["DID", "Data Item Description"])
edit(book, new_tab)
r = tick(ws, lst, name)
lists = ws.get("client_lists")
check("a tab added in Excel whose name starts Customer list is a customer's list",
      len(lists) == 2 and lists[1]["name"] == "Customer list CDRL" and lists[1]["rows"] == [["CDRL", "Contract Data Requirements List"], ["DID", "Data Item Description"]], lists)
check("... read with its own headings", r.get("lists") is True and any("Customer list CDRL" in s for s in r.get("said", [])))

edit(book, lambda wb: wb.remove(wb["Customer list CDRL"]))
r = tick(ws, lst, name)
lists = ws.get("client_lists")
check("a customer's tab taken out in Excel is held: the list stays in use and it is said",
      len(lists) == 2 and lists[1].get("held") is True and any("taken out" in s for s in r.get("said", [])), r.get("said"))
r = tick(ws, lst, name, force=True)
check("... once", not any("taken out" in s for s in r.get("said", [])))
lists[1] = BA.put_back(ws, lists[1]); ws.set("client_lists", lists)
tick(ws, lst, name); settle(ws, lst, name)
check("Put its tab back writes the tab again", len(tab(book, "Customer list CDRL")) == 2 and not ws.get("client_lists")[1].get("held"))
gone = lists.pop(1); BA.removed(ws, gone); ws.set("client_lists", lists)
tick(ws, lst, name); settle(ws, lst, name)
wb = openpyxl.load_workbook(book); names = wb.sheetnames; wb.close()
check("a list removed in the app takes its tab out, and the list does not come back", "Customer list CDRL" not in names and len(ws.get("client_lists")) == 1, names)
check("tab names fit Excel and never repeat", BA.tab_name("A very long customer list name for the Kestrel PWS.xlsx", []) == "Customer list A very long custo"
      and BA.tab_name("PWS.xlsx", ["customer list pws"]) == "Customer list PWS 2" and BA.tab_name("", []) == "Customer list 1", BA.tab_name("PWS.xlsx", ["customer list pws"]))

# ------------------------------------------------------------------ a workbook and a base from before these tabs
ws4, lst4, _ = effort("older")
tick(ws4, lst4, name)
book4 = EB.book_path(lst4, name)

def older(wb):
    for n in ("Acronyms", "Decisions"):
        wb.remove(wb[n])
    rm = wb["Read me"]
    for row in list(rm.iter_rows(max_col=1)):
        if str(row[0].value or "").startswith(("Acronyms tab:", "Decisions tab:", "Customer list tabs:")):
            rm.delete_rows(row[0].row)
edit(book4, older)
base = W.read_json(ws4.p(EB.BASE), {})
for k in BA.KEYS:
    base.pop(k, None)
W.write_json(ws4.p(EB.BASE), base)
st = dict(ws4.get(EB.KEY)); st["readme"] = 2; ws4.set(EB.KEY, st)
tick(ws4, lst4, name); settle(ws4, lst4, name)
check("a workbook written before these tabs gains them and loses no term", [x["Term"] for x in tab(book4, "Acronyms")] == ["GCS", "TT&C"]
      and list(the_list(lst4).rows) == ["TT&C", "GCS"])
wb = openpyxl.load_workbook(book4)
lines = [str(r[0].value or "") for r in wb["Read me"].iter_rows(max_col=1)]
wb.close()
check("... and its Read me gains their lines once, after the Notes tab's", len([x for x in lines if x.startswith("Acronyms tab:")]) == 1
      and lines.index(next(x for x in lines if x.startswith("Acronyms tab:"))) == lines.index(next(x for x in lines if x.startswith("Notes tab:"))) + 1, lines)

# ------------------------------------------------------------------ the readable copy's file, and how long it takes
import folderplan as FP, readable as RD
check("the acronym file's name is a row in Settings > Folders and file names", FP.name_of("effort_acronyms", {"Effort": "Kestrel"}) == "Kestrel_Acronyms.csv")
parts = RD.build(effort=the_list(lst))
rc = os.path.join(tmp, "readable"); os.makedirs(rc); open(os.path.join(rc, "Acronyms.csv"), "w").close()
RD.write(rc, parts)
check("the readable copy writes Kestrel_Acronyms.csv and the older Acronyms.csv gives way",
      os.path.isfile(os.path.join(rc, "Kestrel_Acronyms.csv")) and not os.path.isfile(os.path.join(rc, "Acronyms.csv")), os.listdir(rc))

ws5, lst5, _ = effort("big", terms=[(f"T{i:04d}", f"Term number {i} of the Kestrel list") for i in range(2000)])
t0 = time.time(); tick(ws5, lst5, name); first = time.time() - t0
edit(EB.book_path(lst5, name), add_row("Acronyms", Term="ZULU", Definition="Coordinated Universal Time"))
t0 = time.time(); tick(ws5, lst5, name); change = time.time() - t0
print(f"2,000 terms: first write {first:.2f} s, a change read and written {change:.2f} s")
check("2,000 terms: carried over, written and a typed term read in a few seconds", "ZULU" in the_list(lst5).rows and first < 20 and change < 20, (first, change))

print(f"{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
