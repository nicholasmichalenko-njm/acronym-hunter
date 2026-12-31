"""The effort's due date, one answer for every page (4.312.0; UF-1, G3 of claude/stationkeeper-user-flows.md: the
Calendar had the date the customer's documents give while the Overview and After Submission said none was set).

The date a person set is the due date. Until someone sets one, the date the documents give is shown everywhere, marked
as read and not confirmed; an amendment that moves it moves it here too. When the documents now give another date than
the one a person set, that date is named beside it. Reading changes nothing in the record: only a person confirms.

of(rec, rows=None) -> Due. rows: the effort's submission requirements when the caller has them (subreq.Register.rows),
else they are read from the effort's folder. Rules only (No AI); standard library only; nothing leaves the PC."""
import os
from collections import namedtuple

import diag

KEY = "Due | Proposal"
READ = "read, not confirmed"
_Due = namedtuple("_Due", "iso zone read text sentence doc now_iso now_zone")
_KEPT = {}                                      # documents folder -> (what its files looked like, the row)


class Due(_Due):
    """iso, zone: the date in use. read: True when it is only what the documents say. text, sentence, doc: as the
    customer wrote it, where. now_iso, now_zone: a different date the documents give now, beside one a person set."""
    __slots__ = ()

    @property
    def date(self):
        import effortrec as R
        return R.parse_date(self.iso[:10]) if self.iso else None

    @property
    def words(self):
        return say(self.iso, self.zone) + (f" ({READ})" if self.read else "")

    @property
    def now_words(self):
        return say(self.now_iso, self.now_zone)

    @property
    def zone_key(self):
        import tzones as TZ
        return TZ.guess(self.zone)


def say(iso, zone=""):
    """'Jan 15, 2027, 2:00 p.m. MT'; a date with no time written says none."""
    import effortrec as R
    return R.due_text(iso, zone) if len(iso or "") > 10 else R.due_text(iso + "T00:00").rsplit(", ", 1)[0] if iso else ""


def _parse(text):
    """(iso, zone) of a date as the customer wrote it; no time is made up when none is written."""
    import effortrec as R
    iso, zone = R.parse_due_text(text)
    if iso and R.parse_time(text) is None:
        iso = iso[:10]
    return iso or "", zone


def _row(rows):
    """The documents' due date: the one a person marked or confirmed in Shred first, else the one read."""
    rs = [r for r in rows or () if r.get("key") == KEY and r.get("value") and not r.get("removed")]
    return next((r for r in rs if r.get("manual") or r.get("confirmed")), rs[0] if rs else None)


def _stamp(docs):
    out = []
    for n in ("index.json", "register.json"):
        try:
            st = os.stat(os.path.join(docs, n))
            out.append((st.st_mtime_ns, st.st_size))
        except OSError:
            out.append(None)
    return tuple(out)


def _from_folder(folder):
    docs = os.path.join(folder or "", "documents")
    if not folder or not os.path.isfile(os.path.join(docs, "index.json")):
        return None
    now = _stamp(docs)
    if _KEPT.get(docs, (None,))[0] != now:
        import docversions as DV
        import subreq as SR
        _KEPT[docs] = (now, _row(SR.Register(DV.Library(docs).load()).rows()))
    return _KEPT[docs][1]


def pick(folder, due, zone, rows=None):
    """The due date from an effort's folder and what its record says, for a caller with no Record of its own."""
    try:
        r = _row(rows) if rows is not None else _from_folder(folder)
        iso, z = _parse(r["value"]) if r else ("", "")
    except Exception:  # noqa: BLE001  a document that cannot be read leaves the effort's own date
        diag.swallowed(); r, iso, z = None, "", ""
    text, sent, doc = (r["value"], r.get("sentence", ""), r.get("doc", "")) if iso else ("", "", "")
    if due:
        other = iso and (iso != due if min(len(iso), len(due)) > 10 else iso[:10] != due[:10])     # 4.378.0 (D42 h): a day alone agrees with that day at any time
        return Due(due, zone or "", False, text, sent, doc, iso if other else "", z if other else "")
    return Due(iso, z, bool(iso and not (r.get("manual") or r.get("confirmed"))), text, sent, doc, "", "")


def of(rec, rows=None):
    return pick(getattr(rec, "folder", ""), rec.data.get("due", "") or "", rec.data.get("zone", ""), rows)
