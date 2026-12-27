"""How a sheet shows a number (4.354.0, RL-A): the cell's number format read from the workbook's styles, so a redline of
"$1,250.50" or "12/15/2026" strikes what the person sees and not the number under it. The formats people use are read
(places, commas, money, percent, dates, times, a part for negatives); any other shows the number as it is.
Rules only (No AI); nothing leaves the PC."""
import re

from openpyxl.styles.numbers import BUILTIN_FORMATS, is_date_format
from openpyxl.utils.datetime import CALENDAR_MAC_1904, CALENDAR_WINDOWS_1900, from_excel

S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def general(x):
    if x == int(x) and abs(x) < 1e11:
        return str(int(x))
    s = f"{x:.10g}"
    return s.replace("e+", "E+").replace("e-", "E-")


def _date(x, fmt, epoch):
    import datetime
    try:
        d = from_excel(x, epoch)
    except (ValueError, OverflowError, TypeError):
        return None
    if isinstance(d, datetime.timedelta):
        d = datetime.datetime(1900, 1, 1) + d
    elif isinstance(d, datetime.time):
        d = datetime.datetime.combine(datetime.date(1900, 1, 1), d)
    elif not isinstance(d, datetime.datetime):
        d = datetime.datetime.combine(d, datetime.time())
    pm = re.search(r"AM/PM|A/P", fmt, re.I)
    h = d.hour % 12 or 12 if pm else d.hour
    out, last = [], ""
    for m in re.finditer(r'"([^"]*)"|\\(.)|AM/PM|A/P|yyyy|yy|mmmmm|mmmm|mmm|mm|m|dddd|ddd|dd|d|hh|h|ss|s|\[[^\]]*\]|.', fmt, re.I | re.S):
        t = m.group(0)
        low = t.lower()
        if m.group(1) is not None or m.group(2):
            out.append(m.group(1) if m.group(1) is not None else m.group(2)); continue
        if t[0] == "[" or t in "*_":
            continue
        minutes = low in ("m", "mm") and (last in ("h", "hh") or re.match(r"[^a-z]*s", fmt[m.end():], re.I))
        got = {"yyyy": f"{d.year:04d}", "yy": f"{d.year % 100:02d}", "mmmm": d.strftime("%B"), "mmm": d.strftime("%b"), "mmmmm": d.strftime("%b")[0],
               "mm": f"{d.minute if minutes else d.month:02d}", "m": str(d.minute if minutes else d.month), "dddd": d.strftime("%A"),
               "ddd": d.strftime("%a"), "dd": f"{d.day:02d}", "d": str(d.day), "hh": f"{h:02d}", "h": str(h), "ss": f"{d.second:02d}", "s": str(d.second),
               "am/pm": "PM" if d.hour > 11 else "AM", "a/p": "P" if d.hour > 11 else "A"}.get(low, t)
        if low in ("yyyy", "yy", "mmmm", "mmm", "mm", "m", "dddd", "ddd", "dd", "d", "hh", "h", "ss", "s"):
            last = low
        out.append(got)
    return "".join(out)


def _sections(fmt):
    return re.findall(r'(?:"[^"]*"|\\.|[^;])*(?:;|$)', fmt)[:4]


def number(x, fmt):
    parts = [p.rstrip(";") for p in _sections(fmt) if p] or [fmt]
    f = parts[1] if x < 0 and len(parts) > 1 and parts[1] else parts[2] if x == 0 and len(parts) > 2 else parts[0]
    signed = x < 0 and f is parts[0]
    f = re.sub(r"\[\$([^\]-]*)[^\]]*\]", lambda m: '"' + m.group(1) + '"', f)
    f = re.sub(r"\[[^\]]*\]", "", f)
    f = re.sub(r"_.|\*.", "", f)
    core = re.search(r"[#0?][#0?,]*(?:\.[#0?]*)?(?:E[+-]0+)?|General", re.sub(r'"[^"]*"|\\.', lambda m: "\x01" * len(m.group(0)), f), re.I)
    said = lambda s: re.sub(r'"([^"]*)"|\\(.)', lambda m: m.group(1) if m.group(1) is not None else m.group(2), s)   # noqa: E731
    if core is None:
        return said(f).strip()
    pat, x = core.group(0), abs(x)
    if "/" in f[core.end():core.end() + 3]:                      # a fraction
        return ("-" if signed else "") + general(x)
    if "%" in f:
        x *= 100
    if pat.lower() == "general":
        body = general(x)
    elif "E" in pat.upper():
        places = len(pat.upper().split("E")[0].partition(".")[2])
        body = re.sub(r"E([+-])0*(\d)", lambda m: f"E{m.group(1)}{int(m.group(2)):02d}" if len(m.group(2)) < 2 else m.group(0), f"{x:.{places}E}")
    else:
        whole, _dot, dec = pat.partition(".")
        while whole.endswith(","):                               # thousands left off
            whole, x = whole[:-1], x / 1000
        x = float(f"{x:.12g}") + (1e-12 * max(1.0, x) if x else 0)
        body = f"{x:,.{len(dec)}f}" if "," in whole else f"{x:.{len(dec)}f}"
        need = dec.rstrip("#?")
        while "." in body and body[-1] == "0" and len(body.partition(".")[2]) > len(need):
            body = body[:-1]
        head, _d, tail = body.partition(".")
        zeros = whole.replace(",", "").count("0")
        head = head.zfill(zeros) if "," not in whole else head
        head = "" if head == "0" and not zeros else head
        body = head + ("." + tail if "." in pat else "")
    return ("-" if signed else "") + said(f[:core.start()]) + body + said(f[core.end():])


class Styles:
    """The cell formats of a workbook: a cell's font element and how its number shows."""
    def __init__(self, root, mac=False):
        self.epoch = CALENDAR_MAC_1904 if mac else CALENDAR_WINDOWS_1900
        self.fmts = {int(n.get("numFmtId")): n.get("formatCode") for n in root.findall(f"{S}numFmts/{S}numFmt")} if root is not None else {}
        fonts = root.find(S + "fonts") if root is not None else None
        self.fonts = list(fonts) if fonts is not None else []
        xfs = root.find(S + "cellXfs") if root is not None else None
        self.xfs = list(xfs) if xfs is not None else []

    def _xf(self, s):
        i = int(s or 0)
        return self.xfs[i] if i < len(self.xfs) else None

    def font(self, s):
        x = self._xf(s)
        i = int(x.get("fontId") or 0) if x is not None else 0
        return self.fonts[i] if i < len(self.fonts) else None

    def format(self, s):
        x = self._xf(s)
        i = int(x.get("numFmtId") or 0) if x is not None else 0
        return self.fmts.get(i) or BUILTIN_FORMATS.get(i, "General")

    def shown(self, value, s):
        try:
            x = float(value)
        except ValueError:
            return value
        fmt = self.format(s)
        if fmt in ("General", "@", ""):
            return general(x)
        try:
            if is_date_format(fmt):
                return _date(x, _sections(fmt)[0].rstrip(";"), self.epoch) or general(x)
            return number(x, fmt)
        except (ValueError, IndexError, OverflowError):
            return general(x)
