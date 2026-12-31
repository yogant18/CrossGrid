"""Look for API keys in the files about to be committed. Never prints a key."""
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = [
    re.compile(rb"AIza[0-9A-Za-z_\-]{30,}"),        # Google key, old style
    re.compile(rb"\bAQ\.[0-9A-Za-z_\-]{20,}"),      # Google key, new style
    re.compile(rb"fna_live_[0-9A-Za-z_\-]{8,}"),    # freenewsapi.ai key
    re.compile(rb"_API_KEY[\"']?\s*[=:]\s*[\"']?[0-9A-Za-z_\-.]{16,}"),
]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def real_keys():
    """Values from .env, so a key in any format is caught."""
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    env = root / ".env"
    if not env.exists():
        return []
    values = [line.partition(b"=")[2].strip().strip(b"\"'")
              for line in env.read_bytes().splitlines() if not line.startswith(b"#")]
    return [v for v in values if len(v) >= 8]


def main():
    problems, keys = [], real_keys()
    names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    for name in filter(None, names.decode("utf-8").split("\0")):
        base = name.rsplit("/", 1)[-1]
        if base.startswith(".env") and base != ".env.example":
            problems.append(f"{name}: .env files must not be committed")
        content = git("show", f":{name}")
        if any(p.search(content) for p in PATTERNS) or any(k in content for k in keys):
            problems.append(f"{name}: looks like it contains an API key")
    for problem in problems:
        print("COMMIT BLOCKED -", problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
