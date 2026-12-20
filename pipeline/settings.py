"""Settings: config.toml (public, editable) and secrets (.env locally, GitHub secrets in Actions)."""
import os
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
CACHE.mkdir(exist_ok=True)


def config() -> dict:
    with open(ROOT / "config.toml", "rb") as f:
        return tomllib.load(f)


def secret(name: str, required: bool = True) -> str | None:
    """Read a secret from the environment (GitHub Actions) or the local .env file. Never printed."""
    value = os.environ.get(name)
    env_file = ROOT / ".env"
    if not value and env_file.exists():
        m = re.search(rf'^\s*{name}\s*=\s*"?([^"\n]*)"?', env_file.read_text(), re.M)
        value = m.group(1).strip() if m else None
    if required and not value:
        raise SystemExit(f"Missing secret {name}: add it to .env (local) or GitHub Actions secrets")
    return value
