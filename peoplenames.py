"""The people an effort already names (4.382.0, NC-1; open item 313; his card of 2027-01-01, "Names already in the effort"): the
Resumes tab, Customer contacts, the Response Team and the Author List names that show in this effort. There is no list of its
own. namecheck.py takes these as the right spellings, and effortdata.py writes them for Word.

rows(config_dir, ws, effort_name) -> [{"name", "from"}] a row for each way a name is written, "from" the lists that write it so
says(rows) -> those rows with one name once, for a list given by hand (tests/names_cases.py)
Only the name and where it is from: no e-mail, phone, role or resume text. A resume with no name on it gives none, because its
file's name is no person's. Rules only (No AI); no Qt; nothing leaves the PC."""
import diag
import namecheck as NC

RESUMES, CUSTOMER, TEAM, AUTHORS = "Resumes", "Customer contacts", "the Response Team", "the Author List"


def _resumes(ws):
    import resumecheck as RC
    return [RC.named(f)[0] for f in RC.Store(ws).files]


def says(rows):
    got = {}
    for r in rows:
        n = NC.person(r["name"])
        if n is None:
            continue
        g = got.setdefault(n["key"], {"name": n["text"], "caps": n["caps"], "from": []})
        if g["caps"] and not n["caps"]:
            g.update(name=n["text"], caps=False)
        if r["from"] not in g["from"]:
            g["from"].append(r["from"])
    return [{"name": g["name"], "from": NC.lists(g["from"])} for g in got.values()]


def rows(config_dir, ws, effort_name=""):
    if ws is None or not getattr(ws, "root", None):
        return []
    import authorlist as AL
    import custinfo as CI
    import effortrec as R
    out, rec = [], []

    def record():
        if not rec:
            rec.append(R.Record(ws.root))
        return rec[0]

    for where, get in ((RESUMES, lambda: _resumes(ws)), (CUSTOMER, lambda: [c["name"] for c in CI.contacts(record())]),
                       (TEAM, lambda: [m.get("name") for m in record().data.get("team") or [] if isinstance(m, dict)]),
                       (AUTHORS, lambda: AL.load(config_dir).for_effort(effort_name) if config_dir else [])):
        try:
            out += [{"name": n, "from": where} for n in get() if n]
        except Exception:  # noqa: BLE001  one list that can't be read: the others still count
            diag.swallowed()
    return says(out)
