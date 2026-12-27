"""Which formulas a redlined number upsets (4.354.0, RL-A; his pick 2026-12-26 23:05 MT, "Struck old number beside the new
one": the cell then holds words, so a formula that uses it shows an error).

upset(formulas, changed, names, tables, order) reads the formulas as they are written, without working them out:
- "errors": the formula adds, multiplies or rounds a changed cell, or uses a cell that now shows an error
- "leaves_out": a total (SUM, AVERAGE, COUNT and the like) that skips words, so it goes on without the number; and what
  uses that total
- "reads": any other formula that reads a changed cell (a lookup, an IF, words joined together)
Rules only (No AI); nothing leaves the PC."""
import re

from openpyxl.formula.tokenizer import Token, Tokenizer, TokenizerError
from openpyxl.utils import column_index_from_string as _col

SKIP_WORDS = {"SUM", "AVERAGE", "COUNT", "MIN", "MAX", "PRODUCT", "SUBTOTAL", "AGGREGATE", "MEDIAN", "STDEV", "STDEV.S", "STDEV.P", "STDEVP",
              "VAR", "VAR.S", "VAR.P", "VARP", "SUMIF", "SUMIFS", "AVERAGEIF", "AVERAGEIFS", "MINIFS", "MAXIFS", "SUMPRODUCT", "LARGE",
              "SMALL", "GEOMEAN", "HARMEAN", "SUMSQ", "MODE", "MODE.SNGL", "PERCENTILE", "PERCENTILE.INC", "QUARTILE", "QUARTILE.INC", "RANK"}
NEEDS_NUMBER = {"ROUND", "ROUNDUP", "ROUNDDOWN", "ABS", "INT", "TRUNC", "SQRT", "MOD", "POWER", "CEILING", "FLOOR", "CEILING.MATH", "FLOOR.MATH",
                "MROUND", "EXP", "LN", "LOG", "LOG10", "SIGN", "EVEN", "ODD", "QUOTIENT", "PMT", "FV", "PV", "NPER", "RATE", "EDATE", "EOMONTH",
                "WORKDAY", "NETWORKDAYS", "DAY", "MONTH", "YEAR", "WEEKDAY", "WEEKNUM", "DATE", "TIME", "DOLLAR", "FIXED", "CHOOSE", "REPT", "VALUE"}
GUARDS = {"IFERROR", "ISERROR", "ISERR", "ISNUMBER", "ISTEXT", "ISNONTEXT", "ERROR.TYPE", "COUNTA", "COUNTBLANK", "ISBLANK", "ROW", "COLUMN", "ROWS",
          "COLUMNS", "FORMULATEXT", "CELL", "TYPE"}
MATH = {"+", "-", "*", "/", "^"}
_REF = re.compile(r"^\$?([A-Z]{1,3})?\$?(\d{1,7})?(?::\$?([A-Z]{1,3})?\$?(\d{1,7})?)?$", re.I)
_BIG = (1048576, 16384)


def box(ref):
    """(first row, first column, last row, last column) of A1, A1:B2, A:A or 1:1, or None."""
    m = _REF.match(ref.strip())
    if not m or not (m.group(1) or m.group(2)):
        return None
    c1, r1, c2, r2 = m.groups()
    whole = ":" in ref
    if not whole and not (c1 and r1):
        return None
    top, left = int(r1) if r1 else 1, _col(c1.upper()) if c1 else 1
    if not whole:
        return top, left, top, left
    bottom, right = int(r2) if r2 else _BIG[0], _col(c2.upper()) if c2 else _BIG[1]
    return min(top, bottom), min(left, right), max(top, bottom), max(left, right)


def _split_sheet(text):
    """("Sheet" or "", the reference after it)."""
    m = re.match(r"^'((?:[^']|'')+)'!(.*)$", text, re.S) or re.match(r"^([^!'\[\]]+)!(.*)$", text, re.S)
    return (m.group(1).replace("''", "'"), m.group(2)) if m else ("", text)


def _table_boxes(text, tables, row):
    """The cells a table reference reads: Times[Days], Times[@Days], Times[[#This Row],[Days]], [@Days], Times."""
    m = re.match(r"^([A-Za-z_\\][\w.\\]*)?(\[.*\])?$", text, re.S)
    if not m or not (m.group(1) or m.group(2)):
        return []
    name, spec = (m.group(1) or "").casefold(), m.group(2) or ""
    t = tables.get(name) if name else None
    if t is None:
        return []
    r1, c1, r2, c2 = t["box"]
    if "@" in spec or "#this row" in spec.casefold():
        r1 = r2 = row
    elif "#all" not in spec.casefold() and "#headers" not in spec.casefold():
        r1 = min(r1 + t.get("head", 1), r2)
    cols = [i for i, c in enumerate(t["columns"]) if re.search(r"[\[@]" + re.escape(c) + r"\]", spec, re.I)]
    if cols:
        c2 = c1 + (max(cols) if ":" in spec or len(cols) == 1 else max(cols)); c1 = c1 + min(cols)
    return [(t["sheet"], (r1, c1, r2, c2))]


def reads(formula, sheet, row, names, tables, order, deep=0):
    """[(sheet, box, how it is used)] for every reference in a formula: "math", "total", "guard" or "other"."""
    try:
        toks = [t for t in Tokenizer(formula if formula.startswith("=") else "=" + formula).items if t.type != Token.WSPACE]
    except (TokenizerError, IndexError, ValueError):
        return []
    out, stack = [], []
    for i, t in enumerate(toks):
        if t.type in (Token.FUNC, Token.PAREN, Token.ARRAY) and t.subtype == Token.OPEN:
            stack.append(re.sub(r"^_XLFN\.(_XLWS\.)?", "", t.value.rstrip("(").upper())); continue
        if t.type in (Token.FUNC, Token.PAREN, Token.ARRAY) and t.subtype == Token.CLOSE:
            if stack:
                stack.pop()
            continue
        if t.type != Token.OPERAND or t.subtype != Token.RANGE:
            continue
        near = [toks[k] for k in (i - 1, i + 1) if 0 <= k < len(toks)]
        inner = next((f for f in reversed(stack) if f), "")
        math = any(n.type == Token.OP_IN and n.value in MATH or n.type in (Token.OP_PRE, Token.OP_POST) for n in near)
        bare = t.value.count("(") == 0
        if GUARDS & set(stack):
            how = "guard"
        elif math and bare or inner in NEEDS_NUMBER:
            how = "math"
        elif inner in SKIP_WORDS:
            how = "total"
        else:
            how = "other"
            if stack and not stack[-1] and _wrapped_in_math(toks, i):       # (D2)*3
                how = "math"
        for s, b, h2 in _where(t.value, sheet, row, names, tables, order, deep):
            out.append((s, b, "math" if "math" in (how, h2) and how != "guard" else how))
    return out


def _wrapped_in_math(toks, i):
    a, b = i - 1, i + 1
    while a >= 0 and b < len(toks) and toks[a].type == Token.PAREN and toks[b].type == Token.PAREN:
        a, b = a - 1, b + 1
    return any(0 <= k < len(toks) and toks[k].type == Token.OP_IN and toks[k].value in MATH for k in (a, b))


def _where(text, sheet, row, names, tables, order, deep):
    s, ref = _split_sheet(text)
    b = box(ref)
    if b:
        if ":" in s:                                   # Jan:Mar!B2, the same cell on several sheets
            a, z = (x.strip().casefold() for x in s.split(":", 1))
            low = [o.casefold() for o in order]
            if a in low and z in low:
                return [(order[k], b, "") for k in range(min(low.index(a), low.index(z)), max(low.index(a), low.index(z)) + 1)]
        return [(s or sheet, b, "")]
    n = names.get(((s or sheet).casefold(), ref.casefold())) or names.get(("", ref.casefold()))
    if n and deep < 5:
        return reads(n, s or sheet, row, names, tables, order, deep + 1)
    return [(sh, bx, "") for sh, bx in _table_boxes(ref, tables, row)]


def upset(formulas, changed, names=None, tables=None, order=()):
    """formulas: {(sheet, row, column): its formula}; changed: {(sheet, row, column)} now holding words where a number
    was. Returns {"errors", "leaves_out", "reads"}: [(sheet, row, column)] in the workbook's order."""
    state = {k: "words" for k in changed}
    low = {o.casefold(): o for o in order}
    used = {k: reads(f, k[0], k[1], names or {}, tables or {}, order) for k, f in formulas.items() if k not in changed}
    used = {k: [(low.get(s.casefold(), s), b, how) for s, b, how in v] for k, v in used.items() if v}
    rank = {"reads": 1, "words": 2, "short": 3, "error": 4}
    kinds = {}
    at = {}
    for (s, r, c), st in state.items():
        at.setdefault(s, {})[(r, c)] = st

    def hits(s, b):
        here = at.get(s) or {}
        if (b[2] - b[0] + 1) * (b[3] - b[1] + 1) < len(here):
            return [here[(r, c)] for r in range(b[0], b[2] + 1) for c in range(b[1], b[3] + 1) if (r, c) in here]
        return [st for (r, c), st in here.items() if b[0] <= r <= b[2] and b[1] <= c <= b[3]]
    moved = True
    while moved:
        moved = False
        for k, refs in used.items():
            now = kinds.get(k, "")
            alone = len(refs) == 1 and re.fullmatch(r"=?\s*(?:'[^']+'!|[^!'(]+!)?\$?[A-Za-z]{1,3}\$?\d+\s*", formulas[k])
            for s, b, how in refs:
                for st in hits(s, b):
                    if how == "guard" or st == "reads":
                        new = "reads"
                    elif st == "error":
                        new = "error"
                    elif st == "short":
                        new = "short"
                    else:                              # words where a number was
                        new = {"math": "error", "total": "short"}.get(how) or ("words" if alone else "reads")
                    if rank[new] > rank.get(now, 0):
                        now = new
            if now and now != kinds.get(k):
                kinds[k] = now; moved = True
                if now != "reads":                     # what only may read differently is not followed further
                    at.setdefault(k[0], {})[(k[1], k[2])] = now
    pos = {o: i for i, o in enumerate(order)}
    pick = lambda *w: sorted((k for k, v in kinds.items() if v in w), key=lambda k: (pos.get(k[0], 0), k[1], k[2]))   # noqa: E731
    return {"errors": pick("error"), "leaves_out": pick("short"), "reads": pick("reads", "words")}
