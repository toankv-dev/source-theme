import subprocess
from datetime import date

import pytest

import _common
import _env

FULL = """
# comment
SHOPDY_STAGING_URL=https://staging.example.test/
SHOPDY_STAGING_EMAIL=ops@example.test
SHOPDY_STAGING_PASSWORD="s3cret-staging"
SHOPDY_PRODUCTION_EMAIL=ops@example.test
SHOPDY_PRODUCTION_PASSWORD=s3cret-prod
SHOPDY_HEADLESS=1
"""


def write_env(isolated, text=FULL):
    (isolated / "test.env").write_text(text, encoding="utf-8")


def test_default_environment_is_staging(isolated):
    write_env(isolated)
    t = _env.target()
    assert (t.name, t.url, t.email, t.password) == (
        "staging", "https://staging.example.test", "ops@example.test", "s3cret-staging")
    assert t.headless is True


def test_production_only_when_named_and_has_default_url(isolated):
    write_env(isolated)
    t = _env.target("production")
    assert t.url == "https://admin.shopdy.com"


def test_local_default_url_without_login(isolated):
    write_env(isolated, "")
    assert _env.target("local", need_login=False).url == "http://localhost:5173"


def test_unknown_environment_exits_1(isolated):
    write_env(isolated)
    with pytest.raises(SystemExit) as exc:
        _env.target("prod")
    assert exc.value.code == 1


def test_missing_variables_are_named(isolated, capsys):
    write_env(isolated, "SHOPDY_STAGING_URL=https://staging.example.test\n")
    with pytest.raises(SystemExit) as exc:
        _env.target("staging")
    err = capsys.readouterr().err
    assert exc.value.code == 1
    assert "SHOPDY_STAGING_EMAIL" in err and "SHOPDY_STAGING_PASSWORD" in err


def test_process_environment_wins(isolated, monkeypatch):
    write_env(isolated)
    monkeypatch.setenv("SHOPDY_STAGING_PASSWORD", "from-env")
    assert _env.target().password == "from-env"


def test_password_never_shown(isolated, capsys):
    write_env(isolated)
    t = _env.target()
    _common.emit({"target": str(t), "repr": repr(t)})
    out = capsys.readouterr().out
    assert "s3cret-staging" not in out
    assert _env.mask("login failed for s3cret-staging", t.secrets()) == "login failed for ***"


def test_job_name_and_state_roundtrip(isolated):
    name = _common.job_name("https://www.daisybras.com/", date(2026, 11, 28))
    assert name == "20261128-daisybras-com-home"
    job = _common.job_dir(name, create=True)
    _common.save_state(job, {"env": "staging"})
    assert _common.load_state(job)["env"] == "staging"
    assert not (job / "state.json.tmp").exists()


def test_bad_job_name_rejected(isolated):
    with pytest.raises(SystemExit):
        _common.job_dir("../escape")


def test_repo_env_file_is_git_ignored():
    out = subprocess.run(["git", "check-ignore", ".env"], cwd=_common.REPO, capture_output=True, text=True)
    assert out.stdout.strip() == ".env"
