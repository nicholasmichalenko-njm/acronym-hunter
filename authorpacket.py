"""The author packet (4.100.0; step A2 of claude/stationkeeper-setup-to-the-author-packet-direction-2026-11-25.md, UX
decisions 94, 101, 93, 95, 96): one Word file per author each send, the same depth for every author, in the order they
work. Three parts: Your assignment (one page: sections, role, pages, dates, and a numbered list of what to hand back,
each with its due date), Your tasks (storyboards first, then data calls; boxes to fill; one line saying what done looks
like), What you need to know (kickoff.section_pack, the same facts as Setup's Everything for this section).

A storyboard task is a table whose first row is "Storyboard" and its code (SB-1, SB-2 ...), kept per section in the
effort record under the section's label, so a returned file finds its section whatever was added or moved since
(authorback.py reads it back, 4.101.0; a section renamed after a send gets a new code). A data call is the table datacalls.py writes, so Read answers... reads a returned packet today. The customer's
words in a storyboard task are never read back, so a change to them cannot reach the effort: no Word protection is
used, since not every site allows it. A file says what it is in its properties (Stationkeeper = StationkeeperAuthorPacket,
Effort, Author), which is how the macros can leave it alone (decision 119).

Each send is kept in the effort record (record.json, "author_packets"): who, when, which tasks, and what the file
said, so the next packet asks only for what is still owed and says what changed; and a short mark of what each
storyboard box held ("sb_sent", 4.101.0), so a box that comes back as it went out is known to be untouched. No worked examples (decision 96)
while no team-written value leaves the code.

4.102.0 (A4, decision 97): every task is followed by a box of its own, "A question for the proposal manager" (a
table headed Question and the task's code, so the task's own table is as it was), and Your assignment has one for
anything general (authorq.py reads them into the question log); the answers to an author's
questions lead their next packet. A storyboard asked for again (authorback.ask_again) says so at its task. Rules only (No AI); nothing leaves the PC."""
import datetime, hashlib, re

import datacalls as DC
import kickoff as KO
from saydate import day as say_day

KEY = "author_packets"
MARK = "StationkeeperAuthorPacket"
GRAY, INK, NAVY = "64748B", "0F172A", "1F3864"
DONE = ("Ready for review", "Approved")            # a storyboard in one of these is no longer owed
SB_HEAD = "Storyboard"
WORDS = "The customer's words"
BOXES = (("message", "Key message", "What is the one thing the evaluator should remember from this section?"),
         ("approach", "Approach", "How will we do what the customer asks? The steps, the people, the tools."),
         ("features", "Features, benefits and proof", "One per line: what we offer | what the customer gains | the proof."),
         ("graphics", "A graphic idea", "What picture would make this plain at a glance?"))
DONE_SB = "Done looks like: each of the four boxes below has something in it."
DONE_DC = "Done looks like: the Your answer box holds your answer, at about the length asked for."
PARTS = ("Your assignment", "Your tasks", "What you need to know")


def key(name):
    return " ".join(str(name or "").split()).casefold()


def _store(rec):
    s = rec.data.get(KEY)
    if not isinstance(s, dict):
        s = rec.data[KEY] = {}
    s.setdefault("sb", {}); s.setdefault("sends", [])
    return s


def sb_code(rec, label, make=True):
    """The section's storyboard code (SB-1 ...). It never changes once given."""
    s = _store(rec) if make else (rec.data.get(KEY) or {"sb": {}})
    n = (s.get("sb") or {}).get(label)
    if n is None and make:
        n = s["sb"][label] = 1 + max(list(s["sb"].values()) + [0])
    return f"SB-{n}" if n else ""


def sends(rec, name=None):
    """Every send, oldest first; one author's when a name is given."""
    out = [x for x in ((rec.data.get(KEY) or {}).get("sends") or []) if isinstance(x, dict)] if rec is not None else []
    return [x for x in out if key(x.get("author")) == key(name)] if name is not None else out


def last(rec, name):
    s = sends(rec, name)
    return s[-1] if s else None


def last_text(rec, name):
    """"Packet last sent 2026-12-01", or '' when none was."""
    x = last(rec, name)
    return f"Packet last sent {say_day(x.get('at', ''))}" if x else ""


def section_due(M, label):
    try:
        import setupdoc as SD
        return str((SD.setup_of(M).get("due") or {}).get(label, "") or "")
    except Exception:  # noqa: BLE001
        return ""


def structure_line(M):
    """Whether our outline's structure is the customer's or ours (4.73.0), or '' when nobody has said."""
    try:
        import setupdoc as SD
        S = SD.setup_of(M)
    except Exception:  # noqa: BLE001
        return ""
    how = S.get("outline_from")
    if how == "prescribed":
        return "The structure of our response is the customer's: keep each heading as it is."
    if how == "ours":
        why = S.get("outline_reason") or ""
        return "The structure of our response is ours" + (f" ({why[0].lower() + why[1:]})" if why and why != "Other" else "") + "."
    return ""


def people(rec, M):
    """{name: {"lead": [labels], "with": [labels]}}: whoever leads or writes a section, and whoever owns an open data
    call (with no sections). The same name written with other capitals or spaces is one author."""
    out, by = {}, {}
    if M is not None:
        try:
            for n, d in KO.authors(M).items():
                if key(n):
                    by[key(n)] = n
                    out[n] = {"lead": list(d.get("lead", [])), "with": list(d.get("with", []))}
        except Exception:  # noqa: BLE001
            import diag
            diag.swallowed()
    for c in (DC.items(rec) if rec is not None else []):
        o = " ".join(str(c.get("owner") or "").split())
        if key(o) and key(o) not in by and c.get("status") in ("Draft", "Sent"):
            by[key(o)] = o
            out[o] = {"lead": [], "with": []}
    if rec is not None:                                          # 4.102.0: whoever asked and has an answer waiting
        import authorq as AQ
        for k, n in AQ.askers(rec).items():
            if k not in by:
                by[k] = n
                out[n] = {"lead": [], "with": []}
    return out


def owed(rec, M, name, roles):
    """What the author still owes: {"storyboards": [labels they lead whose storyboard is not ready], "calls": [their
    open data calls]}."""
    import storyboard as SB
    sbs = [lab for lab in roles.get("lead", []) if SB.get(rec, lab)["status"] not in DONE] if M is not None else []
    calls = [c for c in DC.items(rec) if key(c.get("owner")) == key(name) and c.get("status") in ("Draft", "Sent")]
    return {"storyboards": sbs, "calls": calls}


def _h(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:12]


def signature(rec, M, name, roles, packs=None):
    """What a packet says, in short, to tell the next one what changed: the proposal's due date, each section's role,
    words, pages and due date, and the data calls."""
    due = next((b for a, b in KO.dates(rec) if a == "Proposal due"), "")
    secs = {}
    for role, labs in (("Lead", roles.get("lead", [])), ("Writer", roles.get("with", []))):
        for lab in labs:
            pk = (packs or {}).get(lab) or KO.section_pack(rec, M, lab)
            secs[lab] = {"role": role, "words": _h("\n".join(f"{r['ref']}|{r['text']}" for r in pk["reqs"])),
                         "pages": str(pk["pages"] or ""), "due": section_due(M, lab),
                         "notes": _h("\n".join(f"{n['line']}|{n['text']}" for n in pk["notes"])) if pk["notes"] else ""}      # 4.331.0 (NT-2)
    return {"due": due, "sections": secs, "calls": [DC.code_of(c) for c in owed(rec, M, name, roles)["calls"]]}


def changes(prev, cur):
    """What changed between two signatures, as plain lines for the top of the packet."""
    if not prev:
        return []
    out = []
    if (prev.get("due") or "") != (cur.get("due") or ""):
        out.append(f"The proposal is now due {cur['due']}." if cur.get("due") else "The proposal's due date was taken off.")
    was, now = prev.get("sections") or {}, cur.get("sections") or {}
    for lab, s in now.items():
        o = was.get(lab)
        if o is None:
            out.append(f"{lab}: new for you ({s['role']}).")
            continue
        if o.get("role") != s["role"]:
            out.append(f"{lab}: you are now its {s['role'].lower()}.")
        if o.get("words") != s["words"]:
            out.append(f"{lab}: the customer's words placed in it changed.")
        if (o.get("notes") or "") != (s.get("notes") or ""):
            out.append(f"{lab}: the notes for it changed.")
        if (o.get("pages") or "") != s["pages"]:
            out.append(f"{lab}: the page budget is now {s['pages']}." if s["pages"] else f"{lab}: the page budget was taken off.")
        if (o.get("due") or "") != s["due"]:
            out.append(f"{lab}: now due {s['due']}." if s["due"] else f"{lab}: its due date was taken off.")
    out += [f"{lab}: no longer yours." for lab in was if lab not in now]
    out += [f"Data call {c}: new." for c in cur.get("calls", []) if c not in (prev.get("calls") or [])]
    return out


def wanted(rec, M, name, roles):
    """Whether a packet goes to this author now: something is owed, or they have a section and were never sent one, or
    what their last packet said has changed."""
    import authorq as AQ
    o = owed(rec, M, name, roles)
    if o["storyboards"] or o["calls"] or AQ.riding(rec, name):   # 4.102.0: an answer to ride out is a reason too
        return True
    if _fixes(rec, M, name):                                    # 4.138.0 (FL2): a flag in their section is a reason too
        return True
    if _confirm(rec, M, name):                                  # 4.168.3 (AR1): so is a term to confirm
        return True
    if not (roles.get("lead") or roles.get("with")):
        return False
    x = last(rec, name)
    return x is None or bool(changes(x.get("sig"), signature(rec, M, name, roles)))


def file_name(effort, name, when=None):
    when = when or datetime.datetime.now()
    safe = re.sub(r"[^\w .-]+", "", f"{effort + ' - ' if effort else ''}Author packet for {name}").strip()
    return f"{safe} {when:%Y-%m-%d}.docx"


# ------------------------------------------------------------------ the Word file
def _features_text(sb):
    return "\n".join(" | ".join(x.get(k, "") for k in ("feature", "benefit", "proof")) for x in sb.get("features") or [])


def storyboard_task(d, rec, M, label, pack):
    """One storyboard task: what it is for, how it is scored, then the table A3 reads back by its code."""
    import authorback as AB, authorq as AQ, storyboard as SB
    sb = SB.get(rec, label)
    code = sb_code(rec, label)
    d.rich([(f"{code}  ", {"bold": True, "size": 26, "color": NAVY}), (f"Storyboard: {label}", {"bold": True, "size": 26, "color": INK})])
    d.para(DONE_SB, color=GRAY)
    again = AB.again(rec, code)                                  # 4.102.0: asked for again, and why
    if again:
        d.rich([("Asked for again: ", {"bold": True}), (again.get("note") or "please look at it once more.", {})])
    if pack["factors"]:
        d.rich([("How the customer will score this section: ", {"bold": True}), ("; ".join(x for x in pack["factors"].splitlines() if x.strip()), {})])
    for k, title in (("objectives", "The customer's objectives"), ("hot", "Hot buttons")):
        if pack[k]:
            d.rich([(title + ": ", {"bold": True}), ("; ".join(x["text"] for x in pack[k]), {})])
    reqs = [r for r in pack["reqs"] if not r["support"]]
    words = "\n".join(f"{r['ref']}: {r['text']}" if r["ref"] else r["text"] for r in reqs) or "No requirements are placed in this section yet."
    rows = [[[(WORDS, {"bold": True}), ("\nDo not change them: this box is not read back.", {"color": GRAY, "size": 18})],
             [(words, {"color": "334155"})]]]
    vals = {"message": sb.get("message", ""), "approach": sb.get("approach", ""), "features": _features_text(sb), "graphics": sb.get("graphics", "")}
    for k, lab, prompt in BOXES:
        rows.append([[(lab, {"bold": True}), ("\n" + prompt, {"color": GRAY, "size": 18})], vals[k]])
    d.table([SB_HEAD, code], rows, [2900, 6460])
    AQ.task_box(d, code)                                         # 4.102.0 (97): the author asks back here
    return code


def call_task(d, c):
    """One data call, in the table datacalls.read_back reads."""
    d.rich([(DC.code_of(c) + "  ", {"bold": True, "size": 26, "color": NAVY}), ("Data call", {"bold": True, "size": 26, "color": INK})])
    d.para(DONE_DC, color=GRAY)
    DC.call_table(d, c)
    import authorq as AQ
    AQ.task_box(d, DC.code_of(c))                                # 4.102.0 (97)


def _fixes(rec, M, name):
    """4.138.0 (FL2): the flags in our drafts for this author's sections, not sent yet (acrflags)."""
    try:
        import acrflags as FL
        return FL.for_author(rec, M, name) if rec is not None and M is not None else []
    except Exception:  # noqa: BLE001  a packet goes without them
        import diag
        diag.swallowed()
        return []


def _confirm(rec, M, name, effort_list=None):
    """4.168.3 (AR1): the terms marked Author review in this author's sections, not sent yet (acrreview)."""
    try:
        import acrreview as AR
        rows = getattr(effort_list, "rows", None) or {}
        defs = {t: (r.get("Definition") or "") for t, r in rows.items()} if rows else None
        return AR.for_author(rec, M, name, defs) if rec is not None and M is not None else []
    except Exception:  # noqa: BLE001  a packet goes without them
        import diag
        diag.swallowed()
        return []


def confirm_part(d, terms):
    """Terms to confirm, at the top of the packet: each term marked Author review with the definition the list holds."""
    import acrreview as AR
    d.heading("Terms to confirm", 2)
    d.para("Terms in your section whose definition needs your eye. Say whether each is right, or give the right one, "
           "when you send the file back.", color=GRAY)
    d.table(["Term", "Definition in the list"], [[t["term"], t["definition"] or AR.NONE] for t in terms], [2200, 7160])


def fixes_part(d, fixes):
    """Fixes in your section, at the top of the packet: each flag's term, what is wrong, where, the words, the note."""
    d.heading("Fixes in your section", 2)
    d.para("Places in your draft flagged during the acronym check. Fix each in your section before you send the draft "
           "back; the next check says whether each is fixed.", color=GRAY)
    d.table(["Term", "What is wrong", "Where", "The words around it", "Note"],
            [[f.get("term", ""), f.get("kind", ""), " ".join(x for x in (f.get("section", ""), f.get("page", "")) if x) or f.get("place", ""),
              (f.get("words", "") or "")[:240], f.get("note", "")] for f in fixes], [1200, 1700, 1900, 3060, 1500])


def write(path, rec, M, name, roles, effort="", marking=None, when=None, from_name="", effort_list=None):
    """One author's packet. roles: {"lead": [labels], "with": [labels]}. Returns {"path", "storyboards": [codes],
    "calls": [codes], "sig", "changes": [lines]}."""
    import docxw, pagebudget as PB
    import authorback as AB, authorq as AQ
    when = when or datetime.datetime.now()
    secs = [(lab, "Lead") for lab in roles.get("lead", [])] + [(lab, "Writer") for lab in roles.get("with", [])]
    packs = {lab: KO.section_pack(rec, M, lab) for lab, _r in secs} if M is not None else {}
    o = owed(rec, M, name, roles)
    sig = signature(rec, M, name, roles, packs) if M is not None else {"due": "", "sections": {}, "calls": [DC.code_of(c) for c in o["calls"]]}
    prev = last(rec, name)
    ch = changes(prev.get("sig"), sig) if prev else []
    for lab in o["storyboards"]:                                 # 4.102.0: a storyboard asked for again since the last file
        a = AB.again(rec, sb_code(rec, lab, make=False))
        if prev and a and a.get("at", "") >= prev.get("at", ""):
            ch.append(f"{sb_code(rec, lab)}: the storyboard for {lab} is asked for again" + (f": {a['note']}" if a.get("note") else "."))
    d = docxw.Doc()
    d.marking = marking
    d.props = {"Stationkeeper": MARK, "Effort": effort, "Author": name, "Sent": when.isoformat(timespec="minutes")}
    # ---- 1. Your assignment
    d.rich([(f"AUTHOR PACKET  |  {effort}" if effort else "AUTHOR PACKET", {"color": GRAY, "size": 18, "bold": True})])
    d.rich([(name, {"bold": True, "size": 36, "color": INK})])
    d.rich([(f"{when:%B %d, %Y}".replace(" 0", " "), {"color": GRAY, "size": 18})])
    d.para("Work down this file in order: your assignment, your tasks, then what you need to know. Fill in the boxes under "
           "Your tasks, save the file under the same name and send it back" + (f" to {from_name}" if from_name else "")
           + ". Keep the codes (SB-1, DC-1) as they are: they put each answer back where it belongs. A question goes in a "
           "box named " + AQ.BOX + ": its answer comes at the top of your next file.")
    answered = AQ.answers_part(d, rec, name)                     # 4.102.0 (97): answers ride out at the top
    fixes = _fixes(rec, M, name)                                 # 4.138.0 (FL2): the flags in their sections, once
    if fixes:
        fixes_part(d, fixes)
    confirm = _confirm(rec, M, name, effort_list)                # 4.168.3 (AR1): the terms marked Author review, once
    if confirm:
        confirm_part(d, confirm)
    if prev:
        d.heading(f"Changed since your last file ({prev.get('at', '')[:10]})", 2)
        for line in ch or ["Nothing changed. This file asks only for what is still owed."]:
            d.para("- " + line if ch else line)
    d.heading(PARTS[0], 1)
    info = []
    try:
        import custinfo as CI
        info = [(lab, CI.fact(rec, lab, effort_list).get("value", "")) for lab in ("Customer", "Solicitation number")]
        info += [x for x in KO.dates(rec) if x[0] == "Proposal due"]
        info += [(lab, CI.fact(rec, lab, effort_list).get("value", "")) for lab in CI.PACKET]      # 4.328.0 (OS-3); an empty one is left out
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
    info = [(a, b) for a, b in info if b]
    if info:
        d.table(["The effort", effort or "-"], [[a, b] for a, b in info], [2900, 6460])
    if secs:
        d.table(["Section", "Your role", "Pages", "Due"],
                [[lab, role, (PB.fmt(packs[lab]["pages"]) + " pages") if packs[lab]["pages"] else "not set", section_due(M, lab) or "not set"]
                 for lab, role in secs], [4760, 1400, 1500, 1700])
        line = structure_line(M)
        if line:
            d.para(line, color=GRAY)
    dl = [x for x in KO.dates(rec) if x[0] != "Proposal due" or not info]
    if dl:
        d.table(["Date", "When"], [[a, b] for a, b in dl], [4680, 4680])
    d.heading("What to hand back", 2)
    back, sb_codes = [], []
    for lab in o["storyboards"]:
        code = sb_code(rec, lab)
        sb_codes.append(code)
        back.append([f"{code}: the storyboard for {lab}", section_due(M, lab) or "not set"])
    back += [[f"{DC.code_of(c)}: {c.get('question', '')}", c.get("due", "") or "not set"] for c in o["calls"]]
    if back:
        d.table(["No.", "What", "Due"], [[str(i), a, b] for i, (a, b) in enumerate(back, start=1)], [700, 6660, 2000])
    else:
        d.para("Nothing is owed right now. This file is for what you need to know.", color=GRAY)
    AQ.general_box(d)                                            # 4.102.0 (97): a question about anything general
    # ---- 2. Your tasks
    if back:
        d.page_break()
        d.heading(PARTS[1], 1)
        for lab in o["storyboards"]:
            storyboard_task(d, rec, M, lab, packs[lab])
        for c in o["calls"]:
            call_task(d, c)
    # ---- 3. What you need to know
    if secs:
        d.page_break()
        d.heading(PARTS[2], 1)
        d.para("For each of your sections: the customer's words and where each is, how it is scored, the objectives, hot "
               "buttons and key points captured for it, its win themes, open topics, the customer's answers and the notes sent to it.", color=GRAY)
        for lab, role in secs:
            KO._section(d, packs[lab], role)
        fx = KO.facts(rec)
        if fx:
            d.heading("Facts to use (Wall of Truth)", 1)
            d.table(["Fact", "Value", "Source"], [[a, b, c] for a, b, c in fx], [3400, 3200, 2760])
    d.rich([("Made by Stationkeeper on this PC from the effort's own records. Rules only, no AI. It quotes customer documents: "
             "share it the way you share the proposal.", {"color": GRAY, "size": 16})])
    d.save(path)
    return {"path": path, "storyboards": sb_codes, "calls": [DC.code_of(c) for c in o["calls"]], "sig": sig, "changes": ch,
            "answers": answered, "flags": [f["id"] for f in fixes], "confirm": [t["id"] for t in confirm]}


def send_all(folder, rec, M, effort="", marking=None, names=None, when=None, who=None, from_name="", effort_list=None):
    """A packet for each author it should go to now (wanted), or for those of the names given. Their data calls not
    sent yet become Sent, and the send is kept in the effort record. Returns [(name, path)]."""
    import os
    import authorback as AB, authorq as AQ
    when = when or datetime.datetime.now()
    ppl = people(rec, M)
    pick = None if names is None else {key(n) for n in names}
    todo = [n for n in sorted(ppl, key=str.casefold) if (pick is None or key(n) in pick) and wanted(rec, M, n, ppl[n])]
    if not todo:
        return []
    os.makedirs(folder, exist_ok=True)
    out, store = [], _store(rec)
    for n in todo:
        got = write(os.path.join(folder, file_name(effort, n, when)), rec, M, n, ppl[n], effort, marking, when, from_name, effort_list)
        for c in owed(rec, M, n, ppl[n])["calls"]:
            if c.get("status") == "Draft":
                DC.update(rec, c["id"], who=who, status="Sent")
        store["sends"].append({"at": when.isoformat(timespec="minutes"), "author": n, "file": os.path.basename(got["path"]),
                               "storyboards": got["storyboards"], "calls": got["calls"], "sig": got["sig"],
                               "sb_sent": {c: AB.marks(rec, AB.label_of(rec, c)) for c in got["storyboards"]},   # 4.101.0
                               "answers": got["answers"]})                                                       # 4.102.0
        AQ.went(rec, n, got["answers"])
        if got.get("flags"):                                     # 4.138.0: each flag goes once
            __import__("acrflags").went(rec, got["flags"], n, when.isoformat(timespec="minutes"))
        if got.get("confirm"):                                   # 4.168.3 (AR1): each term to confirm goes once to each writer
            __import__("acrreview").went(rec, got["confirm"], n)
        out.append((n, got["path"]))
    store["sends"] = store["sends"][-400:]
    rec.log("authors", f"Author packets sent: {len(out)}", who=who)
    rec.save()
    return out
