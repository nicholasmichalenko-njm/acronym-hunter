"""What the author packet and Everything for this section need from the window: the effort's marking and its record.
(3.37.0 made the kickoff packets here; 4.100.0, decision 101: the kickoff packet is retired and the author packet is
sent from the Authors page, skqt/authorspage.py.) Rules only, no AI."""
import diag


def marking_of(host):
    """The effort's marking for the top and bottom of every page, or None."""
    try:
        import branding as BR, effortrec as R
        mk = BR.marking(BR.identity(R.Record(host.ws.root))["sensitivity"])
        return (mk[0], "502B85" if mk[1] == "cui" else "9A4508") if mk else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def record_of(host):
    try:
        import effortrec as R
        return R.Record(host.ws.root) if host.ws is not None else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None
