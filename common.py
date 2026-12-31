"""Small helpers used everywhere: load .env, read and write JSON."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_env(path=ROOT / ".env"):
    """Copy KEY=value lines from .env into the environment. Never prints them."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, equals, value = line.partition("=")
        if equals and not name.strip().startswith("#"):
            value = value.strip().strip("\"'")
            if value:
                os.environ.setdefault(name.strip(), value)


def get_key(name):
    load_env()
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"{name} is missing. Add it to the .env file.")
    return value


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    """Write to a temporary file first, so a crash cannot leave half a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)
