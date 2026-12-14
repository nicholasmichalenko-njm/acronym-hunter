"""Release guard (2026-12-14; Nicholas 2026-12-14: "Is the production datum making it to GitHub, if so it needs to never
reach GitHub"; "Including acronyms. Never to be stored on GitHub. Nothing").

Looks inside every file about to be published (a release zip, an update pack, any file) and refuses it when it is, or
holds, a Production Datum (a Global Standards version file .skgs, a Global Standards folder, its manifest or notice, the
values file, a team data file) or an acronym list. build.ps1 runs it on what it made before the checksums are written,
and the publish script runs it again on what it uploads. Exit 0: clean. Exit 1: refused, with the file and member named.

    python tools\\release_guard.py <file> [<file> ...]

Standard library only. Nothing leaves the PC."""
import os
import re
import sys
import zipfile

# file names that are a Datum, a part of one, team data, or an acronym list (checked on the base name, lower case)
BAD_NAME = re.compile(
    r"(\.skgs|\.skdata|\.skteam|\.sklib|\.skknow|\.sktrain)(\.part)?$"
    r"|^(global_standards|global_notice|datum_values|custom_dictionaries|production_standards|team_bins|author_list"
    r"|suggestion_rules|wall_of_truth|acronym_not_terms)\.json$"
    r"|^(banned_words|acronym_history)\.csv$"
    r"|production datum|global standards version"
    r"|acronym.*\.(csv|xlsx|xls|xlsm|docx|doc|json|txt|zip)$")
# folders whose contents are a Datum's parts or the team's data
BAD_DIR = re.compile(r"(^|/)(production_parts|template_library|data_backups|team_backups|knowledge_backups"
                     r"|global standards|production datum[^/]*|stationkeeper data|efforts|config)/", re.I)


def bad_member(name):
    """Why a path (a file or an archive member) may not be published, or ''."""
    p = name.replace("\\", "/")
    base = p.rsplit("/", 1)[-1].lower()
    if base.endswith("_sha256.txt") or base.endswith("_sbom.cdx.json"):
        return ""
    if BAD_NAME.search(base):
        return "a Production Datum, team data or acronym list file"
    if BAD_DIR.search(p.lower()):
        return "inside a folder that holds the team's data"
    return ""


def check(path):
    """[(where, why)] for one file to be published; empty when it is clean."""
    out = []
    why = bad_member(os.path.basename(path))
    if why:
        out.append((path, why))
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                m = n.replace("\\", "/")
                inner = bad_member(m.split("/", 1)[1] if "/" in m else m)   # the zip's own top folder is not judged
                if inner:
                    out.append((f"{path} :: {n}", inner))
                elif n.lower().endswith((".zip", ".skupdate")):
                    import tempfile
                    with tempfile.TemporaryDirectory() as t:
                        q = os.path.join(t, os.path.basename(n))
                        with open(q, "wb") as f:
                            f.write(z.read(n))
                        out += [(f"{path} :: {w}", y) for w, y in check(q)]
    return out


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    found = []
    for p in argv:
        if not os.path.isfile(p):
            print(f"RELEASE GUARD: no such file: {p}")
            return 1
        found += check(p)
    for where, why in found:
        print(f"RELEASE GUARD REFUSED: {where}: {why}")
    if found:
        print("RELEASE GUARD FAILED: nothing is published. The Production Datum and acronym lists never go to GitHub.")
        return 1
    print(f"Release guard passed: {len(argv)} file(s), no Production Datum, team data or acronym list")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
