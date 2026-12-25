"""How sure the reader was of a term it read from a picture (4.348.0, HP-B, open item 271).

Every picture the scan reads keeps its lines with the reader's confidence (picreadings). A passage's words come without
it, and words kept from an earlier scan too, so the lines are looked up here by what they say, in the picture that was
read there: the one with the most of its lines in the passage.

of(text, terms) -> {term: (confidence, line)} for the terms this passage has only in pictures: the surest line of each.
A term in a typed line as well is sure, and is left out. {} when no pictures are kept (no effort open).
pictures(text, typed) -> [the readings of each picture whose lines are in this passage and are not typed there] (4.351.0)
Rules only (No AI); nothing leaves the PC."""
import threading

import picreadings as PR

_lock = threading.Lock()
_kept = {"folder": None, "rows": {}, "lines": {}, "at": {}}     # rows: picture -> its readings as last seen; lines: picture ->
                                                                # {line: confidence}; at: line -> the pictures that have it


def _line(t):
    return " ".join(str(t).split())


def _fresh():
    """The lines of every picture kept with the effort now. A picture read again takes its new lines."""
    folder, rows = PR.rows()
    if folder != _kept["folder"]:
        _kept.update(folder=folder, rows={}, lines={}, at={})
    seen, lines, at = _kept["rows"], _kept["lines"], _kept["at"]
    for key, row in rows:
        if seen.get(key) is row:
            continue
        for t in lines.pop(key, {}):
            at[t].discard(key)
        mine = {}
        for r in row:
            t = _line(r[4])
            if t:
                mine[t] = max(float(r[5]), mine.get(t, 0.0))
        seen[key], lines[key] = row, mine
        for t in mine:
            at.setdefault(t, set()).add(key)
    return lines, at


def of(text, terms):
    if not terms or not PR.active():
        return {}
    import acrpages as AG
    with _lock:
        lines, at = _fresh()
        if not lines:
            return {}
        here = [t for t in (_line(x) for x in str(text or "").split("\n")) if t]
        have, share = set(here), {}

        def sure(line):
            """The confidence of the line in the picture read here; None for a typed line."""
            best = None
            for key in at.get(line, ()):
                if key not in share:
                    share[key] = sum(t in have for t in lines[key]) / len(lines[key])
                got = (share[key], lines[key][line])
                best = got if best is None or got > best else best
            return None if best is None else best[1]

        out, typed = {}, set()
        for line in dict.fromkeys(here):
            found = [t for t in terms if t in line and AG.spans(line, t)]
            if not found:
                continue
            c = sure(line)
            for t in found:
                if c is None:
                    typed.add(t)
                elif t not in out or c > out[t][0]:
                    out[t] = (c, line)
        return {t: v for t, v in out.items() if t not in typed}


def pictures(text, typed=""):
    if not PR.active():
        return []
    with _lock:
        lines, at = _fresh()
        have = {_line(x) for x in str(text or "").split("\n")} - {_line(x) for x in str(typed or "").split("\n")} - {""}
        keys = dict.fromkeys(k for t in have for k in sorted(at.get(t, ())))
        keys = [k for k in keys if sum(t in have for t in lines[k]) >= 0.8 * len(lines[k])]
    return [r for r in map(PR.get, keys) if r]
