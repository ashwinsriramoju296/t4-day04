"""JSON decision store shared by the three t4d4 deployment services.

Each decision is appended as one event with an id, a UTC timestamp, the input
record, and the decision output. Writes are atomic (temp file + replace).
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone


class DecisionStore:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> dict:
        if not os.path.exists(self.path):
            return {"events": []}
        with open(self.path, encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict) or not isinstance(data.get("events"), list):
            raise ValueError(f"store file {self.path} is not a valid decision store")
        return data

    def append(self, deployment: str, client_input: dict, decision: dict) -> dict:
        if not isinstance(client_input, dict) or not isinstance(decision, dict):
            raise ValueError("client_input and decision must be objects")
        data = self.load()
        event = {
            "event_id": uuid.uuid4().hex,
            "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "deployment": deployment,
            "client_input": client_input,
            "synthetic_input": bool(client_input.get("synthetic", False)),
            "decision": decision,
        }
        data["events"].append(event)
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return event

    def events_for(self, deployment: str) -> list[dict]:
        return [e for e in self.load()["events"] if e.get("deployment") == deployment]
