"""Real terms check (Nicholas 2026-12-14: "Including acronyms. Never to be stored on GitHub. Nothing").

Run on your own PC, by yourself: it compares the terms in your real acronym list against every version of every file
in the git clones you name (all branches, all history) and says where any of them appear. Your list is read on this PC
only; nothing is sent anywhere and nothing is written. Terms are shown only in this window.

    python tools\\real_terms_check.py --list "<your acronym list .csv or .xlsx>" <clone> [<clone> ...]
    python tools\\real_terms_check.py --list "...\\Acronyms Database.csv" . ..\\StationkeeperMacros ..\\stationkeeper-knowledge

Only terms of 3 or more characters that are not plain English words (assets/common_words.txt) are looked for, as whole
words, matching case. A hit is a term to look at, not proof of a leak: many acronyms are public. Standard library only
(openpyxl for an .xlsx list, when it is installed)."""
import argparse
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def read_terms(path):
    terms = []
    if path.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True)
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                if row and row[0] is not None:
                    terms.append(str(row[0]).strip())
    else:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.reader(f):
                if row:
                    terms.append(row[0].strip())
    common = set()
    try:
        with open(os.path.join(ROOT, "assets", "common_words.txt"), encoding="utf-8") as f:
            common = {w.strip().lower() for w in f if w.strip()}
    except OSError:
        pass
    out = {t for t in terms if len(t) >= 3 and t.lower() not in common and t.lower() not in ("term", "acronym")}
    return sorted(out)


def blobs(repo):
    """(path, blob id) for every file in every commit on every ref, each blob once."""
    r = subprocess.run(["git", "-C", repo, "rev-list", "--all", "--objects"], capture_output=True, text=True, check=True)
    seen = {}
    for line in r.stdout.splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[0] not in seen:
            seen[parts[0]] = parts[1]
    return seen


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("repos", nargs="+")
    a = ap.parse_args(argv)
    terms = read_terms(a.list)
    if not terms:
        print("No terms read from the list.")
        return 2
    rx = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)) + r")(?![A-Za-z0-9])")
    total = 0
    for repo in a.repos:
        objs = blobs(repo)
        kinds = subprocess.run(["git", "-C", repo, "cat-file", "--batch-check"], input="\n".join(objs),
                               capture_output=True, text=True).stdout.split("\n")
        ids = [k.split()[0] for k in kinds if k.split()[1:2] == ["blob"]]
        hits = {}
        for oid in ids:
            data = subprocess.run(["git", "-C", repo, "cat-file", "blob", oid], capture_output=True).stdout
            if b"\0" in data[:8000] or len(data) > 20 * 1024 * 1024:
                continue
            found = set(rx.findall(data.decode("utf-8", "replace")))
            if found:
                hits.setdefault(objs[oid], set()).update(found)
        print(f"== {repo}: {len(ids)} file versions read, {len(hits)} paths with a term from your list")
        for path in sorted(hits):
            print(f"  {path}: {', '.join(sorted(hits[path])[:12])}{' ...' if len(hits[path]) > 12 else ''}")
        total += len(hits)
    print(f"Checked {len(terms)} terms. {'Nothing found.' if not total else 'Look at the paths above.'}")
    return 0 if not total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
