"""The sign-in round trip with a fake provider and a fake mailer (spec section 2)."""

import re
from datetime import UTC, datetime

import httpx
import pytest
from starlette.responses import RedirectResponse

from adrie_control_plane.api import create_app
from adrie_control_plane.auth.models import BOOTSTRAP_WORKSPACE_ID, SignInRefused, VerifiedIdentity
from adrie_control_plane.auth.password_guard import PasswordGuard
from adrie_control_plane.config import Settings
from adrie_control_plane.infrastructure import account_models  # noqa: F401
from adrie_control_plane.infrastructure.account_models import WorkspaceRow
from adrie_control_plane.infrastructure.account_store import AccountStore
from adrie_control_plane.infrastructure.source_account_models import Base
from tests.sqlite_support import sqlite_engine

ORIGIN = "http://localhost:8088"
SAME_SITE = {"Origin": ORIGIN}
ALICE = VerifiedIdentity("google", "g1", "alice@acme.test", "Alice")


class FakeProvider:
    name = "google"

    def __init__(self) -> None:
        self.identity_or_error: VerifiedIdentity | str = ALICE

    async def redirect(self, request, redirect_uri):
        request.session["started"] = True
        return RedirectResponse(f"https://idp.test/authorize?redirect_uri={redirect_uri}", 302)

    async def identity(self, request):
        if isinstance(self.identity_or_error, str):
            raise SignInRefused(self.identity_or_error)
        return self.identity_or_error


class FakeMailer:
    def __init__(self) -> None:
        self.bodies: list[str] = []

    async def send(self, to, subject, body):
        self.bodies.append(body)

    @property
    def code(self) -> str:
        return re.search(r"\b(\d{6})\b", self.bodies[-1]).group(1)


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def mailer() -> FakeMailer:
    return FakeMailer()


DEV_LOGIN = {
    "ADRIE_AUTH_DEV_USERNAME": "dev",
    "ADRIE_AUTH_DEV_PASSWORD": "correct horse",
    "ADRIE_AUTH_DEV_EMAIL": "Dev@Local.Test",
}


@pytest.fixture
def dev_login() -> dict[str, str]:
    """The env username and password sign-in (operator 2026-11-25); off unless a test sets it."""
    return {}


@pytest.fixture
def guard() -> PasswordGuard | None:
    """None keeps the app's own guard (the real 1-second delay); lockout tests pass a fast one."""
    return None


@pytest.fixture
async def api(gateway, provider, mailer, dev_login, guard):
    engine = sqlite_engine()
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(
            WorkspaceRow.__table__.insert().values(
                workspace_id=BOOTSTRAP_WORKSPACE_ID, name="Thoth", created_at=datetime.now(UTC)
            )
        )
    settings = Settings(
        ADRIE_CONTROL_PLANE_API_KEY="test-key",
        ADRIE_SITE_ORIGIN=ORIGIN,
        ADRIE_AUTH_SECRET="s" * 32,
        **dev_login,
    )
    app = create_app(
        settings,
        gateway,
        account_store=AccountStore(engine),
        mailer=mailer,
        identity_providers={"google": provider},
        password_guard=guard,
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=ORIGIN) as client:
        yield client


async def callback(api) -> httpx.Response:
    await api.get("/auth/login/google?next=/studio")
    return await api.get("/auth/callback/google?code=c&state=s")


async def sign_in(api, mailer, *, trust=True) -> None:
    await callback(api)
    done = await api.post(
        "/auth/verify",
        json={"code": mailer.code, "trust_device": trust, "next": "/studio"},
        headers=SAME_SITE,
    )
    assert done.status_code == 200 and done.json() == {"next": "/studio"}


async def test_providers_lists_only_the_configured_ones(api) -> None:
    assert (await api.get("/auth/providers")).json() == {"providers": ["google"]}


async def test_an_unknown_provider_is_not_configured(api) -> None:
    response = await api.get("/auth/login/okta")
    assert (response.status_code, response.headers["location"]) == (
        303,
        "/login?error=not_configured",
    )


async def test_a_refused_identity_returns_to_login_with_its_code(api, provider) -> None:
    provider.identity_or_error = "not_allowed"
    response = await callback(api)
    assert response.headers["location"] == "/login?error=not_allowed"
    assert "adrie_session" not in response.cookies


async def test_the_first_sign_in_asks_for_the_emailed_code(api, mailer) -> None:
    response = await callback(api)
    assert response.headers["location"] == "/login/verify?next=/studio"
    assert "adrie_challenge" in response.cookies and len(mailer.bodies) == 1
    assert (await api.get("/auth/me")).status_code == 401


async def test_the_code_signs_in_and_the_browser_is_then_trusted(api, mailer) -> None:
    await sign_in(api, mailer)
    me = (await api.get("/auth/me")).json()
    assert (me["email"], me["display_name"]) == ("alice@acme.test", "Alice")
    # A sign-in gets its own workspace; only the bootstrap CLI claims ws_bootstrap (audit A2).
    assert me["workspace_id"] != BOOTSTRAP_WORKSPACE_ID
    api.cookies.delete("adrie_session")
    again = await callback(api)
    assert again.headers["location"] == "/studio" and len(mailer.bodies) == 1


async def test_a_wrong_code_a_cross_site_verify_and_a_missing_challenge_are_refused(
    api, mailer
) -> None:
    await callback(api)
    wrong = "000000" if mailer.code != "000000" else "111111"
    bad = await api.post("/auth/verify", json={"code": wrong}, headers=SAME_SITE)
    assert (bad.status_code, bad.json()) == (400, {"detail": "wrong_code"})
    cross = await api.post("/auth/verify", json={"code": mailer.code})
    assert (cross.status_code, cross.json()) == (403, {"detail": "cross_site_request"})
    api.cookies.delete("adrie_challenge", path="/auth")
    gone = await api.post("/auth/verify", json={"code": mailer.code}, headers=SAME_SITE)
    assert (gone.status_code, gone.json()) == (400, {"detail": "expired"})


async def test_resend_is_throttled(api, mailer) -> None:
    await callback(api)
    response = await api.post("/auth/resend", headers=SAME_SITE)
    assert (response.status_code, response.json()) == (429, {"detail": "resend_too_soon"})


@pytest.mark.parametrize(
    "target",
    [
        "//evil.test/x",
        "https://evil.test",
        "evil",
        "/\\evil.test",
        # A URL parser drops tab, CR and LF, so these would become //evil.test.
        "/\t/evil.test",
        "/\n/evil.test",
        "/\r/evil.test",
        "/ /evil.test",
        "/\x7f/evil.test",
    ],
)
async def test_next_never_leaves_the_site(api, mailer, target) -> None:
    await api.get("/auth/login/google", params={"next": target})
    response = await api.get("/auth/callback/google?code=c&state=s")
    assert response.headers["location"] == "/login/verify?next=/workflows"


async def test_logout_ends_the_session_and_can_forget_the_browser(api, mailer, monkeypatch) -> None:
    from datetime import timedelta

    from adrie_control_plane.auth import service as sign_in_service

    monkeypatch.setattr(sign_in_service, "RESEND_AFTER", timedelta(0))  # two sign-ins back to back
    await sign_in(api, mailer)
    out = await api.post("/auth/logout", json={"forget_device": True}, headers=SAME_SITE)
    assert out.status_code == 204
    assert (await api.get("/auth/me")).status_code == 401
    await callback(api)
    assert len(mailer.bodies) == 2  # the browser is no longer trusted


async def test_me_accepts_a_developer_token_for_the_local_dashboard(api, mailer) -> None:
    response = await api.get("/auth/me", headers={"Authorization": "Bearer test-key"})
    assert response.status_code == 200 and response.json()["user_id"] is None


async def test_an_unreachable_provider_at_login_returns_to_the_login_page(api, provider) -> None:
    from adrie_control_plane.auth.providers import oauth_http

    async def down(request, redirect_uri):
        raise oauth_http.ConnectError("metadata endpoint unreachable")

    provider.redirect = down
    response = await api.get("/auth/login/google?next=/studio")
    assert (response.status_code, response.headers["location"]) == (
        303,
        "/login?error=provider_error",
    )


def password(api, username="dev", secret="correct horse", headers=SAME_SITE):
    body = {"username": username, "password": secret, "next": "/studio"}
    return api.post("/auth/password", json=body, headers=headers)


async def test_the_password_sign_in_is_off_unless_the_env_sets_it(api, mailer) -> None:
    assert "password" not in (await api.get("/auth/providers")).json()["providers"]
    response = await password(api)
    assert (response.status_code, response.json()) == (404, {"detail": "not_configured"})


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
async def test_the_env_username_and_password_sign_in_without_a_code(api, mailer, dev_login) -> None:
    assert (await api.get("/auth/providers")).json() == {"providers": ["google", "password"]}
    response = await password(api)
    assert (response.status_code, response.json()) == (200, {"next": "/studio"})
    assert "adrie_session" in response.cookies and mailer.bodies == []
    me = (await api.get("/auth/me")).json()
    assert me["email"] == "dev@local.test"


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
@pytest.mark.parametrize(
    ("username", "secret"), [("dev", "wrong"), ("other", "correct horse"), ("", "")]
)
async def test_a_wrong_username_or_password_is_refused(api, dev_login, username, secret) -> None:
    response = await password(api, username, secret)
    assert (response.status_code, response.json()) == (401, {"detail": "bad_credentials"})
    assert "adrie_session" not in response.cookies
    assert (await api.get("/auth/me")).status_code == 401


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
async def test_a_cross_site_password_sign_in_is_refused(api, dev_login) -> None:
    response = await password(api, headers={"Origin": "https://evil.test"})
    assert (response.status_code, response.json()) == (403, {"detail": "cross_site_request"})


def from_address(address: str) -> dict[str, str]:
    return {"CF-Connecting-IP": address, **SAME_SITE}


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
@pytest.mark.parametrize("guard", [PasswordGuard(delay=0)])
async def test_five_wrong_passwords_lock_the_address(api, dev_login, guard) -> None:
    for _ in range(5):
        wrong = await password(api, secret="wrong", headers=from_address("203.0.113.7"))
        assert (wrong.status_code, wrong.json()) == (401, {"detail": "bad_credentials"})
    locked = await password(api, headers=from_address("203.0.113.7"))
    assert (locked.status_code, locked.json()) == (429, {"detail": "password_locked"})
    assert "adrie_session" not in locked.cookies
    other = await password(api, headers=from_address("203.0.113.8"))
    assert other.status_code == 200


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
@pytest.mark.parametrize("guard", [PasswordGuard(delay=0, address_limit=2)])
async def test_without_the_header_every_attempt_shares_one_address(api, dev_login, guard) -> None:
    await password(api, secret="wrong")
    await password(api, secret="wrong")
    response = await password(api)
    assert (response.status_code, response.json()) == (429, {"detail": "password_locked"})


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
@pytest.mark.parametrize("header", ["1.2.3.4, 5.6.7.8", "abc", " 1.2.3.4:80 "])
async def test_an_odd_header_falls_back_to_the_shared_address(api, dev_login, header) -> None:
    api._transport.app.state.password_guard = PasswordGuard(delay=0, address_limit=1)
    wrong = await password(api, secret="wrong", headers=from_address(header))
    assert wrong.status_code == 401
    response = await password(api)
    assert (response.status_code, response.json()) == (429, {"detail": "password_locked"})


@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
@pytest.mark.parametrize("guard", [PasswordGuard(delay=0, global_limit=2)])
async def test_a_closed_sign_in_says_paused(api, dev_login, guard) -> None:
    await password(api, secret="wrong", headers=from_address("198.51.100.1"))
    await password(api, secret="wrong", headers=from_address("198.51.100.2"))
    response = await password(api, headers=from_address("198.51.100.3"))
    assert (response.status_code, response.json()) == (429, {"detail": "sign_in_paused"})


@pytest.mark.parametrize(
    ("origin", "secret", "warned"),
    [
        ("https://app.example.test", "correct horse", True),
        ("https://app.example.test", "sixteen chars ok", False),
        (ORIGIN, "correct horse", False),
    ],
)
def test_a_short_password_on_a_public_origin_warns(gateway, caplog, origin, secret, warned) -> None:
    settings = Settings(
        ADRIE_CONTROL_PLANE_API_KEY="test-key",
        ADRIE_SITE_ORIGIN=origin,
        ADRIE_AUTH_SECRET="s" * 32,
        **{**DEV_LOGIN, "ADRIE_AUTH_DEV_PASSWORD": secret},
    )
    engine = sqlite_engine()
    Base.metadata.create_all(engine)
    create_app(settings, gateway, account_store=AccountStore(engine), mailer=FakeMailer())
    assert ("shorter than 16 characters" in caplog.text) is warned


def as_old_browser(api) -> dict[str, str]:
    """Rename the signed-in browser's cookies to the names it held before the rename."""
    held = {cookie.name: (cookie.value, cookie.path) for cookie in api.cookies.jar}
    api.cookies.clear()
    for name, (value, path) in held.items():
        old = name.replace("adrie_", "thoth_")
        api.cookies.set(old, value, domain="localhost.local", path=path)
    return {name: value for name, (value, _) in held.items()}


async def test_an_old_session_cookie_still_works_and_me_renews_it(api, mailer) -> None:
    await sign_in(api, mailer)
    held = as_old_browser(api)
    me = await api.get("/auth/me")
    assert me.status_code == 200
    assert me.cookies["adrie_session"] == held["adrie_session"]
    renewed = me.headers.get_list("set-cookie")
    device = next(line for line in renewed if line.startswith("adrie_device="))
    assert held["adrie_device"] in device and "Path=/auth" in device
    assert all("HttpOnly" in line and "SameSite=lax" in line for line in renewed)
    assert not any(line.startswith("thoth_") for line in renewed)  # a rollback keeps them signed in
    assert "set-cookie" not in (await api.get("/auth/me")).headers


async def test_an_old_trusted_browser_skips_the_code(api, mailer) -> None:
    await sign_in(api, mailer)
    as_old_browser(api)
    api.cookies.delete("thoth_session")
    again = await callback(api)
    assert again.headers["location"] == "/studio" and len(mailer.bodies) == 1


async def test_a_code_started_before_the_rename_still_verifies(api, mailer) -> None:
    await callback(api)
    as_old_browser(api)
    done = await api.post("/auth/verify", json={"code": mailer.code}, headers=SAME_SITE)
    assert done.status_code == 200 and "adrie_session" in done.cookies


async def test_the_new_session_cookie_wins_over_the_old_one(api, mailer) -> None:
    await sign_in(api, mailer)
    api.cookies.set("thoth_session", "stale", domain="localhost.local", path="/")
    me = await api.get("/auth/me")
    assert me.status_code == 200 and "set-cookie" not in me.headers


async def test_logout_with_an_old_cookie_ends_the_session_for_both_names(api, mailer) -> None:
    await sign_in(api, mailer)
    held = as_old_browser(api)
    out = await api.post("/auth/logout", json={"forget_device": True}, headers=SAME_SITE)
    cleared = {line.split("=", 1)[0] for line in out.headers.get_list("set-cookie")}
    assert cleared == {"adrie_session", "thoth_session", "adrie_device", "thoth_device"}
    api.cookies.clear()
    api.cookies.set("thoth_session", held["adrie_session"], domain="localhost.local", path="/")
    assert (await api.get("/auth/me")).status_code == 401


async def test_a_refused_old_cookie_is_not_renewed(api) -> None:
    api.cookies.set("thoth_session", "unknown", domain="localhost.local", path="/")
    me = await api.get("/auth/me")
    assert me.status_code == 401 and "set-cookie" not in me.headers


async def test_a_developer_token_call_renews_nothing(api) -> None:
    api.cookies.set("thoth_session", "unknown", domain="localhost.local", path="/")
    me = await api.get("/auth/me", headers={"Authorization": "Bearer test-key"})
    assert me.status_code == 200 and "set-cookie" not in me.headers


async def test_a_new_sign_in_deletes_the_old_session_cookie(api, mailer) -> None:
    api.cookies.set("thoth_session", "stale", domain="localhost.local", path="/")
    await callback(api)
    done = await api.post("/auth/verify", json={"code": mailer.code}, headers=SAME_SITE)
    lines = done.headers.get_list("set-cookie")
    assert any(line.startswith('thoth_session=""') and "Max-Age=0" in line for line in lines)
