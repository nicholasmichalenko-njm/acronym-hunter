"""The hand-off to the reader trainer (TR3, 4.164.0; LR2 of the acronyms direction): what Stationkeeper has saved to
teach the reader, and Teach the reader..., which opens Stationkeeper Training on Samples with every allowed effort on
this PC already learned. The trainer is admin only (TR1): it is found only where it is installed, so the button shows
only on his PCs. Standard library only; nothing leaves the PC."""
import glob, os, subprocess, sys

EXE = "StationkeeperTraining.exe"
ARG = "--learn-efforts"
CORRECTIONS = ("misread", "not text", "part", "missed")


def command(base_dir, frozen=None):
    """How to start the trainer on this PC, or None where it is not installed: beside Stationkeeper (the same folder), in a
    folder beside Stationkeeper's (two unzipped packages side by side, the newest first), or, from the source,
    skqt_training.py."""
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if not frozen:
        src = os.path.join(base_dir, "skqt_training.py")
        return [sys.executable, src] if os.path.isfile(src) else None
    here = os.path.join(base_dir, EXE)
    if os.path.isfile(here):
        return [here]
    near = sorted(glob.glob(os.path.join(os.path.dirname(os.path.normpath(base_dir)), "*", EXE)),
                  key=lambda p: os.path.getmtime(p), reverse=True)
    return [near[0]] if near else None


def saved(roots):
    """What the efforts in roots have saved to teach the reader: {"corrections", "confirmed", "efforts"}."""
    import efftrain as ET
    c = k = e = 0
    for r in roots:
        rows = ET.load(r)
        c += sum(1 for x in rows if x.get("kind") in CORRECTIONS)
        k += sum(1 for x in rows if x.get("kind") == "confirmed")
        e += 1 if rows else 0
    return {"corrections": c, "confirmed": k, "efforts": e}


def start(cmd, popen=subprocess.Popen):
    """Open the trainer on Samples, every allowed effort learned. Returns the process."""
    return popen(list(cmd) + [ARG], close_fds=True)
