"""Project the active Codex turn onto Kasidit's small Claude JSONL reader."""
import json
from pathlib import Path


def current_items(path, turn_id):
    """Only accept completed items for this turn. Never evaluate tool call source."""
    if not path or not turn_id:
        return []
    items = []
    active = False
    # Bound work on large resumed sessions. A missing boundary means no evidence.
    try:
        with Path(path).open("rb") as f:
            size = f.seek(0, 2)
            f.seek(max(0, size - 8 * 1024 * 1024))
            for line in f:
                if b'"event_msg"' not in line:
                    continue
                try:
                    row = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if row.get("type") != "event_msg":
                    continue
                data = row["payload"]
                if data.get("type") == "task_started":
                    active = data.get("turn_id") == turn_id
                    items.clear()
                elif active and data.get("type") == "item_completed" and data.get("turn_id") == turn_id:
                    items.append((row.get("timestamp"), data["item"]))
    except OSError:
        return []
    return items


def project(payload, stream):
    """Omit user input, reasoning, tool outputs and prior turns from the temporary file."""
    status = payload["hook_event_name"] == "PostToolUse"

    def emit(role, content, timestamp=None, uid=None):
        row = {"type": role, "message": {"content": content}, "timestamp": timestamp, "uuid": uid}
        stream.write(json.dumps(row) + "\n")

    final = payload.get("last_assistant_message")
    for timestamp, item in current_items(payload.get("transcript_path"), payload.get("turn_id")):
        kind = item.get("type")
        if kind == "UserMessage":
            emit("user", "prompt", timestamp, item["id"])
        elif kind == "AgentMessage":
            if status:
                emit("assistant", [{"type": "text", "text": "status"}], timestamp, item["id"])
            elif not payload.get("last_assistant_message") and item.get("phase") == "final_answer":
                final = "".join(x.get("text", "") for x in item["content"] if x.get("type") == "Text")
        elif kind == "CommandExecution":
            command = item.get("command") or []
            if command and item.get("status") in ("completed", "failed"):
                cmd = command[-1] if len(command) >= 3 and command[1] in ("-c", "-lc") else " ".join(command)
                emit("assistant", [{"type": "tool_use", "name": "Bash",
                                    "input": {"command": cmd}}], timestamp, item["id"])
        elif kind in ("FileChange", "McpToolCall", "WebSearch", "DynamicToolCall"):
            name = "Edit" if kind == "FileChange" else kind
            emit("assistant", [{"type": "tool_use", "name": name, "input": {}}], timestamp, item["id"])
    if not status and final:
        emit("assistant", [{"type": "text", "text": final}])
