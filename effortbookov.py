"""4.187.0 (ER6): the rest of Overview in the effort's own workbook
(claude/stationkeeper-overview-direction.md, "ER6: the rest of Overview in the effort workbook"; Nicholas's "OK" of
2026-12-13 12:11 MT to the checklist and ER6 as drafted; his words of 07:04 UTC: "If someone needs to fill in info from
the excel first, wouldnt it be best to have every possible tab with a place for every possible thing in it").

Seven tabs, one row a thing, each with a hidden ID the app fills, beside the ones effortbooktabs and effortbookacr write:
- Customer: one row a fact of Customer information (Fact, Value; From and Where to look are the app's). Customer,
  Solicitation number and Proposal due are on the Effort tab, as they are one value each. A row taken out comes back:
  emptying Value clears a fact.
- Customer people: Name, Role, Title, Organization, Email, Phone. A name (or an e-mail or phone) is enough.
- Team: Name, Role. A name is enough; the name is the row's ID, as a term is on the Acronyms tab.
- Data calls: What we need is enough; Code (DC-1 ...) is the app's.
- Customer Q&A: a question or the customer's wording is enough; No. is the app's (the order they are sent in).
- Deliverables: a name is enough; a row taken out goes where the app's Remove puts it, so it can be put back.
- Wall of Truth: what and its value are enough; Last confirmed is the app's. Only this effort's truths; the team's wall
  stays with the app.
A row with less is kept as typed and listed with what it lacks; nothing is made up for it. Since 4.187.2 (OV4) a row
deleted in Excel is held (effortbookhold) until the proposal manager puts it back or removes it; removed, a data call,
a question, a truth or a person is kept whole in the effort's record ("removed_in_excel", with who saved the workbook
and when), so nothing is lost.
openpyxl is not imported here. Rules only (No AI); nothing leaves the PC; no Qt."""
import copy, datetime, getpass

import effortcal as EC
from effortbooktabs import Tab, _blank, _date_cell, _list, _now, _pick, text, words

DAY = "a day such as 12/15/2026"
REMOVED = "removed_in_excel"


def _who(who, ctx):
    return ctx.get("by") or who or getpass.getuser()


def _day(v):
    """A day the app holds as text ('2026-11-20'), as the workbook shows it: '' when it is not a day."""
    d = EC.parse_date(words(v)[:10]) if words(v) else None
    return d.isoformat() if d else ""


def _keep(rec, tab, item, who, ctx):
    rec.data.setdefault(REMOVED, []).append({"tab": tab, "at": _now(), "by": _who(who, ctx), "item": copy.deepcopy(item)})


class _Row(Tab):
    FILLED = ()                                          # the app's own columns: filled, never read
    name_col = ""

    def _filled(self, raw):
        return [words(raw.get(c)) for c in self.FILLED]

    def into(self, rec, old, new, who, ctx):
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
                gone += bool(self.drop(rec, i, who, ctx))
        got = ", ".join(f"{n} {w}" for n, w in ((add, "added"), (chg, "changed"), (gone, "removed")) if n)
        return [f"{self.name.lower()}: {got}"] if got else []

    def remove(self, rec, i):
        return self.drop(rec, i, None, {})


# ------------------------------------------------------------------ Customer (facts)
class _CustFacts(_Row):
    name, key, table, one = "Customer", "custfacts", "EffortCustomer", "fact"
    cols = ("Fact", "Value", "From", "Where to look")
    fields = ("label", "value")
    FILLED = ("From", "Where to look")
    wrap = ("Value",)

    @staticmethod
    def labels():
        import custinfo as CI
        return [lab for lab in CI.LABELS if lab not in CI.SHARED]

    def items(self, rec, ctx):
        import custinfo as CI
        out = []
        for lab in self.labels():
            f = CI.fact(rec, lab)
            out.append({"id": lab, "label": lab, "value": words(f["value"], 400), "filled": [CI.where(f), CI.HINT.get(lab, "")]})
        return out

    def parse(self, raw, ctx):
        import custinfo as CI
        typed = words(raw.get("Fact"), 80)
        lab = _pick(typed, self.labels())
        if lab is None:
            where = "on the Effort tab" if _pick(typed, CI.SHARED) else "one of the facts listed on Allowed values"
            return None, [("Fact", raw.get("Fact"), f"a fact of Customer information: {where}")]
        return {"label": lab, "value": words(raw.get("Value"), 400), "filled": self._filled(raw)}, []

    def cells(self, x, ctx):
        f = x.get("filled") or ["", ""]
        return [x["label"], x.get("value") or None, f[0] or None, f[1] or None]

    def order(self, x):
        labs = self.labels()
        return (labs.index(x["label"]) if x["label"] in labs else len(labs),)

    def match(self, x):
        return (x["label"].casefold(),)

    def label(self, x):
        return x["label"]

    def rules(self, ctx):
        labs = tuple(self.labels())
        return [("Fact", "list", "a fact of Customer information", labs, True)]

    def add(self, rec, x, who, ctx):
        return self.change(rec, x, ["value"], who, ctx)

    def change(self, rec, x, fields, who, ctx):
        import custinfo as CI
        if "value" not in fields or words(CI.fact(rec, x["label"])["value"], 400) == x["value"]:
            return False
        store = rec.data.setdefault("customer_facts", {})
        if x["value"]:
            store[x["label"]] = {"value": x["value"], "how": "typed", "by": words(_who(who, ctx), 80),
                                 "on": datetime.date.today().isoformat(), "source": {}}
        else:                                            # cleared: an older Effort details spot of the same name goes too
            store[x["label"]] = {"value": "", "how": "", "by": "", "on": "", "source": {}}
            ident = rec.data.get("identity") or {}
            ident["fields"] = [f for f in ident.get("fields", []) or [] if not CI._same(f.get("label"), x["label"])]
        return True

    def drop(self, rec, i, who, ctx):
        return False                                     # a fact stays; its row is written back


# ------------------------------------------------------------------ Customer people
class _People(_Row):
    name, key, table, one = "Customer people", "contacts", "EffortCustomerPeople", "person"
    cols = ("Name", "Role", "Title", "Organization", "Email", "Phone")
    fields = ("name", "role", "title", "org", "email", "phone")

    def items(self, rec, ctx):
        import contactcard as CC
        out = []
        for c in rec.data.get("contacts", []) or []:
            if not isinstance(c, dict) or not c.get("id"):
                continue
            first = {f: (CC.values(c, f) or [{"value": ""}])[0]["value"] for f in ("email", "phone")}
            out.append({"id": c["id"], "name": words(c.get("name"), 120), "role": words(c.get("role"), 60), "title": words(c.get("title"), 120),
                        "org": words(c.get("org"), 160), "email": words(first["email"], 160), "phone": words(first["phone"], 60)})
        return out

    def parse(self, raw, ctx):
        x = {"name": words(raw.get("Name"), 120), "role": words(raw.get("Role"), 60), "title": words(raw.get("Title"), 120),
             "org": words(raw.get("Organization"), 160), "email": words(raw.get("Email"), 160), "phone": words(raw.get("Phone"), 60)}
        if not (x["name"] or x["email"] or x["phone"]):  # a contact captured in Shred can have an e-mail and no name
            return None, [("Name", None, "the person's name, or their e-mail or phone")]
        return x, []

    def cells(self, x, ctx):
        return [x.get(f) or None for f in self.fields]

    def order(self, x):
        return ()

    def match(self, x):
        return ((x["name"] or x["email"] or x["phone"]).casefold(),)

    def label(self, x):
        return x["name"] or x["email"] or x["phone"]

    def rules(self, ctx):
        import custinfo as CI
        return [("Role", "list", "a role such as " + _list(CI.ROLES) + ", or your own words", tuple(CI.ROLES), False)]

    @staticmethod
    def _first(c, f, v):
        import contactcard as CC
        CC._lists(c)
        lst = c["multi"][f]
        if v and lst:
            lst[0]["value"] = v
        elif v:
            lst.append({"label": "Main", "value": v, "source": None})
        elif lst:
            lst.pop(0)
        CC._mirror(c)

    def add(self, rec, x, who, ctx):
        c = {"id": x["id"], "name": x["name"], "title": x["title"], "org": x["org"], "email": "", "phone": "", "address": "",
             "other": [], "sources": [], "at": _now(), "who": _who(who, ctx), "role": x["role"]}
        for f in ("email", "phone"):
            self._first(c, f, x[f])
        rec.data.setdefault("contacts", []).append(c)
        return True

    def change(self, rec, x, fields, who, ctx):
        c = rec.contact(x["id"])
        if c is None:
            return False
        for f in fields:
            if f in ("email", "phone"):
                self._first(c, f, x[f])
            elif f != "name" or x[f]:
                c[f] = x[f]
        return True

    def drop(self, rec, i, who, ctx):
        c = rec.contact(i)
        if c is None:
            return False
        _keep(rec, self.name, c, who, ctx)
        rec.data["contacts"] = [v for v in rec.data.get("contacts", []) if v.get("id") != i]
        return True


# ------------------------------------------------------------------ Team
class _Team(_Row):
    name, key, table, one = "Effort Response Team", "team", "EffortTeam", "person"
    old = ("Team",)              # 4.257.0 (his words 2026-12-20 "Actually Effort Response Team"): a Team tab is still read
    cols = ("Name", "Role")
    fields = ("name", "role")

    def items(self, rec, ctx):
        return [{"id": m["name"], "name": words(m["name"], 120), "role": words(m.get("role"), 120)}
                for m in rec.data.get("team", []) or [] if isinstance(m, dict) and m.get("name")]

    def parse(self, raw, ctx):
        name = words(raw.get("Name"), 120)
        if not name:
            return None, [("Name", None, "the person's name")]
        return {"name": name, "role": words(raw.get("Role"), 120)}, []

    def cells(self, x, ctx):
        return [x["name"], x.get("role") or None]

    def order(self, x):
        return ()

    def match(self, x):
        return (x["name"].casefold(),)

    def label(self, x):
        return x["name"]

    @staticmethod
    def _find(rec, name):
        return next((m for m in rec.data.get("team", []) or [] if m.get("name", "").casefold() == (name or "").casefold()), None)

    def add(self, rec, x, who, ctx):
        m = self._find(rec, x["name"])
        if m is not None:
            if m.get("role", "") == x["role"]:
                return False
            m["role"] = x["role"]
            return True
        rec.data.setdefault("team", []).append({"name": x["name"], "role": x["role"]})
        return True

    def change(self, rec, x, fields, who, ctx):
        m = self._find(rec, x["id"])
        if m is None:
            return False
        if "name" in fields and (self._find(rec, x["name"]) in (None, m)):
            m["name"] = x["name"]
        if "role" in fields:
            m["role"] = x["role"]
        return True

    def drop(self, rec, i, who, ctx):
        m = self._find(rec, i)
        if m is None:
            return False
        rec.data["team"] = [v for v in rec.data.get("team", []) if v is not m]
        return True


# ------------------------------------------------------------------ Data calls
class _DataCalls(_Row):
    name, key, table, one = "Data calls", "datacalls", "EffortDataCalls", "data call"
    cols = ("Code", "What we need", "For section", "Requirement", "How much", "Example", "Owner", "Due", "Status", "Answer", "Note")
    fields = ("question", "section", "req", "words", "example", "owner", "due", "status", "answer", "note")
    FILLED = ("Code",)
    wrap = ("What we need", "Example", "Answer")
    name_col = "What we need"

    def items(self, rec, ctx):
        import datacalls as DC
        out = []
        for c in DC.items(rec):
            if not c.get("id"):
                continue
            out.append({"id": c["id"], "question": text(c.get("question")), "section": words(c.get("section")), "req": text(c.get("req")),
                        "words": words(c.get("words"), 80), "example": text(c.get("example")), "owner": words(c.get("owner"), 80),
                        "due": _day(c.get("due")), "status": c.get("status") if c.get("status") in DC.STATUSES else DC.STATUSES[0],
                        "answer": text(c.get("answer")), "note": text(c.get("note")), "filled": [DC.code_of(c)], "num": c.get("num", 0)})
        return out

    def parse(self, raw, ctx):
        import datacalls as DC
        bad = []
        q = text(raw.get("What we need"))
        if not q:
            bad.append(("What we need", None, "a few words: what the proposal needs from this person"))
        due = ""
        if not _blank(raw.get("Due")):
            d = EC.parse_date(raw.get("Due"))
            if d is None:
                bad.append(("Due", raw.get("Due"), DAY))
            else:
                due = d.isoformat()
        status = DC.STATUSES[0]
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), DC.STATUSES)
            if status is None:
                bad.append(("Status", raw.get("Status"), _list(DC.STATUSES)))
        if bad:
            return None, bad
        return {"question": q, "section": words(raw.get("For section")), "req": text(raw.get("Requirement")),
                "words": words(raw.get("How much"), 80), "example": text(raw.get("Example")), "owner": words(raw.get("Owner"), 80),
                "due": due, "status": status, "answer": text(raw.get("Answer")), "note": text(raw.get("Note")),
                "filled": self._filled(raw)}, []

    def cells(self, x, ctx):
        return [(x.get("filled") or [""])[0] or None, x["question"], x.get("section") or None, x.get("req") or None,
                x.get("words") or None, x.get("example") or None, x.get("owner") or None, _date_cell(x.get("due")),
                x.get("status") or None, x.get("answer") or None, x.get("note") or None]

    def order(self, x):
        return (x.get("num") or 1 << 30,)

    def match(self, x):
        return (x["question"].casefold()[:200],)

    def label(self, x):
        return x["question"].split("\n")[0][:80]

    def rules(self, ctx):
        import datacalls as DC
        return [("Due", "date", DAY, None, True), ("Status", "list", _list(DC.STATUSES), tuple(DC.STATUSES), True)]

    @staticmethod
    def _status(c, v, who, ctx):
        if v == c.get("status"):
            return
        c.setdefault("history", []).append({"status": v, "was": c.get("status", ""), "who": _who(who, ctx), "at": _now()})
        c["status"] = v

    def add(self, rec, x, who, ctx):
        import datacalls as DC
        num = 1 + max([c.get("num", 0) for c in DC.items(rec)] + [0])
        c = {"id": x["id"], "num": num, "status": "Draft", "who": _who(who, ctx), "at": _now(), "history": []}
        c.update({f: x[f] for f in self.fields if f != "status"})
        rec.data.setdefault(DC.KEY, []).append(c)
        self._status(c, x["status"], who, ctx)
        if c["answer"] and c["status"] in ("Draft", "Sent"):
            self._status(c, "Answered", who, ctx)
        return True

    def change(self, rec, x, fields, who, ctx):
        import datacalls as DC
        c = DC.get(rec, x["id"])
        if c is None:
            return False
        for f in fields:
            if f == "status":
                self._status(c, x[f], who, ctx)
            else:
                c[f] = x[f]
        if "answer" in fields and x["answer"] and c.get("status") in ("Draft", "Sent"):
            self._status(c, "Answered", who, ctx)
        return True

    def drop(self, rec, i, who, ctx):
        import datacalls as DC
        c = DC.get(rec, i)
        if c is None:
            return False
        _keep(rec, self.name, c, who, ctx)
        rec.data[DC.KEY] = [v for v in rec.data.get(DC.KEY, []) if v.get("id") != i]
        return True


# ------------------------------------------------------------------ Customer Q&A
class _CustQA(_Row):
    name, key, table, one = "Customer Q&A", "custqa", "EffortCustomerQA", "question"
    cols = ("No.", "Question", "RFP text", "Document", "Section", "Page", "Paragraph", "Category", "Status", "Owner", "Answer",
            "Answer came in", "Note")
    fields = ("question", "quote", "doc", "section", "page", "para", "category", "status", "owner", "answer", "answer_doc", "note")
    FILLED = ("No.",)
    wrap = ("Question", "RFP text", "Answer")
    name_col = "Question"

    def items(self, rec, ctx):
        import custqa as QA
        out = []
        for q in QA.items(rec):
            if not q.get("id"):
                continue
            out.append({"id": q["id"], "question": text(q.get("question")), "quote": text(q.get("quote")), "doc": words(q.get("doc")),
                        "section": words(q.get("section"), 120), "page": words(q.get("page"), 20), "para": words(q.get("para"), 20),
                        "category": q.get("category") if q.get("category") in QA.CATEGORIES else "Other",
                        "status": q.get("status") if q.get("status") in QA.STATUSES else QA.STATUSES[0], "owner": words(q.get("owner"), 80),
                        "answer": text(q.get("answer")), "answer_doc": words(q.get("answer_doc")), "note": text(q.get("note")),
                        "filled": [str(q.get("n") or "")], "n": q.get("n", 0)})
        return out

    def parse(self, raw, ctx):
        import custqa as QA
        bad = []
        q, quote = text(raw.get("Question")), text(raw.get("RFP text"))
        if not q and not quote:
            bad.append(("Question", None, "our question, or the customer's wording in RFP text"))
        cat = "Other"
        if not _blank(raw.get("Category")):
            cat = _pick(raw.get("Category"), QA.CATEGORIES)
            if cat is None:
                bad.append(("Category", raw.get("Category"), _list(QA.CATEGORIES)))
        status = QA.STATUSES[0]
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), QA.STATUSES)
            if status is None:
                bad.append(("Status", raw.get("Status"), _list(QA.STATUSES)))
        if bad:
            return None, bad
        return {"question": q, "quote": quote, "doc": words(raw.get("Document")), "section": words(raw.get("Section"), 120),
                "page": words(raw.get("Page"), 20), "para": words(raw.get("Paragraph"), 20), "category": cat, "status": status,
                "owner": words(raw.get("Owner"), 80), "answer": text(raw.get("Answer")), "answer_doc": words(raw.get("Answer came in")),
                "note": text(raw.get("Note")), "filled": self._filled(raw)}, []

    def cells(self, x, ctx):
        n = (x.get("filled") or [""])[0]
        return [int(n) if str(n).isdigit() else (n or None)] + [x.get(f) or None for f in self.fields]

    def order(self, x):
        return (x.get("n") or 1 << 30,)

    def match(self, x):
        return ((x["question"] or x["quote"]).casefold()[:200],)

    def label(self, x):
        return (x["question"] or x["quote"]).split("\n")[0][:80]

    def rules(self, ctx):
        import custqa as QA
        return [("Category", "list", _list(QA.CATEGORIES), tuple(QA.CATEGORIES), True),
                ("Status", "list", _list(QA.STATUSES), tuple(QA.STATUSES), True)]

    @staticmethod
    def _status(q, v, who, ctx):
        if v == q.get("status"):
            return
        q.setdefault("history", []).append({"status": v, "was": q.get("status", ""), "who": _who(who, ctx), "at": _now()})
        q["status"] = v
        if v == "Submitted" and not q.get("submitted"):
            q["submitted"] = _now()[:10]

    def add(self, rec, x, who, ctx):
        import custqa as QA
        q = {"id": x["id"], "n": len(QA.items(rec)) + 1, "status": "Draft", "sid": "", "who": _who(who, ctx), "at": _now(), "history": []}
        q.update({f: x[f] for f in self.fields if f != "status"})
        q["to_review"] = bool(q["answer"])                   # 4.321.0 (QA-2)
        rec.data.setdefault(QA.KEY, []).append(q)
        self._status(q, x["status"], who, ctx)
        if q["answer"] and q["status"] != "Answered":
            self._status(q, "Answered", who, ctx)
        return True

    def change(self, rec, x, fields, who, ctx):
        import custqa as QA
        q = QA.get(rec, x["id"])
        if q is None:
            return False
        for f in fields:
            if f == "status":
                self._status(q, x[f], who, ctx)
            else:
                q[f] = x[f]
        if "answer" in fields:                               # 4.321.0 (QA-2): typed in Excel, reviewed in the app
            q["to_review"] = bool(x["answer"])
        if "answer" in fields and x["answer"] and q.get("status") != "Answered":
            self._status(q, "Answered", who, ctx)
        return True

    def drop(self, rec, i, who, ctx):
        import custqa as QA
        q = QA.get(rec, i)
        if q is None:
            return False
        _keep(rec, self.name, q, who, ctx)
        rec.data[QA.KEY] = [v for v in rec.data.get(QA.KEY, []) if v.get("id") != i]
        QA._renumber(rec)
        return True


# ------------------------------------------------------------------ Deliverables
class _Deliverables(_Row):
    name, key, table, one = "Deliverables", "deliverables", "EffortDeliverables", "deliverable"
    cols = ("Name", "Kind", "Owner", "Status", "Due", "Format", "Page limit", "Done (%)", "Notes")
    fields = ("name", "kind", "owner", "status", "due", "format", "limit", "progress", "notes")
    wrap = ("Notes",)

    def items(self, rec, ctx):
        import deliverables as DV
        out = []
        for d in DV.items(rec):
            if not isinstance(d, dict) or not d.get("id"):
                continue
            p = d.get("progress")
            out.append({"id": d["id"], "name": words(d.get("name")), "kind": d.get("kind") if d.get("kind") in DV.KINDS else "Other",
                        "owner": words(d.get("owner")), "status": d.get("status") if d.get("status") in DV.STATUSES else DV.STATUSES[0],
                        "due": _day(d.get("due")), "format": words(d.get("format")), "limit": words(d.get("limit")),
                        "progress": "" if p in (None, "") else str(p), "notes": text(d.get("notes"))})
        return out

    @staticmethod
    def _pct(v):
        if _blank(v):
            return ""
        try:
            f = float(str(v).strip().rstrip("%"))
        except ValueError:
            return None
        if isinstance(v, float) and 0 < f <= 10 and not f.is_integer():   # a percent cell holds 0.4 for 40%, 1.5 for 150%
            f *= 100
        if not 0 <= f <= 100:                            # OP6 (4.261.0): 150 is refused and listed, not cut to 100
            return None
        return str(int(round(f)))

    def parse(self, raw, ctx):
        import deliverables as DV
        bad = []
        name = words(raw.get("Name"))
        if not name:
            bad.append(("Name", None, "the deliverable's name, such as Volume I Technical"))
        kind = DV.kind_of(name)
        if not _blank(raw.get("Kind")):
            kind = _pick(raw.get("Kind"), DV.KINDS)
            if kind is None:
                bad.append(("Kind", raw.get("Kind"), _list(DV.KINDS)))
        status = DV.STATUSES[0]
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), DV.STATUSES)
            if status is None:
                bad.append(("Status", raw.get("Status"), _list(DV.STATUSES)))
        due = ""
        if not _blank(raw.get("Due")):
            d = EC.parse_date(raw.get("Due"))
            if d is None:
                bad.append(("Due", raw.get("Due"), DAY))
            else:
                due = d.isoformat()
        pct = self._pct(raw.get("Done (%)"))
        if pct is None:
            bad.append(("Done (%)", raw.get("Done (%)"), "a number from 0 to 100"))
        if bad:
            return None, bad
        return {"name": name, "kind": kind, "owner": words(raw.get("Owner")), "status": status, "due": due,
                "format": words(raw.get("Format")), "limit": words(raw.get("Page limit")), "progress": pct, "notes": text(raw.get("Notes"))}, []

    def cells(self, x, ctx):
        p = x.get("progress")
        return [x["name"], x.get("kind") or None, x.get("owner") or None, x.get("status") or None, _date_cell(x.get("due")),
                x.get("format") or None, x.get("limit") or None, int(p) if str(p or "").isdigit() else None, x.get("notes") or None]

    def order(self, x):
        return ()

    def match(self, x):
        return (x["name"].casefold(),)

    def label(self, x):
        return x["name"]

    def rules(self, ctx):
        import deliverables as DV
        return [("Kind", "list", _list(DV.KINDS), tuple(DV.KINDS), True), ("Status", "list", _list(DV.STATUSES), tuple(DV.STATUSES), True),
                ("Due", "date", DAY, None, True)]

    @staticmethod
    def _set(d, f, v):
        d[f] = (int(v) if v else 0) if f == "progress" else v

    def add(self, rec, x, who, ctx):
        import deliverables as DV
        d = {"id": x["id"], "req_key": "", "doc_id": "", "form_version": "", "file": "", "stages_done": {}, "created": _now(),
             "by": _who(who, ctx)}
        for f in self.fields:
            if f != "progress" or x[f]:
                self._set(d, f, x[f])
        DV.items(rec).append(d)
        return True

    def change(self, rec, x, fields, who, ctx):
        import deliverables as DV
        d = DV.get(rec, x["id"])
        if d is None:
            return False
        for f in fields:
            self._set(d, f, x[f])
        return True

    def drop(self, rec, i, who, ctx):
        import deliverables as DV
        d = DV.get(rec, i)
        if d is None:
            return False
        kept = dict(d, removed=_now(), removed_by=_who(who, ctx), board_place=DV.items(rec).index(d))
        DV.items(rec).remove(d)
        rec.data.setdefault("deliverables_removed", []).append(kept)
        return True


# ------------------------------------------------------------------ Wall of Truth (the effort's own)
class _Truths(_Row):
    name, key, table, one = "Wall of Truth", "truths", "EffortTruths", "truth"
    cols = ("What", "Value", "Kind", "Appears beside", "Wrong forms", "Owner", "Source", "Notes", "Last confirmed")
    fields = ("label", "value", "kind", "context", "wrong", "owner", "source", "notes")
    FILLED = ("Last confirmed",)
    wrap = ("Notes",)

    def items(self, rec, ctx):
        import walloftruth as WT
        out = []
        for t in WT.items(rec):
            if not t.get("id"):
                continue
            out.append({"id": t["id"], "label": words(t.get("label"), 160), "value": words(t.get("value"), 300),
                        "kind": t.get("kind") if t.get("kind") in WT.KINDS else "Fact", "context": ", ".join(WT._list(t.get("context"))),
                        "wrong": ", ".join(WT._list(t.get("wrong"))), "owner": words(t.get("owner"), 120), "source": words(t.get("source"), 300),
                        "notes": words(t.get("notes"), 600), "filled": [_day(t.get("confirmed"))], "order": t.get("order", 0)})
        return out

    def parse(self, raw, ctx):
        import walloftruth as WT
        bad = []
        label, value = words(raw.get("What"), 160), words(raw.get("Value"), 300)
        if not label:
            bad.append(("What", None, "what the fact is, such as Cleared staff"))
        if not value:
            bad.append(("Value", None, "its one approved value"))
        kind = "Number" if WT.reads_as_number(value) else "Fact"     # OP6 (4.261.0): "24/7" is a fact, not a number
        if not _blank(raw.get("Kind")):
            kind = _pick(raw.get("Kind"), WT.KINDS)
            if kind is None:
                bad.append(("Kind", raw.get("Kind"), _list(WT.KINDS)))
        if bad:
            return None, bad
        return {"label": label, "value": value, "kind": kind, "context": ", ".join(WT._list(text(raw.get("Appears beside")))),
                "wrong": ", ".join(WT._list(text(raw.get("Wrong forms")))), "owner": words(raw.get("Owner"), 120),
                "source": words(raw.get("Source"), 300), "notes": words(raw.get("Notes"), 600), "filled": self._filled(raw)}, []

    def cells(self, x, ctx):
        return [x.get(f) or None for f in self.fields] + [_date_cell((x.get("filled") or [""])[0])]

    def order(self, x):
        return (x.get("order") or 1 << 30,)

    def match(self, x):
        return (x["label"].casefold(),)

    def label(self, x):
        return x["label"]

    def rules(self, ctx):
        import walloftruth as WT
        return [("Kind", "list", _list(WT.KINDS), tuple(WT.KINDS), True)]

    def add(self, rec, x, who, ctx):
        import walloftruth as WT
        ts = rec.data.setdefault("truths", [])
        t = WT._new(x["label"], x["value"], x["kind"], WT._list(x["context"]) or [x["label"].lower()], WT._list(x["wrong"]), x["owner"],
                    x["source"], x["notes"], _who(who, ctx))
        t["id"] = x["id"]
        t["order"] = 1 + max([v.get("order", 0) for v in ts] or [0])
        ts.append(t)
        return True

    def change(self, rec, x, fields, who, ctx):
        import walloftruth as WT
        t = WT.get(rec, x["id"])
        if t is None:
            return False
        done = False
        for f in fields:
            v = WT._list(x[f]) if f in ("context", "wrong") else x[f]
            if f in ("label", "value") and not v:
                continue
            if f == "value" and v != t.get("value"):
                t.setdefault("old", []).append({"value": t.get("value", ""), "until": _now(), "who": _who(who, ctx)})
                t["confirmed"] = datetime.date.today().isoformat()
            t[f] = v
            done = True
        return done

    def drop(self, rec, i, who, ctx):
        import walloftruth as WT
        t = WT.get(rec, i)
        if t is None:
            return False
        _keep(rec, self.name, t, who, ctx)
        rec.data["truths"] = [v for v in rec.data.get("truths", []) if v.get("id") != i]
        return True


TABS = (_CustFacts(), _People(), _Team(), _DataCalls(), _CustQA(), _Deliverables(), _Truths())
KEYS = tuple(t.key for t in TABS)
README = (
    "Customer tab: one row a fact about the customer and the buy. Type in Value; From and Where to look are the app's. "
    "Customer, Solicitation number and the due date are on the Effort tab. In the app: Overview, Customer information.",
    "Customer people tab: one row a person at the customer. A name, or an e-mail or phone, is enough; pick a role or type your own.",
    "Effort Response Team tab: one row a person on our team, with their role on this effort. A name is enough.",
    "Data calls tab: one row a data call. What we need is enough; the app fills the code (DC-1, DC-2 ...) and a Draft status.",
    "Customer Q&A tab: one row a question for the customer, in the order they will be sent. A question, or the customer's "
    "wording in RFP text, is enough; the app fills the number. An answer typed here is reviewed in the app (Customer Q&A, Answers), "
    "where the other companies' questions and answers are too.",
    "Deliverables tab: one row a deliverable. A name is enough; the app reads its kind from the name.",
    "Wall of Truth tab: this effort's facts and the one way to write them. What and Value are enough. The team's wall stays in the app.",
    "A row deleted from these tabs, or from Calendar, Tasks, Meetings, Topics or Notes, stays in the effort and waits for the "
    "proposal manager, who puts it back or removes it (in the app: Overview, the Calendar card).",
)
