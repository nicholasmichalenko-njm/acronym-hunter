"""The author packet comes back (4.101.0; step A3 of claude/stationkeeper-setup-to-the-author-packet-direction-2026-11-25.md,
UX decisions 93, 94): a returned packet is read in one go. Each data call answer goes back on its call (datacalls), and
each storyboard box goes back on its section's storyboard, found by the box's code (SB-1 ...), whatever was added or
moved in the outline since. The customer's words are never read: a change to them cannot reach the effort.

Reading a file twice changes nothing. A box is taken only when the author changed it: an empty box never empties what
the effort holds, and a box that came back as it went out (each send keeps a short mark of what every box held) is the
author leaving it alone. A storyboard whose four boxes all hold something becomes Ready for review, so the next packet
stops asking for it; one partly filled becomes Drafting and is still owed. An Approved storyboard is never changed by a
file. A box from another effort's packet is refused: the file must be one this effort sent to that author, or carry no
packet properties at all.

4.102.0 (A4): the same read takes the question boxes into the question log (authorq.py), and ask_again sets a
storyboard that is Ready for review back to Drafting, so the next packet asks for it again and says why. Rules only
(No AI); nothing leaves the PC."""
import datetime, hashlib, zipfile

import authorpacket as AP
import datacalls as DC
import storyboard as SB

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
KEYS = tuple(k for k, _lab, _p in AP.BOXES)
LIMIT = {"message": 1500, "approach": 8000, "graphics": 4000}


def _cell_text(el):
    """A cell's text: one line per paragraph, and a Word line break is a line break."""
    out = []
    for p in el.iter(_W + "p"):
        line = []
        for x in p.iter(_W + "t", _W + "br", _W + "tab"):
            line.append("\n" if x.tag == _W + "br" else "\t" if x.tag == _W + "tab" else (x.text or ""))
        out.append("".join(line))
    return "\n".join(out)


def lines(text):
    """The text as its lines, each trimmed and with single spaces; empty lines left out."""
    return "\n".join(" ".join(ln.split()) for ln in str(text or "").splitlines() if ln.strip())


def norm(k, text):
    """A box's text as the storyboard keeps it, so the same words always compare the same."""
    if k == "message":
        return " ".join(str(text or "").split())[:LIMIT[k]]
    if k == "features":
        return "\n".join(" | ".join(f[x] for x in ("feature", "benefit", "proof")) for f in features(text))
    return lines(text)[:LIMIT[k]]


def features(text):
    """[{feature, benefit, proof}] from lines written "what we offer | what the customer gains | the proof"."""
    out = []
    for ln in lines(text).splitlines():
        parts = [" ".join(p.split())[:400] for p in ln.split("|")] + ["", ""]
        f = {"feature": parts[0], "benefit": parts[1], "proof": " | ".join(p for p in parts[2:] if p)[:400]}
        if any(f.values()):
            out.append(f)
    return out


def mark(k, text):
    """The short mark of what a box holds (kept with a send, compared when the file comes back)."""
    return hashlib.sha256(norm(k, text).encode("utf-8")).hexdigest()[:12]


def held(rec, label):
    """What a section's storyboard holds, as the packet writes it: {box: text}."""
    sb = SB.get(rec, label)
    return {"message": sb.get("message", ""), "approach": sb.get("approach", ""), "features": AP._features_text(sb),
            "graphics": sb.get("graphics", "")}


def marks(rec, label):
    return {k: mark(k, v) for k, v in held(rec, label).items()}


def read(path):
    """{"props": {name: value}, "boxes": {code: {box: text}}, "answers": {code: answer}} from a returned file."""
    from lxml import etree
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    props, boxes = {}, {}
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"), parser=parser)
        if "docProps/custom.xml" in z.namelist():
            for p in etree.fromstring(z.read("docProps/custom.xml"), parser=parser):
                if p.get("name"):
                    props[p.get("name")] = "".join(p.itertext())
    for tbl in root.iter(_W + "tbl"):
        rows = tbl.findall(_W + "tr")
        first = rows[0].findall(_W + "tc") if rows else []
        if len(first) < 2 or lines(_cell_text(first[0])) != AP.SB_HEAD:
            continue
        code = (lines(_cell_text(first[1])).split() or [""])[0]
        if not code:
            continue
        got = {}
        for tr in rows[1:]:
            cells = tr.findall(_W + "tc")
            if len(cells) < 2:
                continue
            head = lines(_cell_text(cells[0]))
            for k, lab, _prompt in AP.BOXES:                     # the customer's words (AP.WORDS) match none: never read
                if head == lab or head.startswith(lab + "\n") or head.startswith(lab + " "):
                    got[k] = _cell_text(cells[1])
        boxes[code] = got
    import authorq as AQ
    return {"props": props, "boxes": boxes, "answers": DC.read_back(path), "questions": AQ.read_tables(root)}


def label_of(rec, code):
    """The section a storyboard code was given to, or ''."""
    sb = (rec.data.get(AP.KEY) or {}).get("sb") or {}
    return next((lab for lab, n in sb.items() if f"SB-{n}" == code), "")


def sent_to(rec, code, name=None):
    """The sends that carried this storyboard, oldest first; one author's when a name is given."""
    return [x for x in AP.sends(rec, name) if code in (x.get("storyboards") or [])]


def went_out(rec, code, name):
    """{box: mark} of what the storyboard's boxes held in the last packet that carried it to this author."""
    for x in reversed(sent_to(rec, code, name)):
        m = (x.get("sb_sent") or {}).get(code)
        if isinstance(m, dict):
            return m
    return {}


def apply_boxes(rec, M, got, who=None, file=""):
    """Put each returned storyboard box on its section's storyboard. Returns {"read": [codes changed], "ready": [codes
    now Ready for review], "unknown": [codes this effort never gave], "other": [codes from a packet this effort did not
    send], "gone": [codes whose section is no longer in the outline], "approved": [codes left alone]}."""
    out = {"read": [], "ready": [], "unknown": [], "other": [], "gone": [], "approved": []}
    props = got.get("props") or {}
    author = " ".join(str(props.get("Author") or "").split())
    packet = props.get("Stationkeeper") == AP.MARK
    labels = None
    if M is not None:
        import compliance as C
        labels = {C.outline_label(o) for o in M.outline}
    for code, boxes in (got.get("boxes") or {}).items():
        label = label_of(rec, code)
        if not label:
            out["unknown"].append(code)
            continue
        if packet and not sent_to(rec, code, author):
            out["other"].append(code)
            continue
        if labels is not None and label not in labels:
            out["gone"].append(code)
            continue
        sb = SB.get(rec, label)
        if sb["status"] == "Approved":
            out["approved"].append(code)
            continue
        cur, was = held(rec, label), went_out(rec, code, author)
        take = {}
        for k in KEYS:
            new = norm(k, boxes.get(k, ""))
            if not new or mark(k, new) == was.get(k) or new == norm(k, cur[k]):
                continue                                         # empty, left as it went out, or what the effort has
            take[k] = features(new) if k == "features" else new
        if not take:
            continue
        after = dict(cur)
        after.update({k: boxes.get(k, "") for k in take})
        full = all(norm(k, after[k]) for k in KEYS)
        status = "Ready for review" if full and sb["status"] in ("Not started", "Drafting") else \
                 "Drafting" if sb["status"] == "Not started" else sb["status"]
        if SB.save(rec, label, who=(f"{author}, by author packet" if author else who), status=status, **take):
            out["read"].append(code)
            s = AP._store(rec)
            if status == "Ready for review":
                out["ready"].append(code)
                (s.get("again") or {}).pop(code, None)           # 4.102.0: it is back, so no longer asked for again
            back = s.setdefault("back", {})
            back[code] = {"at": datetime.datetime.now().isoformat(timespec="minutes"), "author": author, "file": file,
                          "boxes": sorted(set((back.get(code) or {}).get("boxes", [])) | set(take))}
    if out["read"]:
        rec.log("authors", f"Storyboards read back: {len(out['read'])}", who=who, save=True)
    return out


def again(rec, code):
    """{"at", "note", "by"} when the storyboard was asked for again and is not back yet, else None."""
    a = ((rec.data.get(AP.KEY) or {}).get("again") or {}).get(code) if rec is not None and code else None
    return a if isinstance(a, dict) else None


def ask_again(rec, label, note="", who=None):
    """Ask for a returned storyboard again (4.102.0, open item 63 k): one that is Ready for review goes back to
    Drafting, so it is owed, its lead's row shows it Out and the next packet asks for it with the note. An Approved
    storyboard, or one not yet back, is left. Returns whether it was set back."""
    code = AP.sb_code(rec, label, make=False)
    if not code or SB.get(rec, label)["status"] != "Ready for review":
        return False
    AP._store(rec).setdefault("again", {})[code] = {"at": datetime.datetime.now().isoformat(timespec="minutes"),
                                                   "note": " ".join(str(note or "").split())[:400], "by": who or ""}
    SB.save(rec, label, who=who, status="Drafting")
    rec.log("authors", f"Storyboard {code} asked for again", who=who, save=True)
    return True


def read_files(rec, M, paths, who=None):
    """Every returned file in one go: data call answers and storyboard boxes. A file that cannot be read is counted and
    left. Returns {"answered": n, "storyboards": n, "ready": n, "unknown": [...], "other": [...], "gone": [...],
    "approved": [...], "unread": n, "questions": n, "q_other": n}."""
    import os
    import authorq as AQ
    tot = {"answered": 0, "storyboards": 0, "ready": 0, "unknown": [], "other": [], "gone": [], "approved": [], "unread": 0,
           "questions": 0, "q_other": 0}
    for p in paths:
        try:
            got = read(p)
            a = DC.apply_answers(rec, got["answers"], who=who)
            b = apply_boxes(rec, M, got, who=who, file=os.path.basename(p))
            q = AQ.apply_questions(rec, got, who=who, file=os.path.basename(p))
        except Exception:  # noqa: BLE001  one file that is not a Word file must not stop the others
            import diag
            diag.swallowed()
            tot["unread"] += 1
            continue
        tot["answered"] += a["answered"]; tot["unknown"] += a["unknown"] + b["unknown"]
        tot["storyboards"] += len(b["read"]); tot["ready"] += len(b["ready"])
        tot["questions"] += len(q["added"]); tot["q_other"] += q["other"]
        for k in ("other", "gone", "approved"):
            tot[k] += b[k]
    return tot


def said(tot):
    """The status line after a read."""
    def n(x, one, many=None):
        return f"{x} {one if x == 1 else (many or one + 's')}"
    s = f"{n(tot['answered'], 'answer')} and {n(tot['storyboards'], 'storyboard')} read back"
    if tot["storyboards"]:
        s += f" ({tot['ready']} ready for review)"
    for k, why in (("unknown", "not in this effort"), ("other", "from a packet this effort did not send"),
                   ("gone", "its section is no longer in the outline"), ("approved", "already approved, not changed")):
        if tot[k]:
            s += f"; {why}: {', '.join(tot[k])}"
    if tot.get("questions"):
        s += f"; {n(tot['questions'], 'question')} added to the Question log"
    if tot.get("q_other"):
        s += f"; {n(tot['q_other'], 'question')} left, from a packet this effort did not send"
    if tot["unread"]:
        s += f"; {n(tot['unread'], 'file')} could not be read"
    return s + "."
