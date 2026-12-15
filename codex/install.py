"""Install a standalone Codex skill and synchronous Kasidit hooks."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

SOURCE = Path(__file__).resolve().parent
PLUGIN = SOURCE.parent / "plugins/kasidit"
HOME = Path.home()
CODEX = Path(os.environ.get("CODEX_HOME") or HOME / ".codex").resolve()
SKILL = HOME / ".agents/skills/kasidit"
CENTER = HOME / ".claude/skills/kasidit/center"
LOGGER = HOME / ".claude/hooks/kasi-log"
RUNTIME = CODEX / "hooks/kasidit"
EVENTS = ("SessionStart", "UserPromptSubmit", "PostToolUse", "Stop")
SHARED = ("kasi-route.py", "kasi-main.py", "kasi-main-check.py", "kasi-status-nudge.py",
          "kasi-verify.py", "kasi-record.py", "kasi_mainfile.py", "kasi_transcript.py")


def registrations(config, digest):
    hooks = config.setdefault("hooks", {})
    command = shlex.join([sys.executable, "-I", str(RUNTIME / "kasi_adapter.py"),
                          "--revision", digest])
    for event in EVENTS:
        groups = hooks.setdefault(event, [])
        label = "Kasidit " + event
        handler = {"type": "command", "command": command, "statusMessage": label}
        if event != "Stop":
            handler["additionalContextLimit"] = 16000
        existing = next((entry for group in groups for entry in group["hooks"]
                         if entry.get("statusMessage") == label
                         and "kasi_adapter.py" in entry.get("command", "")), None)
        if existing is None:
            groups.append({"hooks": [handler]})
        else:
            existing.update(handler)
    return config


def plan():
    files = {}
    for source in sorted((SOURCE / "kasidit").rglob("*")):
        if source.is_file() and source.suffix in (".md", ".yaml"):
            files[SKILL / source.relative_to(SOURCE / "kasidit")] = source.read_bytes()
    for source in [PLUGIN / "defaults/main.md", *sorted((PLUGIN / "defaults/checklists").glob("*.md"))]:
        dest = CENTER / source.relative_to(PLUGIN / "defaults")
        if not dest.exists() and not dest.is_symlink():
            files[dest] = source.read_bytes()
    for name in SHARED:
        files[RUNTIME / "shared" / name] = (PLUGIN / "hooks" / name).read_bytes()
    files[RUNTIME / "shared/build_struc.py"] = (PLUGIN / "skills/kasidit/scripts/build_struc.py").read_bytes()
    for source in sorted((SOURCE / "hooks").glob("*.py")):
        files[RUNTIME / source.name] = source.read_bytes()

    # A changed adapter or shared hook gets a new definition for /hooks review.
    digest = hashlib.sha256()
    for path, data in files.items():
        if RUNTIME in path.parents:
            digest.update(path.name.encode())
            digest.update(data)
    target = CODEX / "hooks.json"
    old = json.loads(target.read_text()) if target.exists() else {}
    new = registrations(deepcopy(old), digest.hexdigest())
    if new != old:
        files[target] = (json.dumps(new, indent=2, ensure_ascii=False) + "\n").encode()
    return files


def install(path, data, backup, dry, mode=0o600):
    if path.is_symlink():
        raise SystemExit(f"Refusing to replace symlink: {path}")
    if path.exists():
        if path.read_bytes() == data:
            return
        if SKILL in path.parents:
            saved = backup / "skill" / path.relative_to(SKILL)
        else:
            saved = backup / "codex" / path.relative_to(CODEX)
        print("Backup", path, "->", saved)
        if not dry:
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved)
    print("Write", path)
    if dry:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        os.fchmod(f.fileno(), mode)
    os.replace(f.name, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show changes without writing or building")
    args = parser.parse_args()
    os.umask(0o077)
    if SKILL.is_symlink():
        raise SystemExit(f"Existing linked skill at {SKILL}. Inspect its target before installing.")
    backup = CODEX / "backups/kasidit" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    if args.dry_run:
        print("[dry-run] No writes or builds")
    files = plan()
    if LOGGER.exists():
        if not LOGGER.is_file() or not os.access(LOGGER, os.X_OK):
            raise SystemExit(f"Expected an executable at {LOGGER}")
        print("Reuse", LOGGER)
    else:
        print("Build tools/kasi_log with cargo --locked ->", LOGGER)
        if not args.dry_run:
            with tempfile.TemporaryDirectory() as target:
                subprocess.run(["cargo", "build", "--locked", "--release", "--manifest-path",
                                str(SOURCE.parent / "tools/kasi_log/Cargo.toml"),
                                "--target-dir", target], check=True)
                install(LOGGER, (Path(target) / "release/kasi-log").read_bytes(), backup, False, 0o700)
    for path, data in files.items():
        install(path, data, backup, args.dry_run)
    print("Prompt logging uses the shared Claude center. Review hooks in Codex /hooks before use.")


if __name__ == "__main__":
    main()
