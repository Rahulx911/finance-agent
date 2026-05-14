"""
Tiered memory layer — persists to disk as JSON.
Three tiers: facts (user info), commitments (plans), snapshots (point-in-time data).
Design: append-only ledger with timestamps for staleness detection.
"""

import json, os, time
from datetime import datetime, timezone

_DEFAULT_PATH = "memory.json"
def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def load(path: str = _DEFAULT_PATH) -> dict:
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {"facts": [], "commitments": [], "snapshots": []}
def save(store: dict, path: str = _DEFAULT_PATH) -> None:
    with open(path, "w") as f:
        json.dump(store, f, indent=2, ensure_ascii=False)
def add_fact(store: dict, content: str, source_turn: int) -> None:
    store["facts"].append(
        {"content": content, "recorded_at": _now_iso(), "source_turn": source_turn}
    )
def add_commitment(store: dict, what: str, deadline: str | None, source_turn: int) -> None:
    store["commitments"].append(
        {"what": what, "deadline": deadline, "status": "active",
         "recorded_at": _now_iso(), "source_turn": source_turn}
    )
def add_snapshot(store: dict, label: str, data: dict, session_date: str) -> None:
    store["snapshots"].append(
        {"label": label, "data": data, "as_of": session_date,
         "recorded_at": _now_iso()}
    )
def render_for_prompt(store: dict) -> str:
    """Compile memory into a block the agent can read inside its system prompt."""
    if not any(store.values()):
        return "(No prior memory.)"
    parts = []
    if store["facts"]:
        parts.append("## Known facts about the user")
        for f in store["facts"]:
            parts.append(f"- {f['content']}  (learned {f['recorded_at'][:10]})")
    if store["commitments"]:
        parts.append("\n## User commitments / plans")
        for c in store["commitments"]:
            dl = f" by {c['deadline']}" if c.get("deadline") else ""
            parts.append(f"- [{c['status'].upper()}] {c['what']}{dl}  (recorded {c['recorded_at'][:10]})")
    if store["snapshots"]:
        parts.append("\n## Financial snapshots (MAY BE STALE — re-check with tools)")
        for s in store["snapshots"]:
            parts.append(f"- {s['label']} as of {s['as_of']}: {json.dumps(s['data'])}")
    return "\n".join(parts)
