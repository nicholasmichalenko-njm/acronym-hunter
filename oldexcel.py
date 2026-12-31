"""An old Excel file (.xls) saved as today's kind by Excel on this PC, so it can be redlined (4.354.0, RL-A, open item 275).
Excel does it, hidden and offline, as office_pdf does its PDF copies; the file itself is opened read only. One with macros
becomes .xlsm, so they stay. ValueError in words when Excel is not here or cannot. Nothing leaves the PC."""
import os, subprocess, tempfile

import office_pdf as OP
import workspace as W

SAID = "This is an old Excel file (.xls), and Excel on this PC could not save it as .xlsx. Save it as .xlsx in Excel, then add it in Documents."
_EXPORT = "try { $wb.ExportAsFixedFormat(0, $out) } finally { $wb.Close($false) }"
_SAVE = ("try { if ($wb.HasVBProject) { $wb.SaveAs($out + '.xlsm', 52) } else { $wb.SaveAs($out + '.xlsx', 51) } } "
         "finally { $wb.Close($false) }")
_READ = "try { $wb.SaveAs($out + '.xlsx', 51) } finally { $wb.Close($false) }"


def convert(path, runner=None, timeout=180, macros=True):
    """Saves it as .xlsx or .xlsm in a temporary folder; returns the new file's path. macros False: always .xlsx, for a copy
    that is only read (the app reads no .xlsm; 4.378.0, D67)."""
    if runner is None and not OP.available():
        raise ValueError(SAID)
    script = OP._SCRIPT["excel"].replace(_EXPORT, _SAVE if macros else _READ)
    if script == OP._SCRIPT["excel"]:
        raise ValueError(SAID)
    work = W.temp_folder(tempfile.gettempdir(), "sk_xls_")
    out, pidfile = os.path.join(work, "book"), os.path.join(work, "excel.pid")
    env = dict(os.environ, SK_LIST=f"{os.path.abspath(path)}\t{out}", SK_PIDFILE=pidfile, SK_STOPFILE=os.path.join(work, "stop"))
    cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]
    try:
        runner(cmd, env, timeout) if runner is not None else OP._run(cmd, env, timeout)
    except subprocess.TimeoutExpired:
        OP._end_started(pidfile, "excel")
    except OSError:
        pass
    got = next((out + x for x in (".xlsx", ".xlsm") if os.path.isfile(out + x) and os.path.getsize(out + x)), "")
    if not got:
        raise ValueError(SAID)
    return got
