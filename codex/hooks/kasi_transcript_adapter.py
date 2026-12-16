"""Project the active Codex turn onto Kasidit's small Claude JSONL reader."""
import json
from pathlib import Path
import shlex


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
                try:
                    row = json.loads(line)
                except (ValueError, RecursionError):
                    active = False
                    items.clear()
                    continue
                if not isinstance(row, dict) or row.get("type") != "event_msg":
                    continue
                data = row.get("payload")
                if not isinstance(data, dict):
                    active = False
                    items.clear()
                    continue
                if data.get("type") == "task_started":
                    active = data.get("turn_id") == turn_id
                    items.clear()
                elif active and data.get("type") == "item_completed" and data.get("turn_id") == turn_id:
                    item = data.get("item")
                    if not isinstance(item, dict) or not item.get("type"):
                        active = False
                        items.clear()
                        continue
                    items.append((row.get("timestamp"), item))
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
    items = current_items(payload.get("transcript_path"), payload.get("turn_id"))
    available = False
    for timestamp, item in items:
        kind = item.get("type")
        if kind == "UserMessage":
            available = True
            emit("user", "prompt", timestamp, item.get("id"))
        elif kind == "AgentMessage":
            if status:
                emit("assistant", [{"type": "text", "text": "status"}], timestamp, item.get("id"))
            elif not payload.get("last_assistant_message") and item.get("phase") == "final_answer":
                final = "".join(x.get("text", "") for x in (item.get("content") or [])
                                if isinstance(x, dict) and x.get("type") == "Text" and isinstance(x.get("text"), str))
        elif kind == "CommandExecution":
            command = item.get("command") or []
            if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
                available = False
                break
            available = True
            shell = Path(command[0]).name in ("sh", "bash", "zsh", "dash", "fish", "ksh")
            wrapped = shell and len(command) == 3 and command[1] in ("-c", "-lc")
            evidence = {"command": command[2] if wrapped else shlex.join(command),
                        "status": item.get("status"), "exit_code": item.get("exit_code")}
            emit("assistant", [{"type": "tool_use", "name": "Bash", "input": evidence}],
                 timestamp, item.get("id"))
        elif kind in ("FileChange", "McpToolCall", "WebSearch", "DynamicToolCall"):
            name = "Edit" if kind == "FileChange" else kind
            emit("assistant", [{"type": "tool_use", "name": name, "input": {}}], timestamp, item.get("id"))
    if not status and final:
        emit("assistant", [{"type": "text", "text": final}])
    return available
