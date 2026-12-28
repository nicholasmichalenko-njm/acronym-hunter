"""What this PC remembers for Graphics Review, by effort (4.360.0, open item 286; graphics direction page, "The reviewer's
round trip, tested", The design): the folder Send Review saves to, and each person's pictures still to look at after a
Review Pack was opened. Kept on this PC only, never in a review or a pack: a folder's path and what someone has looked at
are theirs. Standard library only.

A picture needs a person's look when it is new, has a new version (or another file for the same one), or has a new reply in
a thread they are in. Another person's mark or decision alone does not count."""
import json
import os

import grmodel as g

FILE = "review_here.json"
FORMAT = 1                                   # formats.py "review here"
PICTURE, VERSION, REPLY = "New Picture", "New Version", "New Reply"
WHYS = (REPLY, VERSION, PICTURE)             # the later one here is said when there are two


def _in_thread(m, me):
    return m["by"] == me or any(c["by"] == me for c in m["comments"])


def needs(before, after, me):
    """{picture id: why} for what a pack brought that this person should look at. before: None for an effort new here."""
    was = {p["id"]: p for p in (before or {}).get("pics", [])}
    out = {}
    for p in after["pics"]:
        old, cur = was.get(p["id"]), g.newest(p)
        files = {v["id"]: v["file"] for v in old["versions"]} if old else {}
        if files.get(cur["id"]) != cur["file"]:
            by = (cur.get("replaced") or cur)["by"]
            if by != me:
                out[p["id"]] = VERSION if old else PICTURE
                continue
        had = {c["id"] for v in (old or {}).get("versions", []) for m in v["marks"] for c in m["comments"]}
        if any(c["by"] != me and c["id"] not in had for v in g.live_versions(p) for m in v["marks"] if _in_thread(m, me)
               for c in m["comments"]):
            out[p["id"]] = REPLY
    return out


class Here:
    """The file on this PC. A file that cannot be read or written stops nothing: it is remembered while the window is open."""

    def __init__(self, path):
        self.path = path
        self.efforts = self._read()

    def _read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                got = json.load(f)["efforts"]
            return {str(k): self._clean(v) for k, v in got.items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    @staticmethod
    def _clean(e):
        e = e if isinstance(e, dict) else {}
        folder, looks = e.get("folder"), e.get("looks")
        return {"folder": folder if isinstance(folder, str) else "",
                "looks": {str(who): {str(k): why for k, why in pics.items() if why in WHYS}
                          for who, pics in (looks if isinstance(looks, dict) else {}).items() if isinstance(pics, dict)}}

    def _change(self, eid, fn):
        self.efforts.update({k: v for k, v in self._read().items() if k != eid})      # another window's efforts
        fn(self.efforts.setdefault(eid, self._clean(None)))
        tmp = self.path + ".saving"
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"format": FORMAT, "efforts": self.efforts}, f, indent=1, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def folder(self, eid):
        return self.efforts.get(eid, {}).get("folder", "")

    def set_folder(self, eid, folder):
        self._change(eid, lambda e: e.update(folder=folder))

    def looks(self, eid, me):
        return dict(self.efforts.get(eid, {}).get("looks", {}).get(me, {}))

    def add_looks(self, eid, me, new):
        if new:
            def add(e):
                mine = e["looks"].setdefault(me, {})
                for pid, why in new.items():
                    mine[pid] = max(why, mine.get(pid, why), key=WHYS.index)
            self._change(eid, add)

    def seen(self, eid, me, pid):
        if pid in self.looks(eid, me):
            self._change(eid, lambda e: e["looks"][me].pop(pid, None))
