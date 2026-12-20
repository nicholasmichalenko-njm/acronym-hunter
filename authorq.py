"""The question log (4.102.0; step A4 of claude/stationkeeper-setup-to-the-author-packet-direction-2026-11-25.md, UX
decision 97): an author can ask back. Every task in the author packet has a second box, "A question for the proposal
manager" (a table of its own under the task), and Your assignment has one for anything general. A returned packet's questions are read into one log: who
asked, about which task and section, when, and Open, Answered or Applied. A packet can come back with only a question.

Reading a file twice changes nothing: a question is the same one when the same author asks the same words about the
same task, and an empty box is nothing. The box always goes out empty, so nothing an author typed comes back twice by
itself.

An answer rides out at the top of the asking author's next packet, once; then the question is Applied. One tick sends
an answer to every author: each gets it once, at the top of their next packet. An answer changed after it went out
goes out again. These are our authors' questions for the proposal manager; a question for the customer is in the Q&A
log (custqa), a different list.

Kept in the effort record beside the sends (record.json, "author_packets" > "questions"; the sends are trimmed to the
last 400, the questions never are). Rules only (No AI); nothing leaves the PC."""
import datetime, hashlib

import authorpacket as AP
import datacalls as DC

BOX = "A question for the proposal manager"
PROMPT = "Ask anything you need to finish this task. Leave it empty if there is nothing."
PROMPT_ALL = "Anything general: the schedule, who to ask, what is expected of you. Leave it empty if there is nothing."
HEAD = "Question"
GENERAL = "General"
STATUSES = ("Open", "Answered", "Applied")
LIMIT = 4000
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _now():
    return datetime.datetime.now().isoformat(timespec="minutes")


def norm(text):
    """A question's words with single spaces, one line per line typed; empty lines left out."""
    return "\n".join(" ".join(ln.split()) for ln in str(text or "").splitlines() if ln.strip())[:LIMIT]


def _all(rec):
    s = AP._store(rec)
    q = s.get("questions")
    if not isinstance(q, list):
        q = s["questions"] = []
    return q


def items(rec):
    """Every question, in the order they came in (Q-1 first)."""
    if rec is None:
        return []
    q = (rec.data.get(AP.KEY) or {}).get("questions") or []
    return sorted((x for x in q if isinstance(x, dict)), key=lambda x: x.get("n", 0))


def get(rec, qid):
    return next((x for x in items(rec) if x.get("id") == qid), None)


def code_of(q):
    return f"Q-{q.get('n', 0)}"


def counts(rec):
    out = {s: 0 for s in STATUSES}
    for q in items(rec):
        out[q.get("status", "Open")] = out.get(q.get("status", "Open"), 0) + 1
    return out


def waiting(rec):
    """Answers not yet gone out to the author who asked (Answered)."""
    return counts(rec)["Answered"]


def about_text(rec, q):
    """What a question is about, in words: "Storyboard SB-1, 1.1 Technical Approach", "Data call DC-2", "General"."""
    a = q.get("about") or ""
    if a.startswith("SB-"):
        return f"Storyboard {a}" + (f", {q['label']}" if q.get("label") else "")
    if a.startswith("DC-"):
        return f"Data call {a}" + (f", {q['label']}" if q.get("label") else "")
    if q.get("from") == "shred":                         # 4.112.0: asked in Shred, on a piece
        return "Shred" + (f", {q['label']}" if q.get("label") else "") + (f", for {q['section']}" if q.get("section") else "")
    return GENERAL


# ------------------------------------------------------------------ in the packet
def _row(prompt):
    return [[(BOX, {"bold": True}), ("\n" + prompt, {"color": AP.GRAY, "size": 18})], ""]


def task_box(d, code):
    """The box under a task, where its author asks: a table headed Question and the task's code (SB-1, DC-2), so the
    task's own table is as it was. It always goes out empty."""
    d.table([HEAD, code], [_row(PROMPT)], [2900, 6460])


def general_box(d):
    """The question box on Your assignment, for anything general."""
    d.table([HEAD, GENERAL], [_row(PROMPT_ALL)], [2900, 6460])


def riding(rec, name):
    """The answers that go out at the top of this author's next packet: their own questions, and the ones ticked for
    every author, each once (and again when the answer changed since)."""
    k = AP.key(name)
    return [q for q in items(rec) if q.get("answer") and q.get("status") in ("Answered", "Applied")
            and k not in (q.get("sent_to") or []) and (AP.key(q.get("author")) == k or q.get("everyone"))]


def answers_part(d, rec, name):
    """Writes "Answers to questions" at the top of a packet. Returns the ids written."""
    qs = riding(rec, name)
    if not qs:
        return []
    d.heading("Answers to questions", 2)
    k = AP.key(name)
    for q in qs:
        mine = AP.key(q.get("author")) == k
        who = "You asked" if mine else (f"{q['author']} asked" if q.get("author") else "An author asked")
        d.rich([(f"{who} ({about_text(rec, q)}): ", {"bold": True}), (q.get("text", ""), {})])
        d.rich([("Answer: ", {"bold": True, "color": AP.NAVY}), (q.get("answer", ""), {})])
    return [q["id"] for q in qs]


def went(rec, name, ids):
    """The answers written into a packet for this author have gone out: each is not sent to them again, and a question
    whose own author now has the answer is Applied."""
    k = AP.key(name)
    for q in _all(rec):
        if isinstance(q, dict) and q.get("id") in ids:
            if k not in q.setdefault("sent_to", []):
                q["sent_to"].append(k)
            if q.get("status") == "Answered" and (AP.key(q.get("author")) == k or not AP.key(q.get("author"))):
                q["status"] = "Applied"
                q["applied_at"] = _now()


def askers(rec):
    """{key: name} of authors with an answer of their own still to go out, so a packet can reach one who owes nothing."""
    return {AP.key(q["author"]): q["author"] for q in items(rec)
            if q.get("status") == "Answered" and q.get("answer") and AP.key(q.get("author"))
            and AP.key(q.get("author")) not in (q.get("sent_to") or [])}


# ------------------------------------------------------------------ coming back
def _cell_text(el):
    out = []
    for p in el.iter(_W + "p"):
        line = []
        for x in p.iter(_W + "t", _W + "br", _W + "tab"):
            line.append("\n" if x.tag == _W + "br" else "\t" if x.tag == _W + "tab" else (x.text or ""))
        out.append("".join(line))
    return "\n".join(out)


def read_tables(root):
    """[(about, text)] from a returned file's Question tables: the box under each storyboard task (about its SB code),
    under each data call (its DC code) and on Your assignment (about ''). An empty box is left out."""
    out = []
    for tbl in root.iter(_W + "tbl"):
        rows = tbl.findall(_W + "tr")
        first = rows[0].findall(_W + "tc") if rows else []
        if len(first) < 2:
            continue
        if norm(_cell_text(first[0])) != HEAD:
            continue
        code = (norm(_cell_text(first[1])).split() or [""])[0]
        code = code if code.startswith(("SB-", "DC-")) else ""
        for tr in rows[1:]:
            cells = tr.findall(_W + "tc")
            if len(cells) < 2:
                continue
            head = norm(_cell_text(cells[0]))
            if head == BOX or head.startswith(BOX + "\n") or head.startswith(BOX + " "):
                text = norm(_cell_text(cells[1]))
                if text:
                    out.append((code, text))
    return out


def _same(q, author, about, text):
    return AP.key(q.get("author")) == AP.key(author) and (q.get("about") or "") == about and \
        hashlib.sha256(norm(q.get("text")).encode("utf-8")).digest() == hashlib.sha256(text.encode("utf-8")).digest()


def apply_questions(rec, got, who=None, file=""):
    """Put a returned file's questions in the log. Returns {"added": [ids], "other": n}: other counts the questions of
    a packet this effort did not send to that author, which are left."""
    out = {"added": [], "other": 0}
    found = got.get("questions") or []
    if not found:
        return out
    props = got.get("props") or {}
    author = " ".join(str(props.get("Author") or "").split())
    packet = props.get("Stationkeeper") == AP.MARK
    if packet and not AP.sends(rec, author):
        out["other"] = len(found)
        return out
    import authorback as AB
    qs = _all(rec)
    for about, text in found:
        text = norm(text)
        if not text or any(_same(q, author, about, text) for q in qs if isinstance(q, dict)):
            continue
        label = ""
        if about.startswith("SB-"):
            label = AB.label_of(rec, about)
        elif about.startswith("DC-"):
            c = DC.by_code(rec, about)
            label = (c or {}).get("section", "")
        n = 1 + max([q.get("n", 0) for q in qs if isinstance(q, dict)] + [0])
        q = {"id": hashlib.sha256(f"{n}|{author}|{about}|{text}".encode("utf-8")).hexdigest()[:10], "n": n, "author": author,
             "about": about, "label": label, "text": text, "at": _now(), "file": file, "status": "Open", "answer": "",
             "everyone": False, "sent_to": []}
        qs.append(q)
        out["added"].append(q["id"])
    if out["added"]:
        rec.log("authors", f"Questions from authors read: {len(out['added'])}", who=who, save=True)
    return out


def from_shred(rec, text, ref="", sid="", doc="", who=None, author=None, section=""):
    """4.112.0 (SM1, his answer 9): a question for our team asked on a piece in Shred's menu. It joins the log as Open,
    From the person on this PC, about the piece's customer reference. SP3 (4.261.0): and the section of our response the
    piece is placed in (section), shown in the log; author: the name in Settings (else the Windows login). Returns its id
    ('' with no words)."""
    text = norm(text)
    if not text:
        return ""
    if author is None:
        try:
            import effort as E
            author = E.user_name() or ""
        except Exception:  # noqa: BLE001
            author = ""
    qs = _all(rec)
    if any(isinstance(q, dict) and q.get("sid") == sid and _same(q, author, "", text) for q in qs):
        return ""
    n = 1 + max([q.get("n", 0) for q in qs if isinstance(q, dict)] + [0])
    q = {"id": hashlib.sha256(f"{n}|{author}|shred|{sid}|{text}".encode("utf-8")).hexdigest()[:10], "n": n, "author": author,
         "about": "", "label": ref, "text": text[:LIMIT], "at": _now(), "file": doc, "status": "Open", "answer": "",
         "everyone": False, "sent_to": [], "from": "shred", "sid": sid, "section": " ".join(str(section or "").split())[:200]}
    qs.append(q)
    rec.log("authors", f"Question for our team, from Shred: Q-{n}", who=who, save=True)
    return q["id"]


# ------------------------------------------------------------------ answering
def answer(rec, qid, text, everyone=False, who=None):
    """Keep the answer to a question. With words it is Answered and rides out with the next packet; with none it is
    Open again. An answer changed after it went out goes out again. Returns whether anything changed."""
    q = next((x for x in _all(rec) if isinstance(x, dict) and x.get("id") == qid), None)
    if q is None:
        return False
    text = norm(text)
    everyone = bool(everyone) and bool(text)
    if text == (q.get("answer") or "") and everyone == bool(q.get("everyone")):
        return False
    if text != (q.get("answer") or ""):
        q["sent_to"] = []
        q["status"] = "Answered" if text else "Open"
        q["answered_at"] = _now() if text else ""
        q["by"] = who or ""
    q["answer"], q["everyone"] = text, everyone
    rec.log("authors", f"Question {code_of(q)}: {q['status'].lower()}", who=who)
    rec.save()
    return True


def line(rec):
    """The line above the log."""
    qs = items(rec)
    if not qs:
        return "No questions yet."
    c = counts(rec)
    s = f"{len(qs)} question" + ("" if len(qs) == 1 else "s") + f": {c['Open']} open"
    if c["Answered"]:
        s += f", {c['Answered']} answered and waiting to go out with the next packet"
    if c["Applied"]:
        s += f", {c['Applied']} applied"
    return s + "."
