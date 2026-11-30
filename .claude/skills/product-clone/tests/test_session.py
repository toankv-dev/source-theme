import pytest

import _session
from _env import Target
from _session import NetworkError, Session, scrub

PLAYWRIGHT_ERROR = """APIRequestContext.post: read ECONNRESET
Call log:
  - → POST http://localhost:5173/api/products/media/upload
    - Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJ1c2VySWQiOiIwZSJ9.7o9ZDiULOlkQ
    - cookie: accessToken=eyJhbGciOiJIUzI1NiJ9.eyJ1c2VySWQiOiIwZSJ9.7o9ZDiULOlkQ"""


def test_scrub_drops_call_log_and_tokens():
    assert scrub(PLAYWRIGHT_ERROR) == "APIRequestContext.post: read ECONNRESET"
    assert scrub("auth failed: Bearer abc.def-ghi") == "auth failed: Bearer ***"
    assert scrub('{"accessToken": "abc.def"}') == '{"accessToken": "***"}'


@pytest.fixture
def session(monkeypatch):
    monkeypatch.setattr(_session.time, "sleep", lambda s: None)
    return Session(Target(name="local", url="http://localhost:5173"))


def flaky(results):
    calls = {"n": 0}

    def send():
        r = results[min(calls["n"], len(results) - 1)]
        calls["n"] += 1
        if isinstance(r, Exception):
            raise r
        return r
    return send, calls


def test_retry_through_a_restart(session):
    send, calls = flaky([RuntimeError(PLAYWRIGHT_ERROR), (502, None), (200, {"success": True, "data": 1})])
    assert session._retrying(send, retry=True) == (200, {"success": True, "data": 1})
    assert calls["n"] == 3


def test_no_retry_when_not_allowed(session):
    send, calls = flaky([RuntimeError(PLAYWRIGHT_ERROR), (200, {})])
    with pytest.raises(NetworkError) as exc:
        session._retrying(send, retry=False)
    assert calls["n"] == 1 and "Bearer" not in str(exc.value) and "Call log" not in str(exc.value)


def test_real_server_error_is_not_retried(session):
    send, calls = flaky([(500, {"success": False, "error": "boom"}), (200, {})])
    assert session._retrying(send, retry=True)[0] == 500 and calls["n"] == 1


def test_gives_up_after_the_last_wait(session):
    send, calls = flaky([RuntimeError("down")])
    with pytest.raises(NetworkError):
        session._retrying(send, retry=True)
    assert calls["n"] == len(_session.WAITS) + 1
