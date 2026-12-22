"""Sign-in with Google or GitHub, then an emailed code (spec section 2). Not in OpenAPI.

A development sign-in with one username and password from env skips both (operator 2026-11-25).

Every refusal returns to /login with a fixed code; no provider or server text reaches the page.
"""

from __future__ import annotations

import logging
from hmac import compare_digest
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Header, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import Field

from adrie_control_plane.api.dependencies import (
    SESSION_COOKIE,
    old_cookie_name,
    read_cookie,
    resolve_principal,
)
from adrie_control_plane.auth.models import MeView, SignInRefused, accountless_me
from adrie_control_plane.auth.password_guard import client_address
from adrie_control_plane.auth.providers import PROVIDER_FAILURES
from adrie_control_plane.auth.service import (
    DEVICE_TTL,
    SESSION_MAX,
    AuthUnavailable,
    CodeLimited,
    CodeNotSent,
    CodeRejected,
    SignedIn,
)
from adrie_control_plane.domain.models import StrictModel

router = APIRouter(prefix="/auth", include_in_schema=False)
logger = logging.getLogger(__name__)

DEVICE_COOKIE = "adrie_device"
CHALLENGE_COOKIE = "adrie_challenge"
NEXT_KEY = "adrie_next"
DEFAULT_NEXT = "/workflows"


class VerifyBody(StrictModel):
    code: Annotated[str, Field(min_length=6, max_length=12)]
    trust_device: bool = True
    next: Annotated[str, Field(max_length=2048)] | None = None


class PasswordBody(StrictModel):
    username: Annotated[str, Field(max_length=200)]
    password: Annotated[str, Field(max_length=200)]
    next: Annotated[str, Field(max_length=2048)] | None = None


#: Slows guessing: the guard sleeps this long after a wrong guess, holding the queue.
FAILED_PASSWORD_DELAY = 1.0


class LogoutBody(StrictModel):
    forget_device: bool = False


def safe_next(value: str | None) -> str:
    """Only a same-site absolute path; anything else becomes the Workflows page.

    A browser's URL parser drops tab, CR and LF, so "/\t/evil.test" would become "//evil.test":
    any control character or space refuses the value outright.
    """
    if (
        not value
        or not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
        or any(ord(character) <= 0x20 or ord(character) == 0x7F for character in value)
    ):
        return DEFAULT_NEXT
    return value


def _to_login(code: str) -> RedirectResponse:
    return RedirectResponse(f"/login?error={code}", status_code=status.HTTP_303_SEE_OTHER)


def _same_site(request: Request) -> bool:
    return request.headers.get("origin") == request.app.state.settings.ADRIE_SITE_ORIGIN


def _detail(code: str, status_code: int) -> JSONResponse:
    return JSONResponse({"detail": code}, status_code=status_code)


def _set_cookie(
    response: Response, request: Request, name: str, value: str, *, max_age: int, path: str
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        path=path,
        httponly=True,
        samesite="lax",
        secure=request.app.state.settings.cookie_secure,
    )


def _delete_cookie(response: Response, name: str, *, path: str) -> None:
    """Delete the old name too, or an ended session would come back through it."""
    response.delete_cookie(name, path=path)
    response.delete_cookie(old_cookie_name(name), path=path)


def _set_session(response: Response, request: Request, token: str) -> None:
    max_age = int(SESSION_MAX.total_seconds())
    _set_cookie(response, request, SESSION_COOKIE, token, max_age=max_age, path="/")


def _set_device(response: Response, request: Request, token: str) -> None:
    max_age = int(DEVICE_TTL.total_seconds())
    _set_cookie(response, request, DEVICE_COOKIE, token, max_age=max_age, path="/auth")


def _signed_in(response: Response, request: Request, done: SignedIn) -> None:
    response.delete_cookie(old_cookie_name(SESSION_COOKIE), path="/")
    _set_session(response, request, done.session_token)
    if done.device_token is not None:
        response.delete_cookie(old_cookie_name(DEVICE_COOKIE), path="/auth")
        _set_device(response, request, done.device_token)


def _renew_old_cookies(response: Response, request: Request) -> None:
    """Give a signed-in browser its cookies under the new names (rename PR 2b).

    The old ones stay until the next sign-in or sign-out, so a rollback signs nobody out. Only
    `/auth/me` calls this: the dashboard opens with it, and the device cookie is sent only here.
    """
    for name, renew in ((SESSION_COOKIE, _set_session), (DEVICE_COOKIE, _set_device)):
        held = read_cookie(request, name)
        if held and not request.cookies.get(name):
            renew(response, request, held)


@router.get("/providers")
async def providers(request: Request) -> dict[str, list[str]]:
    names = set(request.app.state.auth_providers)
    if (
        request.app.state.sign_in is not None
        and request.app.state.settings.password_sign_in_enabled
    ):
        names.add("password")
    return {"providers": sorted(names)}


@router.post("/password")
async def password(body: PasswordBody, request: Request) -> Response:
    if not _same_site(request):
        return _detail("cross_site_request", 403)
    settings = request.app.state.settings
    sign_in = request.app.state.sign_in
    if sign_in is None or not settings.password_sign_in_enabled:
        return _detail("not_configured", 404)

    def matches() -> bool:
        # Both compared every time, in constant time, so neither half leaks which one was wrong.
        username_ok = compare_digest(
            body.username.encode(), settings.ADRIE_AUTH_DEV_USERNAME.encode()
        )
        password_ok = compare_digest(
            body.password.encode(), settings.ADRIE_AUTH_DEV_PASSWORD.get_secret_value().encode()
        )
        return username_ok and password_ok

    verdict = await request.app.state.password_guard.attempt(client_address(request), matches)
    if verdict == "bad_credentials":
        logger.warning("password sign-in refused")
        return _detail("bad_credentials", 401)
    if verdict != "ok":
        return _detail(verdict, 429)
    email = settings.ADRIE_AUTH_DEV_EMAIL.strip().lower()
    try:
        done = await sign_in.sign_in_password(
            email, settings.ADRIE_AUTH_DEV_USERNAME, read_cookie(request, SESSION_COOKIE)
        )
    except SignInRefused as refused:
        return _detail(refused.code, 403)
    except AuthUnavailable:
        return _detail("unavailable", 503)
    response = JSONResponse({"next": safe_next(body.next)})
    _signed_in(response, request, done)
    return response


@router.get("/login/{provider}")
async def login(provider: str, request: Request, next: str | None = None) -> Response:
    found = request.app.state.auth_providers.get(provider)
    if found is None or request.app.state.sign_in is None:
        return _to_login("not_configured")
    request.session[NEXT_KEY] = safe_next(next)
    origin = request.app.state.settings.ADRIE_SITE_ORIGIN.rstrip("/")
    try:
        return await found.redirect(request, f"{origin}/auth/callback/{provider}")
    except PROVIDER_FAILURES:  # e.g. Google's metadata endpoint is unreachable
        return _to_login("provider_error")


@router.get("/callback/{provider}")
async def callback(provider: str, request: Request) -> Response:
    found = request.app.state.auth_providers.get(provider)
    sign_in = request.app.state.sign_in
    target = safe_next(request.session.pop(NEXT_KEY, None) if "session" in request.scope else None)
    if found is None or sign_in is None:
        return _to_login("not_configured")
    try:
        identity = await found.identity(request)
        step = await sign_in.begin(
            identity,
            read_cookie(request, DEVICE_COOKIE),
            previous_session=read_cookie(request, SESSION_COOKIE),
        )
    except SignInRefused as refused:
        return _to_login(refused.code)
    except CodeNotSent:
        return _to_login("code_not_sent")
    except AuthUnavailable:
        return _to_login("unavailable")
    if isinstance(step, SignedIn):
        response = RedirectResponse(target, status_code=status.HTTP_303_SEE_OTHER)
        _signed_in(response, request, step)
        return response
    response = RedirectResponse(
        f"/login/verify?next={quote(target, safe='/')}", status_code=status.HTTP_303_SEE_OTHER
    )
    _set_cookie(
        response, request, CHALLENGE_COOKIE, step.challenge_token, max_age=600, path="/auth"
    )
    return response


@router.post("/verify")
async def verify(body: VerifyBody, request: Request) -> Response:
    if not _same_site(request):
        return _detail("cross_site_request", 403)
    sign_in = request.app.state.sign_in
    challenge = read_cookie(request, CHALLENGE_COOKIE)
    if sign_in is None:
        return _detail("not_configured", 503)
    if not challenge:
        return _detail("expired", 400)
    try:
        done = await sign_in.verify(
            challenge,
            body.code,
            trust_device=body.trust_device,
            previous_session=read_cookie(request, SESSION_COOKIE),
        )
    except CodeRejected as rejected:
        return _detail(rejected.code, 400)
    except SignInRefused as refused:
        return _detail(refused.code, 403)
    except AuthUnavailable:
        return _detail("unavailable", 503)
    response = JSONResponse({"next": safe_next(body.next)})
    _signed_in(response, request, done)
    _delete_cookie(response, CHALLENGE_COOKIE, path="/auth")
    return response


@router.post("/resend")
async def resend(request: Request) -> Response:
    if not _same_site(request):
        return _detail("cross_site_request", 403)
    sign_in = request.app.state.sign_in
    challenge = read_cookie(request, CHALLENGE_COOKIE)
    if sign_in is None or not challenge:
        return _detail("expired", 400)
    try:
        sent = await sign_in.resend(challenge)
    except CodeRejected as rejected:
        return _detail(rejected.code, 400)
    except CodeLimited as limited:
        return _detail(limited.code, 429)
    except CodeNotSent:
        return _detail("code_not_sent", 503)
    except SignInRefused as refused:
        return _detail(refused.code, 403)
    except AuthUnavailable:
        return _detail("unavailable", 503)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    _set_cookie(
        response, request, CHALLENGE_COOKIE, sent.challenge_token, max_age=600, path="/auth"
    )
    return response


@router.post("/logout")
async def logout(body: LogoutBody, request: Request) -> Response:
    if not _same_site(request):
        return _detail("cross_site_request", 403)
    sign_in = request.app.state.sign_in
    if sign_in is not None:
        try:
            await sign_in.logout(
                read_cookie(request, SESSION_COOKIE),
                read_cookie(request, DEVICE_COOKIE),
                forget_device=body.forget_device,
            )
        except AuthUnavailable:
            return _detail("unavailable", 503)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    _delete_cookie(response, SESSION_COOKIE, path="/")
    if body.forget_device:
        _delete_cookie(response, DEVICE_COOKIE, path="/auth")
    return response


@router.get("/me", response_model=MeView)
async def me(
    request: Request,
    response: Response,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Response | MeView:
    principal = await resolve_principal(request, authorization)
    if principal is None:
        return _detail("signed_out", 401)
    if principal.via == "session":
        _renew_old_cookies(response, request)
    sign_in = request.app.state.sign_in
    if sign_in is None:
        return accountless_me(principal)
    return await sign_in.describe(principal)
