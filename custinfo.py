"""Customer information: one place, typed or captured (4.75.0; Nicholas 2026-11-24 16:00 and 16:01, in
claude/stationkeeper-shred-structure-and-customer-facts-direction-2026-11-24.md, steps S3 and S4). The facts about the
customer and the buy that a team looks up again and again, each with a hint for where it usually is. Every fact can be
typed on the Customer information page or captured in Shred (More > Customer info); a captured one keeps where it came
from. A filled fact is never replaced silently: a capture that differs returns {"ask": ...} and changes nothing until
the person says Replace. Typing on the page is the person's own change.

Kept in the effort's record as "customer_facts" ({label: {"value", "how", "by", "on", "source"}}); a fact not there
reads from the older Effort details spots of the same label (Contract type, NAICS, ...), so nothing captured before is
lost. Contacts are the record's own contacts, with a role. Form block numbers are hints only (form revisions vary).
Rules only (No AI); nothing leaves the PC. Standard library only.

4.78.0 (E1 of claude/stationkeeper-effort-settings-direction-2026-11-25.md): Customer, Solicitation number and Proposal
due are one value each, shown and changed on Customer information and on Effort Settings alike. The value lives where the
rest of the app already reads it (the effort list's client and solicitation; the record's due date and zone); the
customer_facts entry keeps only who typed or captured it and from where. Pass the effort list as effort= to read and
write the two that live in it; without it they read as before."""
import datetime
import re

GROUPS = (
    ("Who the customer is", (
        ("Customer", "Also on Effort Settings: the one value"),
        ("Department", ""),
        ("Agency or sub-agency", ""),
        ("Buying office", "Issued by: SF 33 block 7, SF 1449 block 9, SF 30 block 6"),
        ("Buying office address", "Issued by: SF 33 block 7, SF 1449 block 9"),
        ("Office that manages the contract", "Administered by: SF 1449 block 16, SF 30 block 7"),
        ("Paying office", "SF 1449 block 18a"),
        ("Program office or end user", ""))),
    ("What is being bought", (
        ("Solicitation number", "SF 33 block 3, SF 1449 block 5"),
        ("Solicitation type", "RFP, RFQ, RFI, IFB, BAA, CSO, white paper call"),
        ("Issue date", ""),
        ("NAICS", "With its size standard"),
        ("Set-aside", "Often SF 1449 block 10"),
        ("Contract type", ""),
        ("Period of performance", "Section F"),
        ("Place of performance", ""),
        ("Security clearance", "The level, and the DD 254"))),
    ("When and where", (
        ("Proposal due", "Date, time and time zone: SF 33 block 9, SF 1449 block 8"),
        ("Questions due", ""),
        ("Submit to", "SF 33 block 8, Section L"),
        ("Deliver to", "SF 1449 block 15"))),
)
LABELS = tuple(lab for _g, rows in GROUPS for lab, _h in rows)
HINT = {lab: h for _g, rows in GROUPS for lab, h in rows}
SHARED = ("Customer", "Solicitation number", "Proposal due")    # 4.78.0: one value each, here and on Effort Settings
_LIST_ATTR = {"Customer": "client", "Solicitation number": "solicitation"}
ROLES = ("Contracting Officer", "Contract Specialist", "Technical POC / COR", "Program Manager (customer)", "Questions go to")


def _clean(v, n=400):
    return " ".join(str(v or "").split())[:n]


def _same(a, b):
    return _clean(a).casefold() == _clean(b).casefold()


def _store(rec):
    return rec.data.setdefault("customer_facts", {})


def _live(rec, label, effort=None):
    """4.78.0: a shared fact's value where the app keeps it; None when it cannot be read here (no effort list given)."""
    if label == "Proposal due":
        import effortrec as R
        due = rec.data.get("due", "") or ""
        return R.due_text(due, rec.data.get("zone", "")) if due else ""
    if label in _LIST_ATTR and effort is not None:
        return _clean(getattr(effort, _LIST_ATTR[label], "") or "")
    return None


def fact(rec, label, effort=None):
    """{"value", "how", "by", "on", "source"} for one fact; an older Effort details spot of the same label reads as typed.
    4.78.0: a shared fact reads its one value; who and where it came from show only while that value is still theirs."""
    if label in SHARED:
        live = _live(rec, label, effort)
        if live is not None:
            f = dict((rec.data.get("customer_facts") or {}).get(label) or {})
            if live and f.get("value") and _same(f["value"], live):
                f["value"] = live
                return f
            return {"value": live, "how": "typed" if live else "", "by": "", "on": "", "source": {}}
    f = (rec.data.get("customer_facts") or {}).get(label)
    if f and f.get("value"):
        return dict(f)
    for x in (rec.data.get("identity") or {}).get("fields", []) or []:
        if _same(x.get("label"), label) and x.get("value"):
            return {"value": x["value"], "how": "typed", "by": "", "on": "", "source": {}}
    return {"value": "", "how": "", "by": "", "on": "", "source": {}}


def where(f):
    """How a fact says where it came from: "typed by <name>, <date>", or "<document>, page 1"."""
    if not f.get("value"):
        return ""
    if f.get("how") == "captured":
        s = f.get("source") or {}
        bits = [x for x in (s.get("doc", ""), ("page " + str(s["page"])) if s.get("page") else "", s.get("loc", "")) if x]
        return ", ".join(bits) or "captured in Shred"
    by = ", ".join(x for x in (("by " + f["by"]) if f.get("by") else "", f.get("on", "")) if x)
    return ("typed " + by).strip() if by else "typed"


def _write_shared(rec, label, value, effort, put, who):
    """4.78.0: put a shared fact's value where the app keeps it. Returns None when kept, else why not ("not understood",
    "locked")."""
    if label == "Proposal due":
        import effortrec as R
        if not value:
            if rec.data.get("due"):
                rec.set_due("", "", who=who or None)
            return None
        iso, zone = R.parse_due_text(value)
        if not iso:
            return "not understood"
        if iso != rec.data.get("due", "") or zone != rec.data.get("zone", ""):
            rec.set_due(iso, zone, who=who or None)
        return None
    if effort is None:
        return None
    attr = _LIST_ATTR[label]
    if (getattr(effort, attr, "") or "") == value:
        return None
    setattr(effort, attr, value)
    try:
        effort.pending = True
        effort.save()
    except Exception:  # noqa: BLE001  (the list open in Excel)
        return "locked"
    if put is not None:
        try:
            put(effort)
        except Exception:  # noqa: BLE001
            pass
    return None


def set_fact(rec, label, value, how="typed", who="", source=None, replace=None, effort=None, put=None):
    """Fill a fact. Returns "set", "same" (nothing to change), "cleared", or {"ask": the fact it holds} when it is
    filled with something else and replace is None: nothing changes until the caller comes back with replace=True
    (replace=False leaves it). Typing passes replace=True.
    4.78.0: a shared fact (SHARED) is written where the app keeps it; effort= is the effort list (Customer, Solicitation
    number) and put(effort) tells the effort registry. It can also return "not understood" (a due date with no date in
    it) or "locked" (the effort list open in Excel); nothing changes then."""
    label, value = _clean(label, 80), _clean(value)
    if not label:
        return "same"
    cur = fact(rec, label, effort)
    if label in SHARED and _live(rec, label, effort) is not None:
        if label == "Proposal due" and value:
            import effortrec as R
            iso, zone = R.parse_due_text(value)
            if not iso:
                return "not understood"
            value = R.due_text(iso, zone)
        if not value and not cur["value"]:
            return "same"
        if value and cur["value"] and _same(cur["value"], value):
            return "same"
        if value and cur["value"] and replace is None:
            return {"ask": cur}
        if value and cur["value"] and replace is False:
            return "same"
        why = _write_shared(rec, label, value, effort, put, who)
        if why:
            return why
        if not value:
            _store(rec)[label] = {"value": "", "how": "", "by": "", "on": "", "source": {}}
            rec.log("effort", f"Customer profile: {label} cleared", who=who or None, save=True)
            return "cleared"
        src = {k: _clean((source or {}).get(k), 200) for k in ("doc", "page", "loc", "sid") if (source or {}).get(k)}
        _store(rec)[label] = {"value": _live(rec, label, effort) or value, "how": "captured" if how == "captured" else "typed",
                              "by": _clean(who, 80), "on": datetime.date.today().isoformat(), "source": src}
        if label == "Proposal due":                    # set_due has already written it to Effort Activity
            rec.save()
        else:
            rec.log("effort", f"{label} {'captured' if how == 'captured' else 'typed'}: {value}", who=who or None, save=True)
        return "set"
    if not value:
        if not cur["value"]:
            return "same"
        _store(rec)[label] = {"value": "", "how": "", "by": "", "on": "", "source": {}}
        rec.log("effort", f"Customer profile: {label} cleared", who=who or None, save=True)
        return "cleared"
    if cur["value"] and _same(cur["value"], value):
        return "same"
    if cur["value"] and replace is None:
        return {"ask": cur}
    if cur["value"] and replace is False:
        return "same"
    src = {k: _clean((source or {}).get(k), 200) for k in ("doc", "page", "loc", "sid") if (source or {}).get(k)}
    _store(rec)[label] = {"value": value, "how": "captured" if how == "captured" else "typed", "by": _clean(who, 80),
                          "on": datetime.date.today().isoformat(), "source": src}
    rec.log("effort", f"Customer profile: {label} {'captured' if how == 'captured' else 'typed'}", who=who or None, save=True)
    return "set"


def rows(rec, effort=None):
    """Every fact for the page, in order: [{"group", "label", "value", "from", "hint", "how"}]."""
    out = []
    for g, items in GROUPS:
        for lab, hint in items:
            f = fact(rec, lab, effort)
            out.append({"group": g, "label": lab, "value": f["value"], "from": where(f), "hint": hint, "how": f.get("how", "")})
    return out


def filled(rec, effort=None):
    return sum(1 for r in rows(rec, effort) if r["value"])


_CAP = r"[A-Z][\w&'-]*(?:\.(?=\S))?"                 # a point only inside a short form (U.S.), never a sentence's end
_DEPT = re.compile(r"\b((?:U\.\s?S\.\s+)?Department\s+of\s+(?:the\s+)?" + _CAP + r"(?:(?:\s+(?:and|of|the|for|&))*\s+" + _CAP + r")*)")
_DEPT_SAID = re.compile(r"\bDepartment\s*:\s*([^.;,()]{3,120})", re.I)


def department(text):
    """SP1 (4.261.0; Shred walk 1, item 5): the department's name in a sentence ("Department of Range Safety"), or ''."""
    t = _clean(text, 600)
    m = _DEPT_SAID.search(t)
    if m:
        return m.group(1).strip()
    m = _DEPT.search(t)
    return m.group(1).rstrip(".") if m else ""


def guess(label, text):
    """The value a piece's words give for a fact: the older detail reading where it knows the label, else the words.
    SP1 (4.261.0): Department is trimmed to the department's name when the words name one."""
    text = _clean(text, 600)
    if label == "Department" and department(text):
        return department(text)
    try:
        import custfocus as F
        lab, val = F.detail_guess(text)
        if val and _same(lab, label):
            return _clean(val)
    except Exception:  # noqa: BLE001
        pass
    return text[:300]


# ------------------------------------------------------------------ contacts, with a role
def contacts(rec):
    """[{"id", "role", "name", "title", "org", "email", "phone", "from"}] for the page."""
    out = []
    for c in rec.data.get("contacts", []) or []:
        srcs = [s for lst in (c.get("field_sources") or {}).values() for s in lst] + list(c.get("sources") or [])
        s = srcs[0] if srcs and isinstance(srcs[0], dict) else {}
        frm = ", ".join(x for x in (s.get("doc", ""), ("page " + str(s["page"])) if s.get("page") else "") if x)
        out.append({"id": c.get("id", ""), "role": c.get("role", ""), "name": c.get("name", ""), "title": c.get("title", ""),
                    "org": c.get("org", ""), "email": c.get("email", ""), "phone": c.get("phone", ""),
                    "from": frm or (("typed by " + c["who"]) if c.get("who") else "typed")})
    return out


def set_role(rec, cid, role, who=""):
    c = rec.contact(cid)
    if c is None or c.get("role", "") == _clean(role, 60):
        return False
    c["role"] = _clean(role, 60)
    rec.log("effort", f"Customer profile: {c.get('name') or 'a contact'} is {c['role'] or 'no role'}", who=who or None, save=True)
    return True


def add_contact(rec, name, role="", title="", org="", email="", phone="", who=""):
    """A contact typed on the page. Returns its id, or None with no name."""
    import contactcard as CC
    if not _clean(name):
        return None
    card = CC.blank()
    card.update({"name": _clean(name, 120), "title": _clean(title, 120), "org": _clean(org, 160)})
    card["email"] = [{"label": "Main", "value": _clean(email, 160), "source": {}}] if _clean(email) else []
    card["phone"] = [{"label": "Main", "value": _clean(phone, 60), "source": {}}] if _clean(phone) else []
    cid = CC.save_card(rec, card, who=who or None)
    if cid and role:
        set_role(rec, cid, role, who)
    return cid


def change_contact(rec, cid, name="", role="", title="", org="", email="", phone="", who=""):
    """What a person typed over a contact (4.327.0): each value given is the value now, an empty one is cleared, and a
    changed one no longer says a document it did not come from. A contact's further e-mails and phones stay. True when
    something changed; a name is needed."""
    import contactcard as CC
    c = rec.contact(cid)
    if c is None or not _clean(name):
        return False
    many = CC._lists(c)
    changed = []
    for f, v, n in (("name", name, 120), ("title", title, 120), ("org", org, 160)):
        if _clean(v) != _clean(c.get(f)):              # one longer than a typed one may be stays whole until it is changed
            c[f] = _clean(v, n); c["field_sources"].pop(f, None); changed.append(f)
    for f, v, n in (("email", email, 160), ("phone", phone, 60)):
        v = _clean(v, n)
        if v == (c.get(f) or ""):
            continue
        first = many[f][0] if many[f] else {"label": "Main"}
        many[f][:1] = [{"label": first.get("label") or "Main", "value": v, "source": None}] if v else []
        changed.append(f)
    CC._mirror(c)
    if changed:
        rec.log("customer", f"Contact updated: {c['name']} ({', '.join(CC.NAMES[f].lower() for f in changed)})", who=who or None, save=True)
    return set_role(rec, cid, role, who) or bool(changed)


# ------------------------------------------------------------------ the profile (4.327.0, OS-2)
HEAD = ("Customer", "Department", "Agency or sub-agency", "Buying office")       # large, at the top; every other fact is a row
SECTIONS = (
    ("The buy", ("Solicitation number", "Solicitation type", "Issue date", "Contract type", "NAICS", "Set-aside", "Period of performance",
                 "Place of performance", "Security clearance")),
    ("Dates and delivery", ("Proposal due", "Questions due", "Submit to", "Deliver to")),
    ("Their other offices", ("Buying office address", "Office that manages the contract", "Paying office", "Program office or end user")),
)
# What in the app reads a fact. Nothing here means only the profile, the effort workbook and the backup's copy have it.
USES = {
    "Customer": "Author files, reports and lists",
    "Solicitation number": "Word headers and covers",
    "Proposal due": "Countdown, calendar, author files",
    "Questions due": "Calendar",
    "Contract type": "Author files", "Period of performance": "Author files", "Place of performance": "Author files", "Security clearance": "Author files",
    "Submit to": "Submission Check", "Deliver to": "Submission Check",
}
PACKET = ("Contract type", "Period of performance", "Place of performance", "Security clearance")      # 4.328.0 (OS-3): what an author's file says too


def profile(rec, effort=None):
    """The customer as a profile: {"head": rows, "number", "about", "sections": [(title, rows)], "missing": rows}. A row is
    {"label", "value", "from", "hint", "uses"}. An empty fact is only in "missing"; a section with none filled is left out."""
    import saydate as SD
    by = {r["label"]: {"label": r["label"], "value": r["value"], "from": r["from"] if r["how"] == "captured" else SD.words(r["from"]),
                       "hint": r["hint"], "uses": USES.get(r["label"], "")} for r in rows(rec, effort)}
    if not by["Proposal due"]["value"]:                       # 4.312.0 (G3): the documents' own date until somebody sets one
        import duedate as DD
        d = DD.of(rec)
        if d.iso:
            by["Proposal due"].update({"value": DD.say(d.iso, d.zone), "from": ", ".join(x for x in (d.doc, DD.READ if d.read else "") if x)})
    full = lambda labels: [by[x] for x in labels if by[x]["value"]]
    kind, issued = by["Solicitation type"]["value"], by["Issue date"]["value"]
    order = HEAD + tuple(x for _t, labels in SECTIONS for x in labels)
    return {"head": full(HEAD), "number": by["Solicitation number"]["value"],
            "about": ", ".join(x for x in (kind, ("issued " + issued) if issued else "") if x),
            "sections": [(t, full(labels)) for t, labels in SECTIONS if full(labels)], "missing": [by[x] for x in order if not by[x]["value"]]}


def delivery(rec):
    """What Submission Check asks a person to confirm: [{"label", "value", "from", "hint"}], Submit to always, Deliver to
    when it is filled in."""
    import saydate as SD
    out = []
    for lab in ("Submit to", "Deliver to"):
        f = fact(rec, lab)
        if f["value"] or lab == "Submit to":
            out.append({"label": lab, "value": f["value"], "from": where(f) if f.get("how") == "captured" else SD.words(where(f)), "hint": HINT[lab]})
    return out


def stressed(rec):
    """What they stress: the hot buttons marked in Shred, [(words, where)]."""
    import custfocus as F
    return [(h.get("text", ""), ", ".join(x for x in (h.get("doc", ""), h.get("loc", "")) if x)) for h in F.hot_buttons(rec) if h.get("text")]


# ------------------------------------------------------------------ the card on Where Things Stand (4.326.0, OS-1)
ASK = ("Questions go to", "Contracting Officer", "Contract Specialist")     # who a question goes to: the first of these there is


def questions_to(rec):
    """The contact questions go to, or None: the one with that role, else the contracting officer, else the specialist."""
    people = contacts(rec)
    return next((c for role in ASK for c in people if c["name"] and _has(c["role"], role)), None)


def _has(said, role):
    """A person can hold two: "Contracting Officer, questions go to"."""
    return any(_same(x, role) for x in _clean(said).split(","))


def card(rec, effort=None):
    """{"name", "rows": [(label, value)]}: the customer at a glance. An empty fact is no row. The person shows under
    Questions go to only when somebody gave them that role; else under their own."""
    v = lambda label: fact(rec, label, effort)["value"]
    rows = [("Solicitation", ", ".join(x for x in (v("Solicitation number"), v("Solicitation type")) if x)), ("Contract type", v("Contract type"))]
    c = questions_to(rec)
    if c is not None:
        rows.append((next(r for r in ASK if _has(c["role"], r)), "\n".join(x for x in (c["name"], c["email"] or c["phone"]) if x)))
    rows.append(("Submit to", v("Submit to")))
    return {"name": v("Customer"), "rows": [(a, b) for a, b in rows if b]}
