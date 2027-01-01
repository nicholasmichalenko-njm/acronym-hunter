"""Copy Review remembers (4.298.0, BD-A; open item 235; claude/stationkeeper-where-things-stand-direction.md). What the page
keeps in the effort's work record (workrecord.py) and brings back: Accepted and Skipped, by their words (techanswers.py), as
soon as each is given; the draft's counts for each line of what complete means (worklines.py); and the line under the
filters that says where a draft stands before Review is pressed, and what is new since the last draft after it. A part of
techeditpage.TechEditPage. Nothing runs by itself; nothing leaves the PC."""
import diag
import techanswers as TA
import techedit as T
import techword as TW
import worklines as WL
import workrecord as WR
import xrefreview as XR


def _n(c):
    return f"{c.get('left', 0)} to decide, {c.get('accepted', 0)} accepted, {c.get('skipped', 0)} skipped"


class Keeps:
    cur = None                                # the draft whose list shows
    copy_made, just_read = "", False          # for Word: the edited copy just made; the draft was read just now

    def _keep_init(self):
        self._rec, self._rec_of, self.root = None, None, None
        self.before = {}                      # {rule: places skipped before, left out of the list}
        self.gone_sigs = []                   # their sigs: this draft has them too
        self.why_back = {}                    # {key: why an answer given before does not hold here}
        self.new_since = None                 # (how many, the earlier draft's label)

    # ------------------------------------------------------------ the record
    def _ws_root(self):
        ws = getattr(self.host, "ws", None)
        return ws.root if ws is not None else None

    def rec(self):
        """The open effort's record (held in this window alone when no effort is open)."""
        if self._rec is None or self._rec_of != self._ws_root():
            self._rec, self._rec_of = WR.Record(getattr(self.host, "ws", None)), self._ws_root()
        return self._rec

    def now(self):
        """The record as the file holds it now."""
        return self.rec().load()

    def place(self, path):
        return WR.where(getattr(self.host, "ws", None), path)

    def me(self):
        try:
            from .modes import settings
            return ((settings() or {}).get("my_name") or "").strip() or None
        except Exception:  # noqa: BLE001
            return None

    def left_effort(self):
        """Another effort is open now: its page starts with no list (the last effort's work is kept with that effort)."""
        if self.root is not None and self.root != self._ws_root():
            self.found, self.status, self.cur, self.cmp, self.was, self.root = [], {}, None, None, None, None
            self.before, self.gone_sigs, self.why_back, self.new_since = {}, [], {}, None

    # ------------------------------------------------------------ bringing answers back
    def settle(self, path, found, paras=(), count=True):
        """The findings with the answers given before: Accepted marked, Skipped left out (counted, when these are the
        draft's own). Returns (the findings to list, the cross-references skipped before)."""
        TA.place(found, paras)
        rec, pl = self.now(), self.place(path)
        self._old_skips(rec, pl, found)
        answers = rec.answers(pl)
        got = TA.match(answers, found)
        keep, refs, tg = [], [], None
        for f in found:
            a = got.get(f["key"])
            if a is None:
                keep.append(f)
                continue
            if a["st"] == TA.SKIPPED:
                if f.get("xref"):
                    refs.append(f)
                if count:
                    self.before[f["rule"]] = self.before.get(f["rule"], 0) + 1
                    self.gone_sigs.append(f["sig"])
                continue
            if a.get("made") and a.get("draft") != pl["draft"]:
                self.why_back[f["key"]] = f"Accepted on {a['label']}; the fix did not land."
            elif f.get("choices"):                       # asked again when the one picked is no longer a right form
                if a.get("pick") in f["choices"]:
                    f["fix"], self.status[f["key"]] = a["pick"], TA.ACCEPTED
            elif f.get("xref") and a.get("target"):
                if tg is None:
                    tg = self._targets(path)
                t = next((t for t in tg if (t["kind"], t["text"]) == (a["target"].get("kind"), a["target"].get("text"))), None)
                if t is None:
                    self.why_back[f["key"]] = f"Accepted on {a['label']}; the target chosen then is no longer in the draft."
                else:
                    f = XR.choose(f, t)
                    self.status[f["key"]] = TA.ACCEPTED
            else:
                self.status[f["key"]] = TA.ACCEPTED
            keep.append(f)
        return keep, refs

    def _targets(self, path):
        try:
            return XR.targets(path, self.standard())
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return []

    def _old_skips(self, rec, pl, found):
        """A skip kept before 4.298.0, by its place: honoured at its place, and kept by its words from now on."""
        s = self.sheet()
        old = set(s["skips"])
        hit = [f for f in found if f["key"] in old]
        if hit and rec.answer(pl, [TA.answer(f, TA.SKIPPED) for f in hit], self.me()):
            s["skips"] = sorted(old - {f["key"] for f in hit})
            self.save_sheet(s)

    # ------------------------------------------------------------ keeping them
    def _answer(self, f):
        a = TA.answer(f, self.status[f["key"]])
        if f.get("choices") and a["st"] == TA.ACCEPTED:          # 4.382.0 (NC-1): which of the right names was picked
            a = dict(a, pick=f["fix"])
        t = (f.get("xref") or {}).get("target") if a["st"] == TA.ACCEPTED else None
        return dict(a, target={k: t.get(k, "") for k in ("kind", "text")}) if t else a

    def keep(self, fs, made=False):
        """Keeps the answers just given (made: written to an edited copy), and the draft's counts, in one save."""
        rec, by, ok = self.rec(), {}, True
        for f in fs:
            path = f.get("of_file") or self.cur
            if path and f.get("sig") and f["key"] in self.status:
                by.setdefault(path, []).append(f)
        for path, group in by.items():
            pl, answers = self.place(path), [self._answer(f) for f in group]
            with rec.once():
                rec.answer(pl, answers, self.me())
                if made:
                    rec.made(pl, answers)
                if path == self.cur:
                    self.note_work(pl)
            ok = ok and (rec.saved or self._ws_root() is None)
        if not ok:
            self.host.status("The effort's work record cannot be written now. Your answers hold in this window and are "
                             "saved with the next one that can be.")
        return ok

    def note_work(self, pl=None):
        """This draft's counts, by line, in the record."""
        if not self.cur:
            return
        rec, pl = self.rec(), pl or self.place(self.cur)
        mine = [f for f in self.found if f.get("of_file") in (None, self.cur) and f["level"] != XR.OK]
        others = any(f.get("of_file") not in (None, self.cur) for f in self.found)
        jobs = WL.counts(mine, self.status, self.read_level, self.before)
        if others:                                   # a graphic file's words took the place of this draft's figures
            jobs.get("techedit", {}).pop("spelling", None)
        st = [self.status.get(f["key"], "") for f in mine]
        total = {"left": st.count(""), "accepted": st.count(TA.ACCEPTED), "skipped": st.count(TA.SKIPPED) + sum(self.before.values())}
        seen = {}
        for s in [f["sig"] for f in mine if f.get("sig")] + self.gone_sigs:
            seen[s] = seen.get(s, 0) + 1
        with rec.once():
            for job, lines in jobs.items():
                if job != "techedit":
                    rec.note(job, pl, lines, who=self.me())
            rec.note("techedit", pl, jobs.get("techedit", {}), who=self.me(), level=self.read_level,
                     **({} if others else {"seen": seen, "total": total}))
        self.tell_word(pl, mine)
        self.host.finish_line.soon()

    def tell_word(self, pl, mine):
        """4.341.0 (TW-3): what is still open and no macro fixes, for the Technical Edit window's By Hand."""
        ep = getattr(self.host, "effort_path", None)
        if not ep:
            return
        try:
            TW.write_open(self.fixes_folder(), self.cur, pl, self.read_level, mine, self.status, self.copy_made, self.just_read)
            self.copy_made, self.just_read = "", False
        except OSError:                                  # the folder is away: Word keeps the list it had
            diag.swallowed()

    def compare_work(self):
        """How many findings to decide the earlier draft did not have (when it was read at this level, or in full)."""
        self.new_since = None
        pl = self.place(self.cur)
        e = self.rec().earlier("techedit", pl)
        if not e or not isinstance(e.get("seen"), dict) or e.get("level") not in (self.read_level, "full"):
            return
        left, n = dict(e["seen"]), 0
        for s in self.gone_sigs + [f["sig"] for f in self.found if self.status.get(f["key"]) and f.get("sig")]:
            left[s] = left.get(s, 0) - 1
        for f in self.found:
            if f["level"] == XR.OK or self.status.get(f["key"]):
                continue
            left[f["sig"]] = left.get(f["sig"], 0) - 1
            n += left[f["sig"]] < 0
        self.new_since = (n, "the last review" if e["label"] == pl["label"] else e["label"])

    # ------------------------------------------------------------ saying it
    def kept_words(self):
        """What goes after the list's own counts."""
        n = sum(self.before.values())
        return (f" \u00b7 {n} skipped before" if n else "") + (
            f" \u00b7 {self.new_since[0]} new since {self.new_since[1]}" if self.new_since else "")

    def where_words(self):
        """With no list showing: where the picked draft stands, from the record."""
        path = self.draft.currentData()
        if not path:
            return ""
        try:
            import effortrec as R
            pl = self.place(path)
            rec = self.now()
            e, was = rec.job("techedit", pl), rec.earlier("techedit", pl)
            if e and e.get("total"):
                level = "" if e.get("level") == "full" else f" ({T.LEVELS[e['level']][0]})" if e.get("level") in T.LEVELS else ""
                return (f"Reviewed {R.when_text(e['at'][:16])}{level}: {_n(e['total'])}. "
                        + ("Press Review to go on." if e["total"]["left"] else "Nothing left to decide."))
            if was and was.get("total"):
                return f"Not reviewed yet. {was['label']}, reviewed {R.when_text(was['at'][:16])}: {_n(was['total'])}."
        except Exception:  # noqa: BLE001  the record could not be read: the page works without it
            diag.swallowed()
        return "Not reviewed yet."

    def back_words(self, f):
        return self.why_back.get(f["key"], "") if not self.status.get(f["key"]) else ""
