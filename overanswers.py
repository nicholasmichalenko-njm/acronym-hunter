"""What a person answered about a matrix laid over the solicitation (4.370.0, open item 302, call d): a row covers a
requirement, or it doesn't, and which requirements go in the new version of the matrix. Kept in the effort's working
folder by the words of both (a fingerprint, not the words), so the next version of either keeps every answer whose words
did not change, and asks again about the rest. Standard library only; nothing leaves the PC."""
import datetime

import matrixover as MO
import workspace as W

FILE = "matrix_answers.json"
FORMAT = 1                                            # formats.py "matrix answers"


class Answers:
    def __init__(self, ws):
        self.path = ws.p(FILE) if ws is not None else ""
        self._read()

    def _read(self):
        d = W.read_json(self.path, None) if self.path else None
        self.d = d if isinstance(d, dict) else {}
        for k in ("answers", "add"):
            if not isinstance(self.d.get(k), dict):
                self.d[k] = {}
        self._on = {k.split("|")[0] for k in self.d["answers"]}

    def _save(self):
        if self.path:
            W.write_json(self.path, dict(self.d, format=max(FORMAT, int(self.d.get("format") or 0))))

    def get(self, passage, row):
        """"yes", "no" or "" (not asked, or the words changed since)."""
        if not self._on:
            return ""
        return (self.d["answers"].get(f"{MO.key(passage)}|{MO.key(row)}") or {}).get("a", "")

    def about(self, passage):
        return bool(self._on) and MO.key(passage) in self._on

    def adds(self, passage):
        return bool(self.d["add"]) and MO.key(passage) in self.d["add"]

    def say(self, passage, row, a):
        """Several rows at once: a list of rows."""
        self._read()                                  # the effort can be open in another window of the app
        for r in ([row] if isinstance(row, str) else row):
            self.d["answers"][f"{MO.key(passage)}|{MO.key(r)}"] = {"a": a, "on": f"{datetime.date.today():%Y-%m-%d}"}
        self._on.add(MO.key(passage))
        if a == "yes":
            self.d["add"].pop(MO.key(passage), None)
        self._save()

    def add(self, passage, on):
        self._read()
        if on:
            self.d["add"][MO.key(passage)] = f"{datetime.date.today():%Y-%m-%d}"
        else:
            self.d["add"].pop(MO.key(passage), None)
        self._save()
