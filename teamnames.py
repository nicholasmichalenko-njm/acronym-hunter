"""The names of the team's files (4.184.0, step ER4 of the effort workbook design; moved here from teamlib, which was at
its size limit). His rule (2026-12-11 12:24 MT): a file that starts with an effort's name is that effort's; a shared
file carries no effort name.

- The acronym database in the Global Standards folder's Lists: Acronyms Database.csv ("The acronyms .csv name should
  be  Acronyms Database.", 12:09 MT). Acronyms.csv before.
- An effort's standards workbook: {Effort}_Effort_Standards.xlsx ("Match that too", 12:25 MT); a program's:
  {Program}_Program_Standards.xlsx.
Standard library and the app's own modules; nothing leaves the PC."""
import hashlib, os, shutil

import diag


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


DATABASE = "Acronyms Database.csv"               # 4.184.0 (ER4; Nicholas 2026-12-11 12:09 MT): "The acronyms .csv name
OLD_DATABASE = "Acronyms.csv"                    # should be  Acronyms Database." Its name from 4.7.1 to 4.183.
OLDER_PC = ("Another PC that shares this Global Standards folder is on an older version of Stationkeeper: it wrote "
            f"Lists\\{OLD_DATABASE}. This PC read it and keeps {DATABASE}. Update Stationkeeper on that PC.")


def database_file(base, st, last, said):
    """The acronym database's file in the Lists folder. One under its earlier name is renamed once (nothing in it
    changes). When the earlier name is there again, a PC on an older version wrote it: the newer of the two files is
    taken, only the new name is written, the other PC's file is left, and the person is told once."""
    new, old = os.path.join(base, DATABASE), os.path.join(base, OLD_DATABASE)
    if "Lists/" + OLD_DATABASE in last and "Lists/" + DATABASE not in last:
        last["Lists/" + DATABASE] = last["Lists/" + OLD_DATABASE]
    last.pop("Lists/" + OLD_DATABASE, None)
    if not os.path.isfile(old):
        return new
    try:
        if not os.path.isfile(new):
            os.replace(old, new)
            diag.activity("acronym_database_renamed")
            return new
        if sha(old) != sha(new):
            if os.path.getmtime(old) > os.path.getmtime(new):
                shutil.copy2(old, new)
            if not st.get("older_pc_said"):
                st["older_pc_said"] = True
                said.append(OLDER_PC)
    except OSError:                                  # Excel or another PC has it open: used as it is this time
        diag.swallowed()
        return new if os.path.isfile(new) else old
    return new


OLD_EFFORT_BOOK = "{} Effort Formatting.xlsx"   # its name from 4.7.0 to 4.58: renamed once (4.59.0)


def effort_kind(effort_path):
    """4.59.0: what an effort's workbook says it is: Program Standards for a program's (its list is <name>_Program_List),
    Effort Standards for an effort's."""
    import bookreadme as BR
    return BR.PROGRAM if str(effort_path or "").endswith(__import__("programs").LIST_TAIL) else BR.EFFORT


def effort_book_names(effort_path, effort_name):
    """The names an effort's (or program's) workbook has had, the one in use first. 4.184.0 (ER4; Nicholas 2026-12-11
    12:25 MT, "Match that too"): {Effort}_Effort_Standards.xlsx, by the pattern in Settings > Folders and file names;
    a program's is {Program}_Program_Standards.xlsx. Before: "<name> Effort Standards.xlsx" (4.59.0) and
    "<name> Effort Formatting.xlsx" (4.7.0)."""
    kind = effort_kind(effort_path)
    plain = f"{effort_name}_{kind.replace(' ', '_')}.xlsx"
    new = plain
    if kind != __import__("bookreadme").PROGRAM:
        try:
            import folderplan as FP
            got = FP.name_of("effort_standards", {"Effort": effort_name})
            new = got if got.lower().endswith(".xlsx") and got != "Untitled.xlsx" else plain
        except Exception:  # noqa: BLE001  an unreadable plan: the plain name
            diag.swallowed()
    out = [new]
    for n in (plain, f"{effort_name} {kind}.xlsx", OLD_EFFORT_BOOK.format(effort_name)):
        if n not in out:
            out.append(n)
    return out


def effort_book_path(effort_path, effort_name, config_dir=None):
    """The effort's (or program's) workbook (effort_book_names). One under an earlier name is renamed once, with the
    copy the next merge compares with (config_dir); while Excel has it open it is used as it is and renamed the next
    time. With both there, the new name is used."""
    d = os.path.dirname(os.path.abspath(effort_path))
    names = effort_book_names(effort_path, effort_name)
    new = os.path.join(d, names[0])
    if os.path.isfile(new):
        return new
    for n in names[1:]:
        old = os.path.join(d, n)
        if not os.path.isfile(old):
            continue
        try:
            os.replace(old, new)
        except OSError:
            return old
        diag.activity("effort_book_renamed")
        if config_dir:
            import bookmerge as BM
            try:
                if os.path.isfile(BM.base_path(config_dir, old)):
                    os.replace(BM.base_path(config_dir, old), BM.base_path(config_dir, new))
            except OSError:
                diag.swallowed()
        break
    return new
