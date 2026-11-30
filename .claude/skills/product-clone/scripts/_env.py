"""Shopdy accounts from the repo's .env: pick the environment, never show a password.

Environments: local (development of this skill), staging (default), production (only when the user asks).
Variables per environment: SHOPDY_<ENV>_URL, SHOPDY_<ENV>_EMAIL, SHOPDY_<ENV>_PASSWORD (see .env.example).
A variable set in the process environment wins over the file.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from _common import REPO, die

ENVS = ("local", "staging", "production")
DEFAULT_ENV = "staging"
DEFAULT_URLS = {"local": "http://localhost:5173", "production": "https://admin.shopdy.com"}


def env_file() -> Path:
    return Path(os.environ.get("PRODUCT_CLONE_ENV_FILE") or REPO / ".env")


def parse_env_file(path: Path) -> dict[str, str]:
    """KEY=VALUE lines; blank lines and # comments skipped; surrounding quotes removed."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def load(path: Path | None = None) -> dict[str, str]:
    values = parse_env_file(path or env_file())
    for key, value in os.environ.items():
        if key.startswith("SHOPDY_") and value:
            values[key] = value
    return values


@dataclass(frozen=True)
class Target:
    """One shopdy admin: where it is and how to sign in. repr() never shows the password."""

    name: str
    url: str
    email: str = ""
    password: str = field(default="", repr=False)
    headless: bool = False

    def __str__(self) -> str:
        return f"{self.name} ({self.url})"

    def secrets(self) -> list[str]:
        return [s for s in (self.password,) if s]


def target(name: str | None = None, values: dict[str, str] | None = None, need_login: bool = True) -> Target:
    """The environment to work on. No name = staging. Missing variables = exit 1 naming them."""
    name = (name or DEFAULT_ENV).lower()
    if name not in ENVS:
        die(f"Unknown environment '{name}'. Use one of: {', '.join(ENVS)}.")
    values = load() if values is None else values
    prefix = f"SHOPDY_{name.upper()}_"
    url = (values.get(prefix + "URL") or DEFAULT_URLS.get(name, "")).rstrip("/")
    email = values.get(prefix + "EMAIL", "")
    password = values.get(prefix + "PASSWORD", "")
    missing = [prefix + "URL"] if not url else []
    if need_login:
        missing += [prefix + key for key, val in (("EMAIL", email), ("PASSWORD", password)) if not val]
    if missing:
        die(f"Missing in {env_file()}: {', '.join(missing)}. Fill them in yourself (see .env.example).")
    headless = values.get("SHOPDY_HEADLESS", "0").lower() in ("1", "true", "yes")
    return Target(name=name, url=url, email=email, password=password, headless=headless)


def mask(text: str, secrets: list[str]) -> str:
    """Replace every secret in a message before it is printed or logged."""
    for secret in secrets:
        if secret:
            text = text.replace(secret, "***")
    return text
