"""Small helpers used everywhere: load .env, read and write JSON, send requests."""
import json
import os
import time
import urllib.error
import urllib.request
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


def http_json(url, headers, body=None, tries=40, wait=15, sleep=time.sleep):
    """Send one request. Returns (status, data).

    If the network is down we wait and try again, for up to about 10 minutes.
    """
    data = json.dumps(body).encode("utf-8") if body is not None else None
    for attempt in range(1, tries + 1):
        request = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=180) as reply:
                return reply.status, json.loads(reply.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            try:
                return error.code, json.loads(error.read().decode("utf-8"))
            except ValueError:
                return error.code, {}
        except (OSError, ValueError) as error:
            print(f"  network problem ({type(error).__name__}), try {attempt}/{tries}", flush=True)
            if attempt < tries:
                sleep(wait)
    raise StopRun("The network is down. Progress is saved. Run the same command later.")


class StopRun(Exception):
    """Stop cleanly. Everything finished so far is already saved."""
