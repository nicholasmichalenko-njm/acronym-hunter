"""My work, across efforts (3.1.0): for one person, everything assigned to them in every effort on this PC: the sections
they lead or write (with page budgets), the compliance requirements they answer (and those a customer version changed),
their tasks, the team's questions for them, the customer questions, deliverables and graphic needs they own, each with
its due date, soonest first. Read only: it never changes an effort. Rules only."""
import datetime, os
import setupdoc as SD
from counted import s as _pl
from saydate import day as say_day

KIND_WORDS = {"task": "Task", "question": "Question for you", "custqa": "Customer question", "deliverable": "Deliverable",
              "graphic": "Graphic need", "section": "Section", "requirements": "Requirements", "stage": "Stage",
              "topic": "Meeting topic", "datacall": "Data call", "draft": "Draft status", "direction": "New direction", "job": "Job"}


def _is(person, names):
    p = (person or "").casefold()
    return bool(p) and any(n.casefold() == p for n in SD.split_names(names or ""))


def _when(text):
    import effortrec as R
    w = R.parse_when(text or "", end_of_day=True)
    return w


def for_effort(name, info, person, load_matrix=True):
    """One effort's work for person: {"effort", "due", "stage", "sections", "reqs", "awaiting", "items"}; None when the
    effort cannot be read. items: [{"kind", "text", "due" (iso), "id", "where"}]."""
    import workspace as W
    import effortrec as R
    path = (info or {}).get("path", "")
    if not path:
        return None
    root = W.data_dir_for(path)
    if not os.path.isdir(root):
        return None
    try:
        rec = R.Record(root)
    except Exception:
        return None
    out = {"effort": name, "due": rec.data.get("due", ""), "stage": (rec.stage() or {}).get("name", ""), "sections": [],
           "reqs": 0, "awaiting": 0, "items": []}
    items = out["items"]
    for t in rec.data.get("tasks", []):
        if _is(person, t.get("owner")) and t.get("status") != "Done":
            items.append({"kind": "task", "text": t["title"], "due": t.get("due", ""), "id": t["id"], "where": t.get("status", "")})
    for n in rec.data.get("notes", []):
        if n.get("question") and not n.get("resolved") and _is(person, n.get("assignee")):
            items.append({"kind": "question", "text": n.get("text", ""), "due": "", "id": n["id"], "where": n.get("who", "")})
    try:                                                  # 3.20.0: meeting topics they own, still open
        import meetings as MT
        for m, t in MT.topics(rec, open_only=True):
            if _is(person, t.get("owner")):
                items.append({"kind": "topic", "text": t["text"], "due": "", "id": t["id"],
                              "where": f"{m['title']} ({m['date']})" + (f", {t['target']}" if t.get("target") else "")})
    except Exception:
        pass
    try:                                                  # 3.46.0: data calls they owe, still open
        import datacalls as DC
        for c in DC.items(rec):
            if _is(person, c.get("owner")) and c.get("status") in ("Draft", "Sent"):
                items.append({"kind": "datacall", "text": f"{DC.code_of(c)}: {c.get('question', '')}", "due": c.get("due", ""),
                              "id": c.get("id", ""), "where": " ".join(x for x in (c.get("status", ""), c.get("section", "")) if x)})
    except Exception:
        pass
    try:
        import custqa as Q
        for q in Q.items(rec):
            if _is(person, q.get("owner")) and q.get("to_review"):     # 4.321.0 (QA-2, call d): the owner can review that one
                items.append({"kind": "custqa", "text": "Review the answer: " + (q.get("question", "") or q.get("quote", "")), "due": "", "id": q.get("id", ""),
                              "where": q.get("answer_doc", "")})
            elif _is(person, q.get("owner")) and q.get("status") in ("Draft", "Approved"):
                items.append({"kind": "custqa", "text": q.get("question", "") or q.get("quote", ""), "due": "", "id": q.get("id", ""),
                              "where": f"{q.get('status', '')}, {q.get('doc', '')}".strip(", ")})
    except Exception:
        pass
    try:
        import deliverables as DL
        for d in DL.items(rec):
            if _is(person, d.get("owner")) and d.get("status") not in ("Final", "Submitted"):
                items.append({"kind": "deliverable", "text": d.get("name", ""), "due": d.get("due", ""), "id": d.get("id", ""),
                              "where": d.get("status", "") + (f", limit {d['limit']}" if d.get("limit") else "")})
    except Exception:
        pass
    try:
        import graphics as GX
        for g in GX.items(rec):
            if _is(person, g.get("owner")) and g.get("status") != "Done":
                items.append({"kind": "graphic", "text": g.get("concept", ""), "due": "", "id": g["id"],
                              "where": " ".join(x for x in (g.get("status", ""), g.get("section", "")) if x)})
    except Exception:
        pass
    M = None
    if load_matrix:
        mp = W.read_json(os.path.join(root, "settings.json"), {}).get("compliance_path") or ""
        if mp and os.path.isfile(mp):
            try:
                import compliance as C
                M = C.Matrix(mp).load()
            except Exception:
                M = None
    try:                                                  # 4.314.0 (BD-D): jobs of the effort given to them by name
        import jobpeople as JP
        for key, text, state in JP.named(W.Workspace(root, name), path, person, M):
            items.append({"kind": "job", "text": text, "due": "", "id": key, "where": state})
    except Exception:
        pass
    if M is not None:
        try:
            import pagebudget as PB
            try:                                      # 3.46.0: each section's status from the newest Draft Status read
                import setupread as SRD
                drafts = SRD.section_status(rec)
            except Exception:
                drafts = {}
            for lab in SD.sections_of(M, person):
                p = SD.section_people(M, lab)
                dr = drafts.get(lab) or {}
                out["sections"].append({"label": lab, "role": "lead" if p.get("lead") == person else "writer",
                                        "pages": PB.pages(M, lab), "draft": dr.get("status", "")})
                if dr.get("status") in ("Not started", "Over budget", "Heading not found") or dr.get("removed"):
                    bits = [dr["status"]] + ([f"{dr['removed']} requirement{_pl(dr['removed'])} removed"] if dr.get("removed") else [])
                    items.append({"kind": "draft", "text": f"{lab}: " + ", ".join(bits), "due": "", "id": lab,
                                  "where": f"read {say_day(str(dr.get('when', '')))}"})
            import qachanges as QC                    # 4.322.0 (QA-3): their sections' requirements an answer changed
            new = {}
            for e in QC.marks(rec):
                new.setdefault(e["place"].get("id"), []).append(e["text"])
            for it in (M.items if new else ()):
                lab = next((s_ for s_ in SD.item_sections(M, it) if s_ in {x["label"] for x in out["sections"]}), "") if it.get("id") in new else ""
                if lab:
                    items.append({"kind": "direction", "text": f"{lab}: " + "; ".join(new[it["id"]]), "due": "", "id": it["id"], "where": QC.FLAG})
            mine = [it for it in M.items if it.get("decision") == "Keep" and _is(person, SD.owner_of(M, it))]
            out["reqs"] = len(mine)
            try:
                import changereview as CR
                wait = set(CR.Review(root).load().awaiting())
                out["awaiting"] = sum(1 for it in mine if it["id"] in wait)
            except Exception:
                pass
        except Exception:
            pass
    # the stage the person's writing is due in: the current stage's planned end, when one is set
    st = rec.stage()
    if (out["reqs"] or out["sections"]) and st is not None:
        items.append({"kind": "requirements", "text": f"{out['reqs']} compliance requirement{_pl(out['reqs'])} to answer" +
                      (f", {out['awaiting']} changed by a customer version" if out["awaiting"] else ""),
                      "due": st.get("planned_end", ""), "id": "", "where": f"{st['name']} ends" if st.get("planned_end") else st["name"]})
    return out


def collect(registry, person, load_matrix=True, names=None):
    """Every effort's work for person (archived efforts left out): [for_effort(...)] for those with anything assigned."""
    out = []
    for name in (names if names is not None else registry.names()):
        info = registry.get(name) or {}
        if info.get("archived") or info.get("program"):     # 4.50.0: a program has no tasks or dates
            continue
        got = for_effort(name, info, person, load_matrix)
        if got and (got["items"] or got["sections"]):
            out.append(got)
    return out


def soonest(work, today=None):
    """Every item across the efforts in one list: late first, then by due date, then those with no date (by the
    effort's due date). Each gets "effort", "late" and "due_date"."""
    today = today or datetime.datetime.now()
    rows = []
    for w in work:
        edue = _when(w.get("due"))
        for it in w["items"]:
            d = _when(it.get("due"))
            rows.append(dict(it, effort=w["effort"], due_date=d, late=bool(d and d < today), effort_due=edue))
    far = datetime.datetime(9999, 1, 1)
    rows.sort(key=lambda r: (r["due_date"] is None, r["due_date"] or r["effort_due"] or far, r["effort_due"] or far, r["kind"]))
    return rows



def export_excel(path, person, work):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "My work"
    ws.append(["Due", "Effort", "What", "Item", "Where"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
    for r in soonest(work):
        ws.append([r["due_date"].strftime("%Y-%m-%d %H:%M").replace(" 23:59", "") if r["due_date"] else "", r["effort"],
                   KIND_WORDS.get(r["kind"], r["kind"]), r["text"], r["where"]])
        if r["late"]:
            for c in ws[ws.max_row]:
                c.font = Font(color="B91C1C")
    sh = wb.create_sheet("Sections")
    sh.append(["Effort", "Section", "Role", "Page budget"])
    for c in sh[1]:
        c.font = Font(bold=True)
    for w in work:
        for x in w["sections"]:
            sh.append([w["effort"], x["label"], x["role"], x["pages"] or ""])
    for s_, widths in ((ws, [16, 26, 20, 70, 30]), (sh, [26, 40, 10, 12])):
        for i, wd in enumerate(widths, 1):
            s_.column_dimensions[s_.cell(row=1, column=i).column_letter].width = wd
        for row in s_.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.properties.title = f"Work for {person}"
    wb.save(path)
    return path
