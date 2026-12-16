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
          "kasi-verify.py", "kasi-record.py", "kasi_mainfile.py", "kasi_transcript.py",
          "kasi_records.py")


def owned_handler(entry, event):
    if entry.get("type") != "command" or entry.get("statusMessage") != "Kasidit " + event:
        return False
    try:
        argv = shlex.split(entry.get("command") or "")
    except ValueError:
        return False
    return (len(argv) == 5 and argv[1:4] == ["-I", str(RUNTIME / "kasi_adapter.py"), "--revision"]
            and len(argv[4]) == 64 and all(c in "0123456789abcdef" for c in argv[4]))


def unregister(config):
    hooks = config.get("hooks", {})
    for event in EVENTS:
        groups = hooks.get(event, [])
        for group in list(groups):
            entries = group["hooks"]
            kept = [entry for entry in entries if not owned_handler(entry, event)]
            if kept == entries:
                continue
            if kept:
                group["hooks"] = kept
            else:
                groups.remove(group)
                if not groups:
                    del hooks[event]
    return config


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
                         if owned_handler(entry, event)), None)
        if existing is None:
            groups.append({"hooks": [handler]})
        else:
            existing.update(handler)
    return config


def managed_files():
    files = {}
    for source in sorted((SOURCE / "kasidit").rglob("*")):
        if source.is_file() and source.suffix in (".md", ".yaml"):
            files[SKILL / source.relative_to(SOURCE / "kasidit")] = source.read_bytes()
    for name in SHARED:
        files[RUNTIME / "shared" / name] = (PLUGIN / "hooks" / name).read_bytes()
    files[RUNTIME / "shared/build_struc.py"] = (PLUGIN / "skills/kasidit/scripts/build_struc.py").read_bytes()
    for source in sorted((SOURCE / "hooks").glob("*.py")):
        files[RUNTIME / source.name] = source.read_bytes()

    return files


def config_changes(digest):
    target = CODEX / "hooks.json"
    if target.is_symlink():
        raise SystemExit(f"Refusing to change symlink: {target}")
    old = json.loads(target.read_text()) if target.exists() else {}
    config = deepcopy(old)
    if digest is None:
        unregister(config)
    else:
        registrations(config, digest)
    if config != old:
        data = (json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode()
        return {target: data}
    return {}


def runtime_digest(files):
    # A changed adapter or shared hook gets a new definition for /hooks review.
    digest = hashlib.sha256()
    for path, data in files.items():
        if RUNTIME in path.parents:
            digest.update(path.name.encode())
            digest.update(data)
    return digest.hexdigest()


def save_backup(path, backup, dry):
    if SKILL in path.parents:
        saved = backup / "skill" / path.relative_to(SKILL)
    else:
        saved = backup / "codex" / path.relative_to(CODEX)
    print("Backup", path, "->", saved)
    if not dry:
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, saved)


def uninstall(files, backup, dry):
    for target, data in config_changes(None).items():
        install(target, data, backup, dry)
    directories = set()
    for path, data in files.items():
        if not path.exists() and not path.is_symlink():
            continue
        if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
            print("Keep modified or linked file", path)
            continue
        save_backup(path, backup, dry)
        print("Remove", path)
        if not dry:
            path.unlink()
            directories.update(d for d in path.parents if d in (SKILL, RUNTIME)
                               or SKILL in d.parents or RUNTIME in d.parents)
    for directory in sorted(directories, key=lambda d: len(d.parts), reverse=True):
        try:
            directory.rmdir()
        except OSError:
            pass  # Keep directories containing custom files.
    print("Shared center, logger and Codex trust settings preserved.")


def install(path, data, backup, dry, mode=0o600):
    if path.is_symlink():
        raise SystemExit(f"Refusing to replace symlink: {path}")
    if path.exists():
        if path.read_bytes() == data:
            return
        save_backup(path, backup, dry)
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
    parser.add_argument("--uninstall", action="store_true", help="remove unchanged Codex files and owned handlers")
    args = parser.parse_args()
    os.umask(0o077)
    backup = CODEX / "backups/kasidit" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    if args.dry_run:
        print("[dry-run] No writes or builds")
    files = managed_files()
    for path in files:
        for parent in path.parents:
            if parent in (HOME, CODEX):
                break
            if parent.is_symlink():
                raise SystemExit(f"Refusing to follow linked directory: {parent}")
    if args.uninstall:
        uninstall(files, backup, args.dry_run)
        return
    for source in [PLUGIN / "defaults/main.md", *sorted((PLUGIN / "defaults/checklists").glob("*.md"))]:
        dest = CENTER / source.relative_to(PLUGIN / "defaults")
        if not dest.exists() and not dest.is_symlink():
            files[dest] = source.read_bytes()
    files.update(config_changes(runtime_digest(files)))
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
    print("Prompt history is scoped to the project. Review hooks in Codex /hooks before use.")


if __name__ == "__main__":
    main()
