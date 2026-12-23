"""4.182.0 (ER2): the Tasks, Meetings, Topics and Notes tabs of the effort's own workbook
(claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"; Nicholas's card answers of 2026-12-11:
"A row per meeting, a row per topic", and his rule of 12:03 MT: "I wanrt the excel files to allow someone to add things
to it from either it or the app itself and be inuitive to do so").

Each tab is one row a thing, with a hidden ID the app fills:
- Tasks: Title, Owner, Due date, Due time, Stage, Status, About, Notes. A title is enough.
- Meetings: Date, Start time, End time, Time zone, Title, Who came, Notes. A date and a title are enough.
- Topics: Meeting, Topic, Kind, Owner, Status, Points at. The topic and its meeting (the meeting's title, or its
  date and title as the drop-down offers) are enough.
- Notes: Note, Name, Topics, About, Who, When, Kind, Status, Answer, and Sent To, which the app fills. The note is enough.
A row with less is kept as typed and listed with what it lacks; nothing is made up for it.

A Tab says how its rows are read from the effort's record (items), read from a typed row (parse), written as cells
(cells) and put back into the record (into). scan_tab() and write_tab() read and write one tab of the workbook;
effortbook merges the rows as it does the Calendar's. openpyxl only. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, getpass, re

import effortcal as EC

TASKS, MEETINGS, TOPICS, NOTES = "Tasks", "Meetings", "Topics", "Notes"
LIMIT = 32000                                        # a cell holds 32,767 characters
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
DAY = "a day such as 12/15/2026"
TIME = "a time such as 2:00 PM or 14:00"
WHEN = "a day, or a day and a time, such as 12/15/2026 2:00 PM"
from meetings import KINDS as TOPIC_KINDS            # noqa: E402  4.187.3 (OV5): one list, the app's and the workbook's
NOTE_KINDS = ("Note", "Question")
NOTE_STATUS = ("Open", "Resolved")


def words(v, n=200):
    """One line of text from a cell."""
    if isinstance(v, datetime.datetime) and v.time() == datetime.time(0, 0):
        v = v.date()
    return " ".join(_CTRL.sub(" ", str(v if v is not None else "")).split())[:n]


def text(v, n=LIMIT):
    """Text of several lines from a cell: line ends made one kind, nothing a workbook cannot hold."""
    s = _CTRL.sub(" ", str(v if v is not None else "")).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(x.rstrip() for x in s.split("\n")).strip()[:n]


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def _list(ws):
    ws = [str(w) for w in ws]
    if not ws:
        return ""
    return ws[0] if len(ws) == 1 else ", ".join(ws[:-1]) + " or " + ws[-1]


def _pick(v, choices):
    low = words(v).casefold()
    return next((c for c in choices if c.casefold() == low), None)


def _date_cell(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]) if iso else None
    except ValueError:
        return iso


def _time_cell(hm):
    try:
        return datetime.time(int(hm[:2]), int(hm[3:5])) if hm else None
    except ValueError:
        return hm


def _now():
    return datetime.datetime.now().isoformat(timespec="minutes")


def _when(v):
    """A When cell as the app holds it ('2026-12-15T14:00'): (text, True); ("", True) for a blank; (None, False) when
    it cannot be told."""
    if isinstance(v, datetime.datetime):
        return (v + datetime.timedelta(seconds=30)).isoformat(timespec="minutes"), True
    if _blank(v):
        return "", True
    if isinstance(v, datetime.date):
        return v.isoformat() + "T00:00", True
    s = words(v)
    try:
        return datetime.datetime.fromisoformat(s).isoformat(timespec="minutes"), True
    except ValueError:
        pass
    d = EC.parse_date(s)
    if d is not None:
        return d.isoformat() + "T00:00", True
    first, _sp, rest = s.partition(" ")
    d, hm = EC.parse_date(first), EC.parse_time(rest)
    if d is None or not hm:
        return None, False
    return f"{d.isoformat()}T{hm}", True


def meeting_label(m):
    return f"{m['date']} {m['title']}".strip()


class Tab:
    name = key = table = ""
    cols = fields = wrap = ()
    one = "row"

    def sig(self, x):
        return tuple(str(x.get(f) or "") for f in self.fields)

    def full(self, x):
        """sig, and what the app alone fills in (4.183.0): a row is written again when either differs."""
        return self.sig(x) + tuple(x.get("filled") or ())

    def rules(self, ctx):
        """[(column, "date" | "time" | "list", what it accepts in words, the words of a list, refuse anything else)]."""
        return []

    def _count(self, rec, old, new, who, ctx):
        """Put the difference between two readings of the tab into the record. Returns [words] for the timeline."""
        was = {x["id"]: x for x in old}
        now = {x["id"]: x for x in new}
        add = chg = gone = 0
        for i, x in now.items():
            if i not in was:
                add += bool(self.add(rec, x, who, ctx))
            elif self.sig(was[i]) != self.sig(x):
                fields = [f for f in self.fields if str(was[i].get(f) or "") != str(x.get(f) or "")]
                chg += bool(self.change(rec, x, fields, who, ctx))
        for i in was:
            if i not in now:
                gone += bool(self.remove(rec, i))
        got = ", ".join(f"{n} {w}" for n, w in ((add, "added"), (chg, "changed"), (gone, "removed")) if n)
        return [f"{self.name.lower()}: {got}"] if got else []

    into = _count


# ------------------------------------------------------------------ Tasks
class _Tasks(Tab):
    name, key, table, one = TASKS, "tasks", "EffortTasks", "task"
    cols = ("Title", "Owner", "Due date", "Due time", "Stage", "Status", "About", "Notes")
    fields = ("title", "owner", "due", "stage", "status", "about", "notes")
    wrap = ("Notes",)

    def items(self, rec, ctx):
        import effortrec as R
        names = dict(ctx["stage_ids"])
        out = []
        for t in rec.data.get("tasks", []):
            if not isinstance(t, dict) or not t.get("id"):
                continue
            due = words(t.get("due"))
            w = R.parse_when(due)
            # a due date the app holds as words it cannot read as a day is not shown; the task keeps it until a day is typed
            due = "" if w is None else (w.isoformat(timespec="minutes") if "T" in due else w.date().isoformat())
            out.append({"id": t["id"], "title": words(t.get("title")), "owner": words(t.get("owner")), "due": due,
                        "stage": names.get(t.get("stage"), ""), "about": words(t.get("about")), "notes": text(t.get("notes")),
                        "status": t.get("status") if t.get("status") in R.TASK_STATUS else R.TASK_STATUS[0]})
        return out

    def parse(self, raw, ctx):
        import effortrec as R
        bad = []
        title = words(raw.get("Title"))
        if not title:
            bad.append(("Title", None, "a few words: what is to be done"))
        d = None
        if not _blank(raw.get("Due date")):
            d = EC.parse_date(raw.get("Due date"))
            if d is None:
                bad.append(("Due date", raw.get("Due date"), DAY))
        hm = EC.parse_time(raw.get("Due time"))
        if hm is None:
            bad.append(("Due time", raw.get("Due time"), TIME))
        elif hm and d is None and _blank(raw.get("Due date")):
            bad.append(("Due date", None, DAY + ", for the time typed"))
        stage = ""
        if not _blank(raw.get("Stage")):
            stage = _pick(raw.get("Stage"), ctx["stages"])
            if stage is None:
                bad.append(("Stage", raw.get("Stage"), _list(ctx["stages"])))
        status = R.TASK_STATUS[0]
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), R.TASK_STATUS)
            if status is None:
                bad.append(("Status", raw.get("Status"), _list(R.TASK_STATUS)))
        if bad:
            return None, bad
        due = d.isoformat() + (f"T{hm}" if hm else "") if d else ""
        return {"title": title, "owner": words(raw.get("Owner")), "due": due, "stage": stage, "status": status,
                "about": words(raw.get("About")), "notes": text(raw.get("Notes"))}, []

    def cells(self, x, ctx):
        due = x.get("due") or ""
        d = _date_cell(due)
        return [x["title"], x.get("owner") or None, d, _time_cell(due[11:16]) if isinstance(d, datetime.date) and len(due) > 10 else None,
                x.get("stage") or None, x.get("status") or None, x.get("about") or None, x.get("notes") or None]

    def order(self, x):
        return (x.get("status") == "Done", x.get("due") or "9999", x.get("title", "").casefold())

    def match(self, x):
        return (x["title"].casefold(), x.get("due") or "")

    def label(self, x):
        return x["title"]

    def rules(self, ctx):
        import effortrec as R
        out = [("Due date", "date", DAY, None, True), ("Due time", "time", TIME, None, True),
               ("Status", "list", _list(R.TASK_STATUS), tuple(R.TASK_STATUS), True)]
        if ctx["stages"]:
            out.append(("Stage", "list", _list(ctx["stages"]), tuple(ctx["stages"]), True))
        return out

    def _stage(self, rec, name, ctx):
        return next((i for i, n in ctx["stage_ids"] if n == name), "") if name else ""

    def add(self, rec, x, who, ctx):
        t = {"id": x["id"], "title": x["title"], "owner": x["owner"], "due": x["due"],
             "stage": self._stage(rec, x["stage"], ctx) or rec.data.get("stage", ""), "about": x["about"], "notes": x["notes"],
             "status": x["status"], "created": _now(), "by": ctx.get("by") or who or getpass.getuser(),
             "done": _now() if x["status"] == "Done" else ""}
        rec.data.setdefault("tasks", []).append(t)
        return True

    def change(self, rec, x, fields, who, ctx):
        t = rec.task(x["id"])
        if t is None:
            return False
        for f in fields:
            if f == "stage":
                t["stage"] = self._stage(rec, x["stage"], ctx)
            else:
                t[f] = x[f]
        if "status" in fields:
            t["done"] = _now() if t["status"] == "Done" else ""
        return True

    def remove(self, rec, i):
        n = len(rec.data.get("tasks", []))
        rec.data["tasks"] = [t for t in rec.data.get("tasks", []) if t.get("id") != i]
        return len(rec.data["tasks"]) < n


# ------------------------------------------------------------------ Meetings
class _Meetings(Tab):
    name, key, table, one = MEETINGS, "meetings", "EffortMeetings", "meeting"
    cols = ("Date", "Start time", "End time", "Time zone", "Title", "Who came", "Notes")
    fields = ("date", "start", "end", "zone", "title", "participants", "notes")
    wrap = ("Notes",)

    def items(self, rec, ctx):
        out = []
        for m in rec.data.get("meetings", []):
            if not isinstance(m, dict) or not m.get("id"):
                continue
            out.append({"id": m["id"], "date": words(m.get("date"), 10), "start": words(m.get("start"), 5),
                        "end": words(m.get("end"), 5), "zone": EC._zone(m.get("zone", "")), "title": words(m.get("title")),
                        "participants": ", ".join(words(p, 80) for p in m.get("participants") or [] if words(p, 80)),
                        "notes": text(m.get("notes"))})
        return out

    def parse(self, raw, ctx):
        import meetings as MT
        bad = []
        d = EC.parse_date(raw.get("Date"))
        if d is None:
            bad.append(("Date", raw.get("Date"), DAY))
        st, en = EC.parse_time(raw.get("Start time")), EC.parse_time(raw.get("End time"))
        if st is None:
            bad.append(("Start time", raw.get("Start time"), TIME))
        if en is None:
            bad.append(("End time", raw.get("End time"), TIME))
        title = words(raw.get("Title"))
        if not title:
            bad.append(("Title", None, "a few words: what the meeting is"))
        if bad:
            return None, bad
        return {"date": d.isoformat(), "start": st, "end": en, "zone": EC._zone(raw.get("Time zone")), "title": title,
                "participants": ", ".join(MT._names(text(raw.get("Who came")))), "notes": text(raw.get("Notes"))}, []

    def cells(self, x, ctx):
        return [_date_cell(x["date"]), _time_cell(x.get("start")), _time_cell(x.get("end")), x.get("zone") or None, x["title"],
                x.get("participants") or None, x.get("notes") or None]

    def order(self, x):
        return (x.get("date") or "", x.get("start") or "", x.get("title", "").casefold())

    def match(self, x):
        return (x["date"], x["title"].casefold())

    def label(self, x):
        return f"{x['title']}, {x['date']}"

    def rules(self, ctx):
        return [("Date", "date", DAY, None, True), ("Start time", "time", TIME, None, True), ("End time", "time", TIME, None, True)]

    @staticmethod
    def _details(x):
        return "Participants: " + x["participants"]

    def add(self, rec, x, who, ctx):
        import meetings as MT
        evs = rec.data.setdefault("events", [])
        taken = {m.get("event") for m in rec.data.get("meetings", [])}
        e = next((e for e in evs if e.get("kind") == "Meeting" and e.get("date") == x["date"] and e.get("id") not in taken
                  and words(e.get("title")).casefold() == x["title"].casefold()), None)
        if e is None:                                    # the meeting is on the effort's calendar too, as one made in the app is
            e = {"id": __import__("effortbookfile").new_id(), "kind": "Meeting", "date": x["date"], "start": x["start"],
                 "end": x["end"], "zone": x["zone"], "title": x["title"], "owner": "", "stage": "", "location": "",
                 "details": self._details(x), "source": "workbook"}
            evs.append(e)
            evs.sort(key=lambda v: (v.get("date", ""), v.get("start", "")))
        rec.data.setdefault("meetings", []).append(
            {"id": x["id"], "title": x["title"], "date": x["date"], "start": x["start"], "end": x["end"], "zone": x["zone"],
             "participants": MT._names(x["participants"]), "notes": x["notes"], "topics": [], "created": _now(),
             "by": ctx.get("by") or who or getpass.getuser(), "event": e["id"]})
        return True

    def change(self, rec, x, fields, who, ctx):
        import meetings as MT
        m = MT.get(rec, x["id"])
        if m is None:
            return False
        for f in fields:
            m[f] = MT._names(x[f]) if f == "participants" else x[f]
        e = next((e for e in rec.data.get("events", []) if m.get("event") and e.get("id") == m["event"]), None)
        if e is not None and set(fields) - {"notes"}:
            e.update(date=m["date"], start=m["start"], end=m["end"], zone=m["zone"], title=m["title"],
                     details="Participants: " + ", ".join(m["participants"]))
        return True

    def remove(self, rec, i):
        import meetings as MT
        m = MT.get(rec, i)
        if m is None:
            return False
        rec.data["meetings"] = [v for v in rec.data.get("meetings", []) if v.get("id") != i]
        if m.get("event"):
            rec.data["events"] = [e for e in rec.data.get("events", []) if e.get("id") != m["event"]]
        return True


# ------------------------------------------------------------------ Topics
class _Topics(Tab):
    name, key, table, one = TOPICS, "topics", "EffortTopics", "topic"
    cols = ("Meeting", "Topic", "Kind", "Owner", "Status", "Points at")
    fields = ("meeting", "text", "kind", "owner", "status", "target")
    wrap = ("Topic",)

    def items(self, rec, ctx):
        import meetings as MT
        out = []
        for m in rec.data.get("meetings", []):
            if not isinstance(m, dict) or not m.get("id"):
                continue
            for t in m.get("topics", []):
                if not t.get("id"):
                    continue
                out.append({"id": t["id"], "meeting": m["id"], "text": words(t.get("text"), 600),
                            "kind": t.get("kind") if t.get("kind") in TOPIC_KINDS else TOPIC_KINDS[0], "owner": words(t.get("owner"), 80),
                            "status": MT.STATUS_NAME.get(t.get("status"), MT.STATUS_NAME["open"]), "target": words(t.get("target"))})
        return out

    def parse(self, raw, ctx):
        import meetings as MT
        bad = []
        topic = words(raw.get("Topic"), 600)
        if not topic:
            bad.append(("Topic", None, "a few words: what is to be followed up"))
        kind = TOPIC_KINDS[0]
        if not _blank(raw.get("Kind")):
            kind = _pick(raw.get("Kind"), TOPIC_KINDS)
            if kind is None:
                bad.append(("Kind", raw.get("Kind"), _list(TOPIC_KINDS)))
        names = [n for _k, n in MT.STATUS]
        status = names[0]
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), names)
            if status is None:
                bad.append(("Status", raw.get("Status"), _list(names)))
        if bad:
            return None, bad
        return {"meeting": "", "typed": words(raw.get("Meeting")), "text": topic, "kind": kind, "owner": words(raw.get("Owner"), 80),
                "status": status, "target": words(raw.get("Points at"))}, []

    def cells(self, x, ctx):
        return [ctx["labels"].get(x.get("meeting")) or None, x["text"], x.get("kind") or None, x.get("owner") or None,
                x.get("status") or None, x.get("target") or None]

    def order(self, x):
        return ()

    def match(self, x):
        return (x.get("meeting") or "", x["text"].casefold())

    def label(self, x):
        return x["text"][:80]

    def rules(self, ctx):
        import meetings as MT
        names = tuple(n for _k, n in MT.STATUS)
        out = [("Kind", "list", _list(TOPIC_KINDS), TOPIC_KINDS, True), ("Status", "list", _list(names), names, True)]
        labels = tuple(dict.fromkeys(ctx["labels"].values()))
        if labels:                                       # offered, never enforced: a meeting typed a moment ago is not on the list yet
            out.append(("Meeting", "list", "a meeting on the Meetings tab: its title, or its date and title", labels, False))
        return out

    @staticmethod
    def _code(name):
        import meetings as MT
        return next((k for k, n in MT.STATUS if n == name), "open")

    def _at(self, rec, tid):
        for m in rec.data.get("meetings", []):
            for t in m.get("topics", []):
                if t.get("id") == tid:
                    return m, t
        return None, None

    def _status(self, t, name, who, ctx):
        t["status"] = self._code(name)
        t["by"], t["at"] = ("", "") if t["status"] == "open" else (ctx.get("by") or who or getpass.getuser(), _now())
        if t["status"] == "open":
            t["why"] = ""

    def add(self, rec, x, who, ctx):
        import meetings as MT
        m = MT.get(rec, x["meeting"])
        if m is None:
            return False
        t = {"id": x["id"], "text": x["text"], "owner": x["owner"], "target": x["target"], "kind": x["kind"], "status": "open",
             "by": "", "at": "", "why": "", "added": _now(), "added_by": ctx.get("by") or who or getpass.getuser()}
        self._status(t, x["status"], who, ctx)
        m.setdefault("topics", []).append(t)
        return True

    def change(self, rec, x, fields, who, ctx):
        import meetings as MT
        m, t = self._at(rec, x["id"])
        if t is None:
            return False
        for f in fields:
            if f in ("text", "owner", "target", "kind"):
                t[f] = x[f]
        if "status" in fields:
            self._status(t, x["status"], who, ctx)
        if "meeting" in fields:
            to = MT.get(rec, x["meeting"])
            if to is not None and to is not m:
                m["topics"] = [v for v in m.get("topics", []) if v.get("id") != x["id"]]
                to.setdefault("topics", []).append(t)
        return True

    def remove(self, rec, i):
        m, t = self._at(rec, i)
        if t is None:
            return False
        m["topics"] = [v for v in m.get("topics", []) if v.get("id") != i]
        return True


def place_topics(rows, meetings, known):
    """Each topic row's meeting, from what was typed in its Meeting cell: the label the drop-down offers (date and
    title), or the title alone when one meeting has it. A row the app already knows (known: {topic id: meeting id})
    keeps its meeting when the cell names none. A row whose meeting cannot be told is given back as one the app cannot
    use: [(row, what was typed)]."""
    by_label, by_title = {}, {}
    for m in meetings:
        by_label.setdefault(meeting_label(m).casefold(), m["id"])
        by_title.setdefault(m["title"].casefold(), []).append(m["id"])
    ids = {m["id"] for m in meetings}
    lost = []
    for r in rows:
        x = r.get("item")
        if x is None:
            continue
        typed = (x.get("typed") or "").casefold()
        hit = by_label.get(typed)
        if hit is None and len(by_title.get(typed, ())) == 1:
            hit = by_title[typed][0]
        if hit is None:
            d = EC.parse_date(typed.split(" ", 1)[0]) if typed else None
            if d is not None:                            # the date typed another way: 11/2/2026 Kickoff
                hit = by_label.get(f"{d.isoformat()} {typed.split(' ', 1)[1] if ' ' in typed else ''}".strip())
        if hit is None and known.get(r["id"]) in ids:
            hit = known[r["id"]]
        if hit is None:
            lost.append((r, x.get("typed") or ""))
            r["item"] = None
        else:
            x["meeting"] = hit
    return lost


# ------------------------------------------------------------------ Notes
class _Notes(Tab):
    name, key, table, one = NOTES, "notes", "EffortNotes", "note"
    cols = ("Note", "Name", "Topics", "About", "Who", "When", "Kind", "Status", "Answer", "Sent To")     # 4.330.0: Name, Topics, Sent To
    fields = ("text", "name", "topics", "label", "who", "at", "kind", "status", "answer")
    FILLED = ("Sent To",)                                 # the app's own: filled, never read
    wrap = ("Note", "Answer")

    def items(self, rec, ctx):
        import notetopics as NT
        import quicknote as QN
        out, look = [], NT.book(rec, None)
        for n in rec.data.get("notes", []):
            if not isinstance(n, dict) or not n.get("id"):
                continue
            q = bool(n.get("question"))
            out.append({"id": n["id"], "text": text(n.get("text")), "label": words(n.get("label")), "who": words(n.get("who"), 80),
                        "at": words(n.get("at"), 16), "kind": NOTE_KINDS[1] if q else NOTE_KINDS[0],
                        "status": "Resolved" if n.get("resolved") else ("Open" if q else ""), "answer": text(n.get("answer")),
                        "name": words(n.get("name")), "topics": ", ".join(t["name"] for t in NT.of(rec, None, n, look)),
                        "filled": [words(", ".join(w for _k, w in QN.placed(rec, n)), 600)]})
        return out

    def parse(self, raw, ctx):
        bad = []
        note = text(raw.get("Note"))
        if not note:
            bad.append(("Note", None, "the note, in your words"))
        at, ok = _when(raw.get("When"))
        if not ok:
            bad.append(("When", raw.get("When"), WHEN))
        kind = NOTE_KINDS[0]
        if not _blank(raw.get("Kind")):
            kind = _pick(raw.get("Kind"), NOTE_KINDS)
            if kind is None:
                bad.append(("Kind", raw.get("Kind"), _list(NOTE_KINDS)))
        status = ""
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), NOTE_STATUS)
            if status is None:
                bad.append(("Status", raw.get("Status"), _list(NOTE_STATUS)))
        if bad:
            return None, bad
        if kind == NOTE_KINDS[1]:
            status = status or "Open"
        elif status == "Open":
            status = ""
        return {"text": note, "label": words(raw.get("About")), "who": words(raw.get("Who"), 80), "at": at, "kind": kind,
                "status": status, "answer": text(raw.get("Answer")), "name": words(raw.get("Name")),
                "topics": ", ".join(words(t, 40) for t in text(raw.get("Topics")).replace(";", ",").replace("\n", ",").split(",") if words(t)),
                "filled": [words(raw.get("Sent To"), 600)]}, []

    def cells(self, x, ctx):
        at = None
        try:
            at = datetime.datetime.fromisoformat(x["at"]) if x.get("at") else None
        except ValueError:
            at = x["at"]
        return [x["text"], x.get("name") or None, x.get("topics") or None, x.get("label") or None, x.get("who") or None, at,
                x.get("kind") or None, x.get("status") or None, x.get("answer") or None, (x.get("filled") or [""])[0] or None]

    def order(self, x):
        return (x.get("at") or "9999",)

    def match(self, x):
        return (x["text"].casefold()[:200],)

    def label(self, x):
        return x["text"].split("\n")[0][:80]

    def rules(self, ctx):
        return [("Kind", "list", _list(NOTE_KINDS), NOTE_KINDS, True), ("Status", "list", _list(NOTE_STATUS), NOTE_STATUS, True)]

    @staticmethod
    def _resolved(n, status, who, ctx):
        if status == "Resolved" and not n.get("resolved"):
            n["resolved"] = f"{datetime.date.today().isoformat()} {ctx.get('by') or who or getpass.getuser()}"
        elif status != "Resolved":
            n["resolved"] = ""

    @staticmethod
    def _topics(rec, n, x):
        """4.330.0: topics by their names; one nobody has is the effort's own from here."""
        import notetopics as NT
        n["topics"] = NT.named(rec, x.get("topics"))
        NT.remember(rec, n["topics"], NT.book(rec, None))

    def add(self, rec, x, who, ctx):
        n = {"id": x["id"], "at": x["at"] or _now(), "who": x["who"] or ctx.get("by") or who or getpass.getuser(), "on": "effort",
             "on_id": "", "label": x["label"], "text": x["text"], "question": x["kind"] == NOTE_KINDS[1], "resolved": "",
             "stage": rec.data.get("stage", "")}
        if x["answer"]:
            n["answer"] = x["answer"]
        n["name"] = x.get("name") or ""
        self._topics(rec, n, x)
        self._resolved(n, x["status"], who, ctx)
        rec.data.setdefault("notes", []).append(n)
        return True

    def change(self, rec, x, fields, who, ctx):
        n = next((v for v in rec.data.get("notes", []) if v.get("id") == x["id"]), None)
        if n is None:
            return False
        done = False
        for f in fields:
            if f in ("text", "who", "at"):
                if x[f]:                                 # a cell emptied says nothing: the note keeps what it had
                    n[f] = x[f]
                    done = True
            elif f in ("label", "answer", "name"):
                n[f] = x[f]
                done = True
            elif f == "topics":
                self._topics(rec, n, x)
                done = True
            elif f == "kind":
                n["question"] = x["kind"] == NOTE_KINDS[1]
                done = True
        if "status" in fields or "kind" in fields:
            was = n.get("resolved")
            self._resolved(n, x["status"], who, ctx)
            done = done or was != n.get("resolved")
        return done

    def remove(self, rec, i):
        n = len(rec.data.get("notes", []))
        rec.data["notes"] = [v for v in rec.data.get("notes", []) if v.get("id") != i]
        return len(rec.data["notes"]) < n


TABS = (_Tasks(), _Meetings(), _Topics(), _Notes())
BY_KEY = {t.key: t for t in TABS}
KEYS = tuple(t.key for t in TABS)
README = (
    "Tasks tab: one row a task. To add one, type its title in the first empty row under the table; the app fills the rest "
    "(a blank Status reads as Not started). In the app: Tasks, Add a task.",
    "Meetings tab: one row a meeting, its notes in one cell (Alt+Enter starts a new line). A date and a title are enough.",
    "Topics tab: one row for each action, decision or topic a meeting raised. Type the topic and pick its meeting; "
    "the meeting's title is enough when you have just typed the meeting.",
    "Notes tab: one row a note or a question. The note is enough; the app fills who and when. Topics: names with commas between; Sent To is the app's.",
)


def context(stage_ids=(), meetings=(), by=""):
    """What the tabs need to read and write: the stages [(id, name)], the meetings' labels, who last saved the workbook."""
    return {"stage_ids": list(stage_ids), "stages": list(dict.fromkeys(n for _i, n in stage_ids)),
            "labels": {m["id"]: meeting_label(m) for m in meetings}, "by": by}


# ------------------------------------------------------------------ one tab of the workbook
def scan_tab(ws, tab, ctx):
    """{"has", "rows": [{"row", "id", "raw", "item" (None for a row the app cannot use)}], "own": [columns],
    "kept_ids": set, "refused": [cell, as bookguard lists one]}."""
    out = {"has": False, "rows": [], "own": [], "kept_ids": set(), "refused": []}
    rows = [list(r) for r in ws.iter_rows(values_only=True)] if ws is not None else []
    low = [c.casefold() for c in tab.cols]
    start = next((i for i, r in enumerate(rows[:6]) if len({words(h).casefold() for h in r} & set(low)) >= 2), None)
    if start is None:
        return out
    out["has"] = True
    names, seen = [], set()
    for h in rows[start]:
        h = words(h)
        k = h.casefold()
        h = "ID" if k == "id" else (tab.cols[low.index(k)] if k in low else h)
        names.append("" if h in seen and (h == "ID" or h in tab.cols) else h)   # a column named twice: the first one counts
        seen.add(h)
    out["own"] = [h for h in names if h and h != "ID" and h not in tab.cols]
    for n, r in enumerate(rows[start + 1:], start + 2):
        raw = {h: v for h, v in zip(names, r) if h}
        if all(_blank(v) for h, v in raw.items() if h != "ID"):
            continue
        rid = words(raw.get("ID"))
        item, bad = tab.parse(raw, ctx)
        if item is not None:
            item["id"] = rid
        else:
            refuse(out, tab, n, rid, raw, bad)
        out["rows"].append({"row": n, "id": rid, "raw": raw, "item": item})
    return out


def refuse(out, tab, n, rid, raw, bad):
    col = getattr(tab, "name_col", "") or ("Topic" if tab is BY_KEY.get("topics") else tab.cols[0])   # 4.187.0: a tab names its row
    name = words(raw.get(col), 80)
    for col, v, allowed in bad:
        typed = "" if _blank(v) else words(v, 200)
        out["refused"].append({"tab": tab.name, "row": n, "column": col, "typed": typed, "raw": typed, "allowed": allowed, "name": name})
    if rid:
        out["kept_ids"].add(rid)


def write_tab(wb, tab, items, old, ctx, index=None):
    """Write the tab new from the app's rows. A column of the person's own keeps its cells; a row the app could not
    use is left as it was typed, at the bottom. Returns the sheet."""
    import effortbookfile as F
    ws = F._fresh(wb, tab.name, index, getattr(tab, "old", ()))
    header = ["ID"] + list(tab.cols) + list(old["own"])
    ws.append(header)
    by_id, loose = {}, []
    for r in old["rows"]:
        if r["item"] is None:
            continue
        if r["id"] and r["id"] not in by_id:
            by_id[r["id"]] = r
        else:
            loose.append(r)                              # typed without an ID: found again by what it says
    for x in sorted(items, key=tab.order):
        if x["id"] in old["kept_ids"]:
            continue
        o = by_id.get(x["id"])
        if o is None and old["own"]:
            o = next((r for r in loose if tab.match(r["item"]) == tab.match(x)), None)
            if o is not None:
                loose.remove(o)
        o = o or {"raw": {}}
        ws.append([x["id"]] + tab.cells(x, ctx) + [o["raw"].get(h) for h in old["own"]])
    for r in old["rows"]:
        if r["item"] is None:
            ws.append([r["raw"].get(h) for h in header])
    F._dress(ws, header, wrap=tab.wrap)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            if isinstance(c.value, datetime.datetime):
                c.number_format = "m/d/yyyy h:mm AM/PM"
            elif isinstance(c.value, datetime.date):
                c.number_format = "m/d/yyyy"
            elif isinstance(c.value, datetime.time):
                c.number_format = "h:mm AM/PM"
            elif isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"                        # words, never a formula
    ws.column_dimensions["A"].hidden = True
    F._table(ws, tab.table, header)
    return ws
