"""The Training library (TL1, 4.272.0; reader training direction, "Training library in Stationkeeper", his card answers of
2026-12-21 09:00 to 09:11 MT): every picture line that will teach the reader, from every effort on this PC and from none.

Lines from an effort stay where they have been kept since 3.76.0, in the effort's training_samples.json and
training_crops (efftrain), and leave with the effort. Lines not in an effort (TL2's sessions on dropped files) live in
the same form in the Training library folder of the Stationkeeper Data folder, each with the sensitivity it was given.
Only efforts whose sensitivity is set and at most CUI are read (the same test as Send training data), and nothing is
read or kept in SCIF-ready; the SCIF build leaves this module out (scifbuild.LEFT_OUT).

Taught yet says where a line stands: Sent (in a training data file made on this PC), In the trainer (taken in by the
reader trainer on this PC), or Not yet. Picture samples only (his card 2): rules and matrix learning stay on their own
pages. Rules only (No AI); nothing leaves the PC."""
import json, os

import efftrain as ET

FOLDER = "Training library"
LOOSE = "Not in an effort"
KIND_WORDS = {"misread": "Misread", "missed": "Missed", "confirmed": "Confirmed", "not text": "Not text", "part": "Part of a term"}
TAUGHT_WORDS = ("Sent", "In the trainer", "Not yet")


def loose_root(data_dir):
    """The folder of the lines not in an effort (made when the first one is kept)."""
    return os.path.join(data_dir, FOLDER) if data_dir else ""


def ok():
    """Training data may be kept and shown on this PC: never in SCIF-ready, and only in a program that has the training
    code (the SCIF build has none)."""
    import secure
    import scifbuild
    return not secure.ACTIVE and scifbuild.has("trainlib")


def sources(registry, data_dir):
    """([(where it came from, samples folder)], [efforts left out]): every effort on this PC allowed to give training
    data (its sensitivity set and at most CUI), then the lines not in an effort."""
    import trainpack as TP
    import workspace as W
    g = type("Gather", (TP.TrainingGather,), {})()
    g.efforts, g.matrix = registry, None
    out = []
    for n in (registry.names() if registry is not None else []):
        inf = registry.get(n) or {}
        if inf.get("path") and g.tp_effort_ok(n, inf["path"]):
            d = W.data_dir_for(inf["path"])
            if os.path.isdir(d) and all(d != r for _n, r in out):
                out.append((n, d))
    lr = loose_root(data_dir)
    if lr:
        out.append((LOOSE, lr))
    return out, list(getattr(g, "tp_left_out", []))


def sent_ids(config_dir):
    """The ids of the samples already in a training data file made on this PC (trainpack's "es:" keys)."""
    import trainpack as TP
    return {k[3:] for k in TP.load_state(config_dir)["sent"] if str(k).startswith("es:")}


def trainer_ids(data_dir):
    """The ids the reader trainer on this PC has taken in (training_data/from_efforts.json; none elsewhere)."""
    try:
        with open(os.path.join(data_dir, "training_data", "from_efforts.json"), encoding="utf-8") as f:
            d = json.load(f)
        return set(d.get("ids", [])) if isinstance(d, dict) else set()
    except (OSError, ValueError):
        return set()


def rows(srcs, sent=(), trainer=()):
    """Every line in the library, newest first: {id, kind, read, right, from, when, crop (full path or ""), taught,
    root}. Picture samples only: a line with no picture is not shown (it teaches no reader line)."""
    sent, trainer = set(sent), set(trainer)
    out = []
    for name, root in srcs:
        for x in ET.load(root):
            sid = x.get("id")
            crop = os.path.join(root, *str(x.get("crop") or "").split("/")) if x.get("crop") else ""
            if not sid or not crop or not os.path.isfile(crop):
                continue
            taught = "In the trainer" if sid in trainer else ("Sent" if sid in sent else "Not yet")
            out.append({"id": sid, "kind": x.get("kind", ""), "read": x.get("read", ""), "right": x.get("right", ""),
                        "from": name, "when": x.get("when", ""), "crop": crop, "taught": taught, "root": root,
                        "level": x.get("level")})
    out.sort(key=lambda r: r["when"], reverse=True)
    return out


def counts(lines):
    """{"lines", "waiting", "teach"}: lines in the library, lines not yet sent or taken in, and lines whose kind teaches
    the reader a line (misread, missed, confirmed)."""
    return {"lines": len(lines), "waiting": sum(1 for r in lines if r["taught"] == "Not yet"),
            "teach": sum(1 for r in lines if r["kind"] in ET.TEACH)}


def reader_state(config_dir, data_dir):
    """The reader in use: {"lines": the lines it was taught from or None, "score": words read right after its last
    teaching (percent) or None, "version": the shared reader's number or None}. Known only where it was taught (the
    trainer's report) or taken from the linked folder (its version)."""
    out = {"lines": None, "score": None, "version": None}
    for p in (os.path.join(data_dir, "training_data", "model", "training_report.json"),
              os.path.join(config_dir, "models", "training_report.json")):
        try:
            with open(p, encoding="utf-8") as f:
                r = json.load(f)
        except (OSError, ValueError):
            continue
        out["lines"] = r.get("train_lines") or r.get("samples")
        out["score"] = r.get("words_correct_after_pct")
        break
    try:
        import readerfolder as RF
        out["version"] = RF.in_use(config_dir) or None
    except Exception:
        pass
    return out


def fix(row, text):
    """Fix the text of one line. Returns the sample or None."""
    return ET.fix_at(row["root"], row["id"], text)


def remove(row):
    """Remove one line (and its picture) from where it is kept. True when it was there."""
    return ET.remove_at(row["root"], row["id"])
