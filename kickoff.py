"""Everything for a section's author (3.37.0; 4.100.0, decision 101: the kickoff packet is retired, and what it held
is the last part of the author packet, authorpacket.py). For each section: their role, the page budget and due dates,
the customer's requirements word for word with where each is (and its L, M or SOW designation), the Section M factors that score it, the customer's
objectives, hot buttons and key points captured for it (verbatim, with their source), the win themes it carries with
their discriminator and proof, open meeting topics, answered customer questions, and the storyboard so far. Then the
effort's facts (Wall of Truth). The effort's marking sits at the top and bottom of every page.

section_pack() is also what Structure Builder's "Everything for this section" panel shows, so the packet and the panel
always agree. Built from the effort's own records: rules only, no AI; nothing leaves the PC."""
import re
from counted import s as _pl

GRAY, INK, NAVY = "64748B", "0F172A", "1E3A8A"
LM_WORD = {"L": "L", "M": "M", "C": "SOW", "I": "Interest"}


def _names(text):
    return [x.strip() for x in re.split(r"[,;]+", text or "") if x.strip()]


def authors(M):
    """{name: {"lead": [labels], "with": [labels]}}: who owns or writes each section (a subsection inherits its parent's
    people unless it has its own), and the sections where a sentence names its own author, in outline order."""
    import compliance as C, setupdoc as SD
    out = {}

    def add(name, role, lab):
        d = out.setdefault(name, {"lead": [], "with": []})
        if lab not in d["lead"] and lab not in d["with"]:
            d[role].append(lab)
    labels = [C.outline_label(o) for o in M.outline]
    for lab in labels:
        p = SD.section_people(M, lab)
        if p.get("lead"):
            add(p["lead"], "lead", lab)
        for n in _names(p.get("with", "")):
            add(n, "with", lab)
    for it in M.items:
        if it.get("decision") not in ("Keep", "Context"):
            continue
        for n in SD.split_names(it.get("owner", "")):
            for lab in SD.item_sections(M, it):
                if lab in labels:
                    add(n, "with", lab)
    for d in out.values():
        for k in ("lead", "with"):
            d[k].sort(key=lambda l: labels.index(l) if l in labels else 10 ** 6)
    return out


def _where(M, it):
    import matrixdesign as MD
    w = MD._where(it, M)
    return ", ".join(x for x in (it.get("file", ""), w) if x)


def section_pack(rec, M, label):
    """Everything for one section: {"label", "lead", "with", "pages", "reqs": [{ref, lm, text, where, support}],
    "factors", "objectives", "hot", "keypoints", "captures", "themes", "topics", "qa", "storyboard"}."""
    import setupdoc as SD, pagebudget as PB, matrixdesign as MD
    inh = SD.inherited_sections(M)
    p = SD.section_people(M, label)
    reqs, ids, Ls = [], set(), []
    for it in M.items:
        if it.get("decision") not in ("Keep", "Context") or label not in SD.item_sections(M, it):
            continue
        ids.add(it.get("id"))
        lm = SD.lm_of(M, it, inh)
        reqs.append({"ref": SD.ref_of(M, it, inh)[0] or it.get("section", "") or it.get("id", ""), "lm": LM_WORD.get(lm, ""),
                     "text": ((it.get("lead") + " ") if it.get("lead") else "") + it.get("text", ""), "where": _where(M, it),
                     "support": it.get("decision") == "Context"})
        if it.get("decision") == "Keep" and lm != "M":
            Ls.append(it)
    reqs.sort(key=lambda r: r["support"])
    out = {"label": label, "lead": p.get("lead", ""), "with": p.get("with", ""), "pages": PB.pages(M, label),
           "reqs": reqs, "factors": MD._factors(M, Ls, inh) if Ls else "",
           "objectives": [], "hot": [], "keypoints": [], "captures": [], "themes": [], "topics": [], "qa": [], "notes": [], "storyboard": {},
           "ideas": __import__("ideas").packet_rows(M, label, __import__("excerpts").excerpts(rec) if rec is not None else [])}   # 4.89.0
    if rec is None:
        return out
    try:
        import excerpts as EX
        for x in EX.excerpts(rec):
            mine = label in (x.get("sections") or []) or any(pt.get("sid") in ids for pt in x.get("parts", []))
            if not mine:
                continue
            row = {"text": EX.text_of(x), "where": EX.where_of(x), "note": x.get("note", ""),    # 3.41.0: meeting, capture file
                   "source": EX.source_of(x)}                                                  # and Q&A parts name their source
            key = {"objective": "objectives", "hot": "hot", "keypoint": "keypoints"}.get(x.get("bin"))
            if key:
                out[key].append(row)
            elif label in (x.get("sections") or []):
                out["captures"].append(dict(row, kind=EX.bin_name(rec, x.get("bin"))))
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    try:
        import themes as TH
        out["themes"] = [{"title": t.get("title", ""), "statement": t.get("statement", ""), "kind": t.get("kind", ""),
                          "discriminator": t.get("discriminator", ""), "proof": list(t.get("proof") or []), "hot": t.get("hot", "")}
                         for t in TH.for_section(rec, label)]
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    try:
        import meetings as MT
        for m, t in MT.topics(rec, open_only=True):
            if t.get("target") == label or t.get("target") in ids:
                out["topics"].append({"text": t.get("text", ""), "owner": t.get("owner", ""), "meeting": m.get("title", ""),
                                      "date": m.get("date", "")})
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    try:
        import qaanswers as QA                             # 4.321.0 (QA-2): the reviewed ones that stay with a requirement here
        out["qa"] = [{k: x[k] for k in ("question", "answer", "doc")} for x in QA.for_requirements(rec, ids)]
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    try:
        import notesend as NS                              # 4.331.0 (NT-2): what was sent here from a note
        out["notes"] = [{k: r[k] for k in ("text", "line", "nid")} for r in NS.by_section(rec).get(label, [])]
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    try:
        import storyboard as SB
        sb = SB.get(rec, label)
        out["storyboard"] = {k: sb.get(k) for k in ("status", "message", "approach")}
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    return out


def facts(rec):
    """The effort's facts: [(label, value, source)]."""
    if rec is None:
        return []
    import walloftruth as WT
    return [(t.get("label", ""), t.get("value", ""), t.get("source", "")) for t in WT.items(rec)]


def dates(rec):
    """[(what, when)]: the proposal's due date and the stages still ahead, with their planned dates."""
    if rec is None:
        return []
    out = []
    try:
        import duedate as DD
        due = DD.of(rec)                                  # 4.312.0 (G3): the documents' date, marked, until one is set
        if due.iso:
            out.append(("Proposal due", due.words))
        cur = rec.index()
        for i, s in enumerate(rec.stages):
            if i >= max(cur, 0) and s.get("planned") and not s.get("ended"):
                out.append((s.get("name", ""), str(s["planned"])[:10]))
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    return out


def count(pack):
    """How much a section holds, for a short line: requirements, captures, themes, topics, answers."""
    return {"reqs": sum(1 for r in pack["reqs"] if not r["support"]), "support": sum(1 for r in pack["reqs"] if r["support"]),
            "captures": len(pack["objectives"]) + len(pack["hot"]) + len(pack["keypoints"]) + len(pack["captures"]),
            "themes": len(pack["themes"]), "topics": len(pack["topics"]), "qa": len(pack["qa"]), "notes": len(pack["notes"])}


# ------------------------------------------------------------------ a section, in Word (the author packet's last part)
def _section(d, pack, role):
    import pagebudget as PB
    d.heading(pack["label"], 1)
    d.table(["Your role", "Lead", "Writers", "Page budget", "Storyboard"],
            [[role, pack["lead"] or "-", pack["with"] or "-", (PB.fmt(pack["pages"]) + " pages") if pack["pages"] else "not set",
              (pack["storyboard"] or {}).get("status") or "Not started"]], [1500, 1900, 2300, 1600, 2060])
    d.heading("What the customer asks for", 2)
    reqs = [r for r in pack["reqs"] if not r["support"]]
    if reqs:
        d.table(["Reference", "L, M or SOW", "The customer's words", "Where"],
                [[r["ref"], r["lm"] or "-", r["text"], r["where"]] for r in reqs], [1300, 1000, 5060, 2000])
    else:
        d.para("No requirements are placed in this section yet.", color=GRAY)
    sup = [r for r in pack["reqs"] if r["support"]]
    if sup:
        d.heading("Supporting context", 3)
        d.table(["Reference", "The customer's words", "Where"], [[r["ref"], r["text"], r["where"]] for r in sup], [1300, 6060, 2000])
    if pack["factors"]:
        d.heading("How it is scored (Section M)", 2)
        for line in pack["factors"].splitlines():
            d.para("- " + line)
    for key, title in (("objectives", "The customer's objectives"), ("hot", "Hot buttons"), ("keypoints", "Key points"), ("ideas", "Ideas from the idea tray")):
        if pack[key]:
            d.heading(title, 2)
            d.table(["What", "Source"], [[x["text"] + (f" ({x['note']})" if x.get("note") else ""), x["where"]] for x in pack[key]],
                    [6560, 2800])
    if pack["themes"]:
        d.heading("Win themes this section carries", 2)
        d.table(["Theme", "Discriminator", "Proof"],
                [[t["title"] + (f": {t['statement']}" if t["statement"] else ""), t["discriminator"], "; ".join(t["proof"])]
                 for t in pack["themes"]], [3600, 2900, 2860])
    if pack["captures"]:
        d.heading("Other captures placed here", 2)
        d.table(["Kind", "What", "Source"], [[x["kind"], x["text"], x["where"]] for x in pack["captures"]], [1600, 5160, 2600])
    if pack["topics"]:
        d.heading("Open meeting topics", 2)
        d.table(["Topic", "Owner", "Meeting"], [[t["text"], t["owner"] or "-", f"{t['meeting']} {t['date']}".strip()] for t in pack["topics"]],
                [5360, 1600, 2400])
    if pack["qa"]:
        d.heading("The customer's answers", 2)
        d.table(["The question", "The customer's answer", "In"], [[q["question"], q["answer"], q["doc"]] for q in pack["qa"]],
                [3400, 4360, 1600])
    if pack["notes"]:
        d.heading("Notes for this section", 2)
        d.table(["The note", "From"], [[r["text"], r["line"]] for r in pack["notes"]], [6160, 3200])
    sb = pack["storyboard"] or {}
    if sb.get("message") or sb.get("approach"):
        d.heading("Your storyboard so far", 2)
        if sb.get("message"):
            d.rich([("Key message: ", {"bold": True}), (sb["message"], {})])
        for line in (sb.get("approach") or "").splitlines():
            if line.strip():
                d.para(line)


def panel_groups(pack):
    """[(group, [line])] for Structure Builder's Everything for this section panel (the same facts as the packet)."""
    import pagebudget as PB
    g = []
    who = ", ".join(x for x in (f"Lead: {pack['lead']}" if pack["lead"] else "", f"Writers: {pack['with']}" if pack["with"] else "") if x)
    g.append(("People and pages", [who or "No lead or writers set yet",
                                   f"Page budget: {PB.fmt(pack['pages'])} pages" if pack["pages"] else "Page budget: not set"]))
    c = count(pack)
    g.append(("What the customer asks for", [f"{c['reqs']} requirement{_pl(c['reqs'])}, {c['support']} supporting piece{_pl(c['support'])}"]
              + [f"{r['ref']} ({r['lm']}): {r['text']}" if r["lm"] else f"{r['ref']}: {r['text']}" for r in pack["reqs"] if not r["support"]]))
    if pack["factors"]:
        g.append(("How it is scored (Section M)", pack["factors"].splitlines()))
    for key, title in (("objectives", "The customer's objectives"), ("hot", "Hot buttons"), ("keypoints", "Key points"), ("ideas", "Ideas from the idea tray")):
        if pack[key]:
            g.append((title, [f"{x['text']}  ({x['where']})" if x["where"] else x["text"] for x in pack[key]]))
    if pack["themes"]:
        g.append(("Win themes", [t["title"] + (f": {t['discriminator']}" if t["discriminator"] else "") for t in pack["themes"]]))
    if pack["captures"]:
        g.append(("Other captures", [f"{x['kind']}: {x['text']}" for x in pack["captures"]]))
    if pack["topics"]:
        g.append(("Open meeting topics", [f"{t['text']}" + (f" ({t['owner']})" if t["owner"] else "") for t in pack["topics"]]))
    if pack["qa"]:
        g.append(("The customer's answers", [f"Q: {q['question']}  A: {q['answer']}" for q in pack["qa"]]))
    if pack["notes"]:
        g.append(("Notes for this section", [__import__("notesend").line(r) for r in pack["notes"]]))
    sb = pack["storyboard"] or {}
    g.append(("Storyboard", [f"Status: {sb.get('status') or 'Not started'}"] + ([f"Key message: {sb['message']}"] if sb.get("message") else [])))
    return g
