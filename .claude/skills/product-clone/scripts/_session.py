"""The shopdy admin in a Playwright browser, signed in, and its own /api called from inside the page.

with Session(target, guard) as s:
    s.ensure_logged_in()            # exit 4 when the saved profile is signed out (run admin.py login)
    s.api("POST", "/products", {...})   # -> the response's `data`; ApiError on 4xx/5xx
    s.upload(path)                  # POST /api/media/upload (multipart) -> media {id, url, …}

One persistent profile per environment (downloads/product-clone/.profile-<env>/): sign in once. Every request to
/api that is not a GET goes through `guard(method, path) -> str | None` (None = allowed, else the reason it is
blocked): page requests via context.route, uploads explicitly (context.request bypasses routes).
"""

from __future__ import annotations

import mimetypes
import re
import sys
import time
from pathlib import Path
from typing import Any, Callable

from _common import GUARD_BLOCKED, NOT_LOGGED_IN, die, jobs_dir
from _env import Target, mask

Guard = Callable[[str, str], "str | None"]
SECRET = re.compile(r"(Bearer\s+|accessToken=|refreshToken=|\"accessToken\":\s*\")[A-Za-z0-9._\-]+")
WAITS = (3, 6, 10, 15)  # seconds between tries: a local API restart (file watcher) takes ~10-30 s


def scrub(text: str) -> str:
    """Playwright errors print the whole request, token and cookies included: keep the first line, hide secrets."""
    return SECRET.sub(r"\1***", str(text).split("\nCall log:")[0])[:600]


class NetworkError(RuntimeError):
    """The admin did not answer (restarting, offline). The message is already scrubbed."""
AUTH_JS = """() => { try { const a = JSON.parse(localStorage.getItem('adlux:auth') || 'null');
  const s = (a && a.state) || {}; return { token: s.accessToken || null, workspaceId: s.workspaceId || null }; }
  catch { return { token: null, workspaceId: null }; } }"""


class ApiError(RuntimeError):
    def __init__(self, method: str, path: str, status: int, payload: Any):
        self.status, self.payload = status, payload
        err = payload.get("error") if isinstance(payload, dict) else payload
        super().__init__(f"{method} /api{path} -> {status}: {str(err)[:300]}")


def profile_dir(env_name: str) -> Path:
    return jobs_dir() / f".profile-{env_name}"


class Session:
    def __init__(self, target: Target, guard: Guard | None = None, headless: bool | None = None,
                 viewport: dict[str, int] | None = None):
        self.target = target
        self.base = target.url
        self.guard = guard
        self.headless = target.headless if headless is None else headless
        self.viewport = viewport or {"width": 1440, "height": 900}
        self.blocked: list[str] = []

    def __enter__(self) -> "Session":
        from playwright.sync_api import sync_playwright

        folder = profile_dir(self.target.name)
        folder.mkdir(parents=True, exist_ok=True)
        self._pw = sync_playwright().start()
        # One profile cannot be opened twice: run one admin command at a time.
        self.ctx = self._pw.chromium.launch_persistent_context(
            str(folder), headless=self.headless, viewport=self.viewport, accept_downloads=False)
        self.ctx.set_default_timeout(30_000)
        self.ctx.route("**/api/**", self._route)
        self.page = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        return self

    def __exit__(self, *exc: Any) -> None:
        try:
            self.ctx.close()
        finally:
            self._pw.stop()

    # ── guard ────────────────────────────────────────────────────────────────

    def _check(self, method: str, path: str) -> str | None:
        if method.upper() in ("GET", "HEAD", "OPTIONS") or self.guard is None:
            return None
        return self.guard(method.upper(), path)

    def _route(self, route: Any) -> None:
        req = route.request
        path = req.url.split("/api", 1)[-1].split("?", 1)[0]
        reason = self._check(req.method, path)
        if reason:
            self.blocked.append(f"{req.method} /api{path}: {reason}")
            route.abort()
        else:
            route.continue_()

    # ── sign-in ──────────────────────────────────────────────────────────────

    def goto(self, path: str) -> None:
        self.page.goto(f"{self.base}{path}", wait_until="domcontentloaded")

    def auth(self) -> dict[str, str | None]:
        return self.page.evaluate(AUTH_JS)

    def logged_in(self) -> bool:
        return bool(self.auth().get("token")) and "/login" not in self.page.url

    def ensure_logged_in(self) -> None:
        self.goto("/products")
        try:
            self.page.wait_for_load_state("networkidle", timeout=10_000)
        except Exception:  # noqa: BLE001 - an app with an open socket never goes idle
            pass
        if not self.logged_in():
            die(f"Not signed in to {self.target}. Run: admin.py login --env {self.target.name}", NOT_LOGGED_IN)

    def login(self, wait_s: int = 300) -> str:
        """Email + password from .env; without them (or on a captcha) the user signs in in the window."""
        self.goto("/products")
        self.page.wait_for_timeout(1500)
        if self.logged_in():
            return "already signed in (saved profile)"
        if "/login" not in self.page.url:
            self.goto("/login")
        typed = bool(self.target.email and self.target.password)
        if typed:
            self.page.get_by_test_id("login-email").fill(self.target.email)
            self.page.get_by_test_id("login-password").fill(self.target.password)
            self.page.get_by_test_id("login-submit").click()
        else:
            print(f"Sign in by hand in the browser window ({wait_s // 60} min).", file=sys.stderr)
        try:
            self.page.wait_for_function(
                "() => { try { const a = JSON.parse(localStorage.getItem('adlux:auth') || 'null');"
                " return !!(a && a.state && a.state.accessToken) && !location.pathname.startsWith('/login'); }"
                " catch { return false; } }",
                timeout=(30 if typed else wait_s) * 1000)
        except Exception:  # noqa: BLE001
            alert = self.page.locator("[role=alert], .text-destructive").first
            msg = alert.inner_text() if alert.count() else "no redirect after sign-in"
            die(mask(f"login failed: {msg}", self.target.secrets()), NOT_LOGGED_IN)
        return "signed in with .env" if typed else "signed in by hand"

    # ── the admin's own API ─────────────────────────────────────────────────

    def _retrying(self, send: Callable[[], tuple[int, Any]], retry: bool) -> tuple[int, Any]:
        """Run `send`; on a network error or a bare 5xx (proxy while the API restarts) try again, if allowed."""
        for wait in (*WAITS, None):
            try:
                status, payload = send()
            except Exception as exc:  # noqa: BLE001 - playwright raises its own Error type
                if not retry or wait is None:
                    raise NetworkError(scrub(exc)) from None
                time.sleep(wait)
                continue
            transient = status >= 500 and not (isinstance(payload, dict) and payload.get("error"))
            if transient and retry and wait is not None:
                time.sleep(wait)
                continue
            return status, payload
        raise NetworkError("unreachable")

    def api(self, method: str, path: str, body: Any = None, retry: bool = True) -> Any:
        """Same-origin fetch with the app's token. Returns `data` of {success, data}.
        retry=False for a request that must not run twice (creating a product)."""
        reason = self._check(method, path)
        if reason:
            die(f"guard blocked {method} /api{path}: {reason}", GUARD_BLOCKED)
        status, payload = self._retrying(lambda: self._fetch(method, path, body), retry)
        return self._unwrap(method, path, status, payload)

    def _fetch(self, method: str, path: str, body: Any) -> tuple[int, Any]:
        res = self.page.evaluate(
            """async ([method, path, body, authJs]) => {
                const a = (new Function('return (' + authJs + ')()'))();
                const headers = { 'Content-Type': 'application/json' };
                if (a.token) headers['Authorization'] = 'Bearer ' + a.token;
                if (a.workspaceId) headers['x-workspace-id'] = a.workspaceId;
                const r = await fetch('/api' + path, { method, headers,
                    body: body == null ? undefined : JSON.stringify(body) });
                let json = null; try { json = await r.json(); } catch {}
                return { status: r.status, json };
            }""",
            [method.upper(), path, body, AUTH_JS],
        )
        return res["status"], res["json"]

    def upload(self, file: Path, endpoint: str = "/media/upload", field: str = "file") -> Any:
        """Multipart upload (same bytes = same file on shopdy, so a retry never makes a second copy)."""
        reason = self._check("POST", endpoint)
        if reason:
            die(f"guard blocked POST /api{endpoint}: {reason}", GUARD_BLOCKED)
        mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        data = file.read_bytes()

        def send() -> tuple[int, Any]:
            auth = self.auth()
            headers = {k: v for k, v in (("Authorization", f"Bearer {auth['token']}" if auth["token"] else None),
                                         ("x-workspace-id", auth["workspaceId"])) if v}
            res = self.ctx.request.post(f"{self.base}/api{endpoint}", headers=headers, timeout=300_000,
                                        multipart={field: {"name": file.name, "mimeType": mime, "buffer": data}})
            try:
                return res.status, res.json()
            except Exception:  # noqa: BLE001
                return res.status, res.text()[:300]

        status, payload = self._retrying(send, retry=True)
        return self._unwrap("POST", endpoint, status, payload)

    def _unwrap(self, method: str, path: str, status: int, payload: Any) -> Any:
        if status == 401:
            die(f"The session on {self.target} expired. Run: admin.py login --env {self.target.name}", NOT_LOGGED_IN)
        if status >= 400 or (isinstance(payload, dict) and payload.get("success") is False):
            raise ApiError(method, path, status, payload)
        return payload.get("data", payload) if isinstance(payload, dict) else payload
