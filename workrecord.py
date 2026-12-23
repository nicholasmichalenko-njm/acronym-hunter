"""The effort's one record of work (4.298.0, BD-A of claude/stationkeeper-where-things-stand-direction.md): for each job, on
each document, at a named draft: which lines of its "Complete means" list are done, the counts, and who ticked a by-eye
line and when. The tools write it and (from BD-B and BD-C) the line in each tool and the board read it, so they cannot
disagree. Copy Review's answers are kept here too, by their words (techanswers.py), one list per document.

Kept in work_record.json in the effort's working folder:
    docs {document: {"name", "answers": [{rule, sig, near, n, of, st, draft, label, at, by, made, target}]}}
    jobs {job: {document: {draft: {"no", "label", "file", "at", "by", "level", "total", "seen", "lines": {line: {"done", "at", "by",
          and its counts}}}}}}
An earlier draft's record is never changed by a later one. A file that cannot be read now, or that a newer version wrote,
is never written over (the work holds in this window and is written when it can be); a damaged one is kept beside the new
one as work_record.damaged-<time>.json.

where(ws, path) -> place: the document and the draft a file is. On Documents: that document and version, by its label
there. Not on Documents: files with one name but for its version words are one document, and each file its own draft.
Rules only (No AI); no Qt; nothing leaves the PC."""
import contextlib, copy, datetime, json, os, re, time

FILE = "work_record.json"
FORMAT = 1
_NUMBERED = re.compile(r"(?<![a-z])draft[\s_.-]*(?:no\.?\s*)?\d{1,3}(?![a-z0-9])|\s-\sedited\s.*$", re.I)


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _loose(name):
    import docversions as DVS
    base = os.path.splitext(os.path.basename(name))[0]
    return "file:" + (DVS.stem(_NUMBERED.sub(" ", base) + ".docx") or base.casefold())


def where(ws, path):
    """{"doc", "name", "draft", "label", "file", "order", "ids", "loose"} for a draft's file."""
    import docversions as DVS
    import draftvols as DVL
    file = os.path.basename(path)
    try:
        sha = DVS.sha256_cached(path)
    except OSError:
        sha = ""
    loose = _loose(file)
    out = {"doc": loose, "name": file, "draft": sha[:16] or file, "label": file, "file": file, "order": [], "ids": {}, "loose": loose}
    lib = DVL._library(ws)
    got = (lib.find_source(path) or (lib.find_sha(sha) if sha else None)) if lib is not None else None
    if got:
        d, v = got
        out.update(doc=d["id"], name=d.get("name") or file, draft=v["id"], label=v.get("label") or file,
                   order=[x["id"] for x in d["versions"]],
                   ids={str(x.get("sha256") or "")[:16]: x["id"] for x in d["versions"] if x.get("sha256")})
    return out


class Record:
    def __init__(self, ws, wait=0.3):
        self.path = ws.p(FILE) if ws is not None else None
        self.wait, self.held = wait, []                # held: changes not written yet, put back on after each reading
        self.data, self.saved, self._many = {}, True, None
        self.load()

    # ------------------------------------------------------------ the file
    def _read(self):
        """(data, may it be written)"""
        blank = {"format": FORMAT, "docs": {}, "jobs": {}}
        if self.path is None:
            return self.data or blank, False
        for i in range(4):
            try:
                with open(self.path, encoding="utf-8") as f:
                    d = json.load(f)
                if not isinstance(d, dict) or not isinstance(d.get("docs", {}), dict) or not isinstance(d.get("jobs", {}), dict):
                    raise ValueError("not a work record")
                for k in ("docs", "jobs"):
                    d.setdefault(k, {})
                return d, int(d.get("format") or 0) <= FORMAT
            except FileNotFoundError:
                return blank, True
            except (ValueError, TypeError):
                return blank, self._set_aside()
            except OSError:                              # OneDrive or a scanner holds it for a moment
                if i < 3:
                    time.sleep(self.wait)
        return blank, False

    def _set_aside(self):
        base = os.path.join(os.path.dirname(self.path), f"work_record.damaged-{datetime.datetime.now():%Y%m%d-%H%M%S}")
        try:
            n = 1
            while os.path.exists(base + ("" if n == 1 else f"-{n}") + ".json"):
                n += 1
            os.replace(self.path, base + ("" if n == 1 else f"-{n}") + ".json")
            return True
        except OSError:
            import diag
            diag.swallowed()
            return False

    def load(self):
        self.data, self.ok = self._read()
        if self.path is not None:
            for change in self.held:
                change(self.data)
        return self

    @contextlib.contextmanager
    def once(self):
        """Several changes, one save (saved says how it went)."""
        if self._many is not None:                       # inside another: that one saves
            yield self
            return
        self._many = []
        try:
            yield self
        finally:
            many, self._many = self._many, None
            if many:
                self._write(lambda data: [c(data) for c in many])

    def _write(self, change):
        """Makes one change on what the file holds now. True when it is written (or will be, inside once())."""
        if self._many is not None:
            self._many.append(change)
            return True
        self.saved = self._save(change)
        return self.saved

    def _save(self, change):
        self.load()
        change(self.data)
        if self.path is None:
            return False
        if self.ok:
            try:
                import workspace as W
                W.write_json(self.path, dict(self.data, format=FORMAT))
                self.held = []
                return True
            except OSError:
                import diag
                diag.swallowed()
        self.held.append(change)
        return False

    # ------------------------------------------------------------ a document
    @staticmethod
    def _adopt(data, place):
        """Work recorded before the file was on Documents moves to its document there, once."""
        doc, old = place["doc"], place["loose"]
        if doc == old:
            return
        was = data["docs"].pop(old, None)
        if was:
            d = data["docs"].setdefault(doc, {"name": place["name"], "answers": []})
            for a in was.get("answers") or []:
                d["answers"].append(dict(a, draft=place["ids"].get(a.get("draft"), a.get("draft"))))
        for by_doc in data["jobs"].values():
            drafts = by_doc.pop(old, None)
            for k, e in (drafts or {}).items():
                by_doc.setdefault(doc, {}).setdefault(place["ids"].get(k, k), e)

    def _seen(self, place):
        """The data with this document's earlier work moved to it (a copy when something moves: reading writes nothing)."""
        if place["doc"] != place["loose"] and (place["loose"] in self.data["docs"]
                                               or any(place["loose"] in d for d in self.data["jobs"].values())):
            self.data = copy.deepcopy(self.data)
            self._adopt(self.data, place)
        return self.data

    # ------------------------------------------------------------ Copy Review's answers
    def answers(self, place):
        return list((self._seen(place)["docs"].get(place["doc"]) or {}).get("answers") or [])

    def answer(self, place, new, who=None):
        """Keeps answers (techanswers.answer) for the document, each with who, when and the draft it was given on. A new
        answer to the same place replaces the old one. True when it is saved."""
        new = [dict(a, draft=place["draft"], label=place["label"], at=_now(), by=self._who(who)) for a in new]

        def change(data):
            self._adopt(data, place)
            d = data["docs"].setdefault(place["doc"], {"name": place["name"], "answers": []})
            d["name"] = place["name"]
            keys = {(a["sig"], a["near"], a["n"]) for a in new}
            d["answers"] = [a for a in d.get("answers") or [] if (a["sig"], a["near"], a["n"]) not in keys] + copy.deepcopy(new)
        return self._write(change) if new else True

    def made(self, place, done):
        """These accepted answers were written to an edited copy (or handed to Word)."""
        at, keys = _now(), {(a["sig"], a["near"], a["n"]) for a in done}

        def change(data):
            self._adopt(data, place)
            for a in (data["docs"].get(place["doc"]) or {}).get("answers") or []:
                if a["st"] == "Accepted" and (a["sig"], a["near"], a["n"]) in keys:
                    a["made"] = at
        return self._write(change) if keys else True

    # ------------------------------------------------------------ a job on a draft
    def _entry(self, data, job, place, who):
        self._adopt(data, place)
        drafts = data["jobs"].setdefault(job, {}).setdefault(place["doc"], {})
        e = drafts.get(place["draft"])
        if e is None:
            e = drafts[place["draft"]] = {"no": 1 + max([x.get("no", 0) for x in drafts.values()] or [0]), "lines": {}}
        e.update(label=place["label"], file=place["file"], at=_now(), by=self._who(who))
        return e

    def note(self, job, place, lines, seen=None, level=None, total=None, who=None, **extra):
        """The app's own lines, from their counts ({line: {"left": n, ...}}): done when nothing is left. Other lines stay.
        seen: {sig: how many} of the finds this draft had, so the next draft can say what is new. total: all counts of the
        last review; level: the level it was read at. extra (4.299.0): complete, once every
        line was done (donelist.remember)."""
        lines, more = copy.deepcopy(lines), copy.deepcopy({"seen": seen, "level": level, "total": total, **extra})

        def change(data):
            e = self._entry(data, job, place, who)
            for k, c in lines.items():
                e["lines"][k] = {**c, "done": not c.get("left"), "at": e["at"], "by": e["by"]}
            e.update({k: v for k, v in more.items() if v is not None})
        return self._write(change)

    def tick(self, job, place, line, on=True, who=None, basis=None):
        """A by-eye line, ticked (or not) by a person. basis (4.299.0): what it was given on (donelist)."""
        def change(data):
            e = self._entry(data, job, place, who)
            e["lines"][line] = {"done": bool(on), "at": e["at"], "by": e["by"], **({"basis": basis} if basis is not None else {})}
        return self._write(change)

    def job(self, job, place):
        """This draft's entry for the job, or None."""
        return (self._seen(place)["jobs"].get(job, {}).get(place["doc"]) or {}).get(place["draft"])

    def earlier(self, job, place):
        """The entry of the draft worked on before this one, with its "draft"; None when there is none."""
        drafts = self._seen(place)["jobs"].get(job, {}).get(place["doc"]) or {}
        order, mine = place["order"], drafts.get(place["draft"])

        def before(k, e):
            if place["draft"] in order and k in order:
                return order.index(k) < order.index(place["draft"])
            return mine is None or e.get("no", 0) < mine.get("no", 0)
        rows = [(order.index(k) if k in order else -1, e.get("no", 0), k) for k, e in drafts.items()
                if k != place["draft"] and before(k, e)]
        if not rows:
            return None
        k = max(rows)[2]
        return dict(drafts[k], draft=k)

    @staticmethod
    def _who(who):
        if who:
            return who
        import sincelast
        return sincelast.me()
