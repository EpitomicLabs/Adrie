# Password Sign-In Lockout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Queue, count and lock the env username and password sign-in so it can face the public internet.

**Architecture:** A new in-memory `PasswordGuard` (one per api process, on `app.state`) owns the queue
lock, the per-address and global failure windows and the failure delay. `POST /auth/password` hands it
the client address (from `CF-Connecting-IP`) and a constant-time check, and maps its verdict to the
existing responses plus two new 429 codes. The dashboard login page gets copy for the two codes.

**Tech Stack:** Python 3 (FastAPI, asyncio, pytest via `make test`), React 19 + Bun (dashboard).

**Spec:** `docs/superpowers/specs/2026-12-22-password-sign-in-lockout-design.md`

## Global Constraints

- Per address: 5 failures within 15 minutes (900 s) lock that address for 15 minutes from the fifth.
- Global: 50 failures within 1 hour (3600 s) close password sign-in for 1 hour from the fiftieth.
- Locked or closed is decided before the password is compared; a correct password from a locked address fails.
- Failure delay stays `FAILED_PASSWORD_DELAY = 1.0` s and is slept while holding the queue lock.
- Address = `CF-Connecting-IP` parsed by `ipaddress.ip_address`; absent or invalid = one shared key `"shared"`.
- New codes: 429 `{"detail": "password_locked"}` and 429 `{"detail": "sign_in_paused"}`. Never reuse `too_many_attempts`.
- Never reveal which of username or password was wrong (keep both `compare_digest` calls).
- Start-up warning when password sign-in is on, `settings.cookie_secure` is true and the password has fewer than 16 characters.
- Copy, en: "Too many attempts. Try again in 15 minutes." / "Sign-in is paused for an hour after too many failed attempts."
- Copy, id: "Terlalu banyak percobaan. Coba lagi dalam 15 menit." / "Masuk dijeda satu jam setelah terlalu banyak percobaan gagal."
- Repo rules: one-line Conventional Commit subjects, no body or trailer; repository text in English; no new packages.

## Review Focus

1. Two guesses in flight from a locked-out address's last allowed attempt: the second must be re-checked after waiting for the lock, not compared.
2. The global close must reset its count when it starts, so the sign-in reopens after one hour instead of closing again on the next failure.
3. A flood of distinct addresses (one failure each) must not grow memory without bound: the address map is capped at 10 000 entries.
4. A header value with spaces, a port, or garbage (`"1.2.3.4, 5.6.7.8"`, `"abc"`) falls back to the shared key and never raises.
5. A success clears only that address's failures; the global count is untouched.

Each line has its test in Task 1 (1, 2, 3, 5) or Task 2 (4).

---

### Task 1: The guard

**Files:**
- Create: `control-plane/src/adrie_control_plane/auth/password_guard.py`
- Test: `control-plane/tests/auth/test_password_guard.py`

**Interfaces:**
- Produces:
  - `SHARED_ADDRESS = "shared"`
  - `def client_address(request: starlette.requests.Request) -> str`
  - `Verdict = Literal["ok", "bad_credentials", "password_locked", "sign_in_paused"]`
  - `class PasswordGuard` with `__init__(self, *, clock: Callable[[], float] = time.monotonic, delay: float = 1.0, address_limit: int = 5, address_window: float = 900.0, global_limit: int = 50, global_window: float = 3600.0, max_addresses: int = 10_000)` and `async def attempt(self, address: str, check: Callable[[], bool]) -> Verdict`

- [ ] **Step 1: Write the failing tests** (fake clock `now = [0.0]`, `clock=lambda: now[0]`, `delay=0` unless timing is tested; `check` is a callable that counts its calls)

```python
async def test_five_failures_lock_the_address_for_fifteen_minutes():
    # five attempts with check -> False return "bad_credentials"; the sixth returns "password_locked"
    # and check was called exactly 5 times; at now=899 after the fifth still locked; at +900 "bad_credentials" again
async def test_a_correct_password_from_a_locked_address_is_refused():
    # after 5 failures, attempt(addr, lambda: True) == "password_locked"
async def test_other_addresses_are_not_locked():
    # 5 failures on "1.1.1.1" leave attempt("2.2.2.2", ok) == "ok"
async def test_failures_older_than_the_window_do_not_count():
    # 4 failures, now += 901, 1 failure -> next attempt is "bad_credentials", not locked
async def test_fifty_failures_close_the_sign_in_for_an_hour_then_reopen():
    # 50 failures spread over 50 addresses (one each); attempt from a fresh address with a correct check
    # == "sign_in_paused" and check not called; at +3600 from the fiftieth: "ok"; one more failure after
    # reopening returns "bad_credentials" (count was reset when the close started)
async def test_a_success_clears_only_that_address():
    # global_limit=10: 4 failures on A, success on A, 4 more failures on A -> still not locked;
    # 2 failures on B then close the sign-in (8 + 2 = 10), proving the success left the global count alone
async def test_parallel_guesses_queue_behind_the_delay():
    # delay=0.05: two concurrent failing attempts (asyncio.gather) take >= 0.1 s wall time
async def test_a_queued_guess_is_rechecked_after_the_lock():
    # address_limit=1, delay=0.05: gather two failing attempts from one address ->
    # sorted verdicts == ["bad_credentials", "password_locked"] and check called once
async def test_the_address_map_is_capped():
    # max_addresses=3: one failure each from 5 addresses -> len(guard._failures) <= 3
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-login-lockout && make test T=control-plane/tests/auth/test_password_guard.py'`
Expected: FAIL, `ModuleNotFoundError: adrie_control_plane.auth.password_guard`.

- [ ] **Step 3: Implement `PasswordGuard` and `client_address`**

State: `_lock: asyncio.Lock`, `_failures: dict[str, list[float]]` (insertion order; an updated key moves to
the end, the oldest key is dropped past `max_addresses`), `_locked: dict[str, float]` (address -> until),
`_global: list[float]`, `_closed_until: float`. `attempt`: refuse (closed first, then address) before the
lock, then again after acquiring it; call `check()`; on success pop the address's failures and return
"ok"; on failure prune windows, append, lock the address (and clear its list) at `address_limit`, close
(and clear `_global`) at `global_limit`, then `await asyncio.sleep(delay)` still inside the lock and return
"bad_credentials". Log `warning` "password sign-in locked for %s" on a lock and "password sign-in paused
for an hour" on a close. `client_address`: `request.headers.get("cf-connecting-ip", "").strip()`, return
`str(ipaddress.ip_address(value))` or `SHARED_ADDRESS` on `ValueError`/empty.

- [ ] **Step 4: Run the tests to see them pass**

Run: same command. Expected: all pass.

- [ ] **Step 5: Commit**

`git add control-plane/src/adrie_control_plane/auth/password_guard.py control-plane/tests/auth/test_password_guard.py`
`git commit -m "feat: add a lockout guard for the env password sign-in"`

### Task 2: The route, the app wiring and the start-up warning

**Files:**
- Modify: `control-plane/src/adrie_control_plane/api/routes/auth.py` (the `password` handler and `FAILED_PASSWORD_DELAY` comment)
- Modify: `control-plane/src/adrie_control_plane/api/app.py` (`create_app` signature and the "for development only" warning block)
- Test: `control-plane/tests/api/test_auth_routes.py`

**Interfaces:**
- Consumes: Task 1's `PasswordGuard`, `client_address`, `Verdict`.
- Produces: `create_app(..., password_guard: PasswordGuard | None = None)`; `app.state.password_guard` (default `PasswordGuard(delay=FAILED_PASSWORD_DELAY)`); constant `MIN_PUBLIC_PASSWORD = 16` in `app.py`.

- [ ] **Step 1: Write the failing tests** (add a `guard` fixture returning `None`, passed to `create_app` as
`password_guard`; tests that need it parametrize `guard` with `PasswordGuard(delay=0)` or small limits;
existing tests keep the default)

```python
@pytest.mark.parametrize("dev_login", [DEV_LOGIN])
@pytest.mark.parametrize("guard", [PasswordGuard(delay=0)])
async def test_five_wrong_passwords_lock_the_address(api, dev_login, guard):
    ip = {"CF-Connecting-IP": "203.0.113.7", **SAME_SITE}
    # five wrong -> 401 bad_credentials; then the right password -> (429, {"detail": "password_locked"})
    # and no adrie_session cookie; another address {"CF-Connecting-IP": "203.0.113.8"} signs in with 200
async def test_without_the_header_every_attempt_shares_one_address(...):
    # PasswordGuard(delay=0, address_limit=2): two wrong with no header, then a right one with no header -> 429 password_locked
@pytest.mark.parametrize("header", ["1.2.3.4, 5.6.7.8", "abc", " 1.2.3.4:80 "])
async def test_an_odd_header_falls_back_to_the_shared_address(...):
    # PasswordGuard(delay=0, address_limit=1): one wrong with the odd header, then a right one with no
    # header -> 429 password_locked (same shared key), no 500
async def test_a_closed_sign_in_says_paused(...):
    # PasswordGuard(delay=0, global_limit=2): wrong from two addresses, right from a third -> (429, {"detail": "sign_in_paused"})
def test_a_short_password_on_a_public_origin_warns(caplog):
    # create_app with ADRIE_SITE_ORIGIN="https://app.example.test" and DEV_LOGIN (13 characters) logs
    # "shorter than 16 characters"; the same with a 16-character password and with ORIGIN (http) does not
```

- [ ] **Step 2: Run them to see them fail**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-login-lockout && make test T=control-plane/tests/api/test_auth_routes.py'`
Expected: FAIL (`create_app` has no `password_guard`; no 429).

- [ ] **Step 3: Implement**

In `password`: after the same-site and `not_configured` checks, `verdict = await
request.app.state.password_guard.attempt(client_address(request), lambda: username_ok_and_password_ok())`
where the callable computes both `compare_digest` results every time; map "bad_credentials" -> keep the
existing warning log and 401, "password_locked"/"sign_in_paused" -> `_detail(code, 429)`, "ok" -> the
existing sign-in. Drop the route's own `asyncio.sleep` (the guard sleeps) and replace the
"Add one before exposing it" comment. In `create_app`: store the guard; next to the existing development
warning, log `warning` "the env password is shorter than 16 characters on a public origin" when
`settings.cookie_secure` and `len(password) < MIN_PUBLIC_PASSWORD`.

- [ ] **Step 4: Run the route tests and the guard tests**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-login-lockout && make test T="control-plane/tests/api/test_auth_routes.py control-plane/tests/auth/test_password_guard.py"'`
Expected: all pass, including the existing password tests.

- [ ] **Step 5: Commit**

`git commit -m "feat: lock the env password sign-in after repeated failures"` (the three files)

### Task 3: Dashboard copy

**Files:**
- Modify: `dashboard/src/features/auth/LoginPage.tsx` (`ERRORS`)
- Modify: `dashboard/src/lib/i18n.ts` (`en` near `signin.error.bad_credentials`, `id` near its twin)
- Test: `dashboard/src/features/auth/auth.test.tsx`

**Interfaces:**
- Consumes: the codes `password_locked`, `sign_in_paused` from Task 2.
- Produces: message keys `signin.error.password_locked`, `signin.error.sign_in_paused`.

- [ ] **Step 1: Write the failing test** next to "the env username and password sign in from the login page…":
the `password` mock throws `new AuthRequestError(429, "password_locked")`, the page shows
"Too many attempts. Try again in 15 minutes."; a second case with `sign_in_paused` shows
"Sign-in is paused for an hour after too many failed attempts."

- [ ] **Step 2: Run it to see it fail**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-login-lockout && make dashboard-test'`
Expected: FAIL (the page shows the provider error copy).

- [ ] **Step 3: Add both codes to `ERRORS` and both keys to `en` and `id` with the Global Constraints copy.**

- [ ] **Step 4: Run tests, type check and build**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-login-lockout && make dashboard-test && make dashboard-build'`
Expected: all pass, build succeeds.

- [ ] **Step 5: Commit**

`git commit -m "feat(dashboard): explain a locked or paused password sign-in"`

### Task 4: Records and the full check

**Files:**
- Modify: `CHANGELOG.md` (keep its CRLF line endings), the spec (the `password_locked` rename already made)

- [ ] **Step 1:** Add a CHANGELOG entry "## 2026-12-22 - Lock the env password sign-in" above the newest
entry, with **Next steps** (push and PR, merge, deploy to local and VPS, the operator's Cloudflare rate
limit and SSL mode, VPS reboot for the new kernel, phase 4 compose hardening). Add one entry
"## 2026-12-22 - Deploy 0010beba and harden the VPS" recording: 0010beba local (api + worker) and VPS
(api, worker, renderer, sandbox; Compose files), the Caddy basic-auth removal, the Cloudflare proxy turn-on
by the operator, SSH keys only, the three package updates (reboot pending), and the Cloudflare-only host
firewall. No secrets, no IP addresses of the operator.
- [ ] **Step 2:** Run `make lint` and the full Python suite in three parallel parts with separate
`--basetemp` folders (as `~/thoth-tmp/carousel-suite.sh` does), plus `make dashboard-test` and
`make dashboard-build`. Expected: lint clean, 0 failures.
- [ ] **Step 3:** `git add -f docs/superpowers/plans/2026-12-22-password-sign-in-lockout.md docs/superpowers/specs/2026-12-22-password-sign-in-lockout-design.md` with `CHANGELOG.md`;
`git commit -m "docs: record the password lockout and the vps hardening"`
