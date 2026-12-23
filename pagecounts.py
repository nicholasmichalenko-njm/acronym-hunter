"""A draft's last page count against its limit, for the board on the Overview (4.302.0, PL-4;
claude/stationkeeper-where-things-stand-direction.md): the final PDF's count from Submission Check, else Word's, which Fit to
Page Limit (Stationkeeper Macros) keeps in page_count_word.json beside the effort's list. Word's is a working count and says so;
the final PDF's settles it (decision 127). Rules only (No AI); the file is read, never written; nothing leaves the PC.

of(ws, effort_path, path, rows) -> None (no limit, no count) or {"n", "limit", "by": "PDF" or "Word", "at", "over", "says"}"""
import datetime, json, os, re

FILE = "page_count_word.json"


def word_count(effort_path, path):
    """Word's last count of this file: {"pages", "limit", "limit_by", "at"} or None."""
    import effortdata as ED
    if not effort_path:
        return None
    try:
        with open(os.path.join(ED.folder(effort_path), FILE), encoding="utf-8-sig") as f:
            got = json.load(f)
        rows = [c for c in got["counts"] if str(c.get("document") or "").casefold() == os.path.basename(path).casefold()]
        return dict(rows[-1], pages=float(rows[-1]["pages"])) if rows else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):    # no count yet, or Word is writing it
        return None


def _day(at):
    try:
        d = datetime.datetime.fromisoformat(str(at))
    except ValueError:
        return ""
    return f"{d:%b} {d.day}"


def of(ws, effort_path, path, rows):
    import finalcheck as FC
    import formatlines as FL
    limit, _subj = FC.limit_for(rows, os.path.splitext(os.path.basename(path))[0])
    pdf = re.search(r"(\d+) of (\d+) pages", FL.pages(ws, path, rows).get("detail") or "") if limit else None
    if pdf:
        n, by, at = float(pdf.group(1)), "PDF", ""
    else:
        w = word_count(effort_path, path)
        n, by, at = (w["pages"], "Word", _day(w.get("at"))) if w else (None, "", "")
        if w and not limit and w.get("limit_by") in ("name", "picked"):     # "only limit" is a guess: not this volume's until the app says so
            limit = int(w.get("limit") or 0)
    if n is None:
        return {"n": None, "limit": limit, "by": "", "at": "", "over": 0, "says": f"Limit {limit} pages, not counted yet"} if limit else None
    over = max(0, n - limit) if limit else 0
    src = "final PDF" if by == "PDF" else ", ".join(x for x in ("in Word", at) if x)
    return {"n": n, "limit": limit or 0, "by": by, "at": at, "over": over,
            "says": (f"{n:g} of {limit} pages" if limit else f"{n:g} pages") + f" ({src})" + (f", {over:g} over" if over else "")}
