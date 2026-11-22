import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat()


def snapshot(root, dest):
    manifest = {}
    excluded = {".git", ".venv", "__pycache__", "mutants", ".pytest_cache"}
    names = {".coveragerc", "pytest.ini", "requirements-test.lock.txt"}
    for src in sorted(root.rglob("*")):
        rel = src.relative_to(root)
        if excluded.intersection(rel.parts) or src.is_symlink():
            continue
        if not src.is_file():
            continue
        if src.suffix not in {".py", ".toml", ".ini", ".cfg"} and src.name not in names:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        manifest[str(rel)] = hashlib.sha256(src.read_bytes()).hexdigest()
    return manifest


if len(sys.argv) < 4 or sys.argv[2] != "--":
    raise SystemExit("Usage: record_command.py OUTPUT_DIRECTORY -- COMMAND [ARG ...]")

cwd = Path.cwd().resolve()
output = Path(sys.argv[1]).resolve()
if output == cwd or cwd in output.parents:
    raise SystemExit("Place evidence outside the command working directory")
output.mkdir(parents=True, exist_ok=False)
record = {"cwd": str(cwd), "argv": sys.argv[3:], "started_at": now()}
record["before"] = snapshot(cwd, output / "before")
with (output / "output.log").open("wb") as log:
    try:
        result = subprocess.run(sys.argv[3:], stdout=log, stderr=subprocess.STDOUT)
        record["exit_code"] = result.returncode
    except OSError as exc:
        log.write(str(exc).encode())
        record["exit_code"] = 127
record["finished_at"] = now()
record["after"] = snapshot(cwd, output / "after")
record["output_sha256"] = hashlib.sha256((output / "output.log").read_bytes()).hexdigest()
(output / "command.json").write_text(json.dumps(record, indent=2) + "\n")
raise SystemExit(record["exit_code"])
