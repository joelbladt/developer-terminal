"""Opt-in structured diagnostic events, without arbitrary payloads."""

import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone

RUN_ID = os.environ.get("DT_RUN_ID", "")
if not re.fullmatch(r"[a-f0-9]{32}", RUN_ID):
    RUN_ID = uuid.uuid4().hex

EVENTS = {
    "configuration": {"started", "planned", "previewed", "completed", "failed", "cache_warning"},
    "download": {"started", "verified", "reused", "failed"},
    "transaction": {"backup_verified", "noop", "committed", "rollback_started", "rollback_failed"},
    "restore": {"started", "completed"},
    "uninstall": {"started", "previewed", "completed"},
}
LEVELS = {"INFO", "WARNING", "ERROR"}


def emit(component, event, level="INFO", *, count=None, code=None):
    if os.environ.get("DT_LOG_FORMAT") != "json":
        return
    if event not in EVENTS.get(component, set()) or level not in LEVELS:
        raise ValueError("Unknown diagnostic event.")
    record = {
        "schema": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "run_id": RUN_ID,
        "level": level,
        "component": component,
        "event": event,
    }
    for key, value in (("count", count), ("code", code)):
        if value is not None:
            if type(value) is not int:
                raise ValueError("Diagnostic metadata must be an integer.")
            record[key] = value
    try:
        print(json.dumps(record, separators=(",", ":")), file=sys.stderr, flush=True)
    except OSError:
        # Diagnostic output must not invalidate an otherwise successful transaction.
        pass
