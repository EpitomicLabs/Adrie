# Adrie headers, cookies and browser names (rename PR 2b) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Response headers, cookies, browser storage keys, drag types and the composition font are named `adrie`, and nobody is signed out or loses a browser preference when it deploys.

**Architecture:** The API writes only the new cookie names and reads the old sign-in cookies as a fallback through one helper. `GET /auth/me`, which the dashboard calls when it starts, hands a browser that still holds an old cookie the new one. The dashboard renames its `thoth.*` storage keys once, before the first render. Headers are sent under both names. Drag types and the font family change with no fallback, because neither outlives a page.

**Tech Stack:** Python 3.12, FastAPI and Starlette; React 19 and TypeScript under Bun; Remotion.

**Spec:** `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md`, section "PR 2" (headers, cookies, browser storage, drag types, font).

## Global Constraints

- Headers: the API sends `X-Adrie-Contract-Version` and `X-Adrie-Render-Checksum`, and keeps sending the `X-Thoth-` copies during the transition.
- Cookies: the API sets `adrie_session`, `adrie_device`, `adrie_challenge` and `adrie_oauth`. A request that arrives with only an old cookie gets the new one set, so nobody is signed out.
- Cookie attributes stay as they are: HttpOnly, SameSite, Secure on HTTPS, and the same paths.
- Drag types become `application/x-adrie-asset` and `application/x-adrie-material`. The font family becomes `AdrieComposition`.
- The three golden sets must verify unchanged. No golden is re-approved or promoted.
- Kept names do not change: the token prefix `thoth_pat_`, the vault's fingerprint context `thoth-source-accounts/fingerprint/v1`, the `@thoth/*` package names (stored style code imports `@thoth/style-sdk`), and everything in the spec's "Kept names" table.
- Task queues, workflow IDs, `/opt/thoth`, scratch-directory prefixes and page markers such as `data-thoth-card` are not in this PR.
- `AGENTS.md` stays untouched, because the operator has uncommitted edits to it. History documents keep their names.
- No new packages. Deploying needs no env edit.
- Commits: one line each, a Conventional Commits prefix, at most 72 characters, no body and no trailer.

## Rulings made while planning

- **Storage keys are moved, not copied.** The spec says "copies". Keeping the old key would bring back values the dashboard has removed: a deleted project's `activeProject`, or a finished import's `studioImport` key, which holds an idempotency key. The cost: after a rollback the old dashboard starts with default preferences.
- **Renewal happens in `GET /auth/me` only.** The dashboard calls it at every start, and it is under `/auth`, the only path where the browser sends the device cookie. Other routes accept the old session cookie but do not renew it.
- **Renewal keeps the old session cookie.** A rollback then keeps those people signed in. A new sign-in and a sign-out delete the old name, so an ended session cannot come back through it.
- **No fallback for `adrie_oauth`.** It lives for 10 minutes and Starlette's middleware reads one name. A person halfway through a Google or GitHub redirect during the deploy starts that sign-in again.
- **`thoth_editor_preview` becomes `adrie_editor_preview`, with no fallback.** The spec does not list this cookie. It lives for 5 minutes, and an open Studio renews it every 3, so a preview open during the deploy recovers by itself or on reload.
- **A rollback after new sign-ins:** people who signed in under the new name must sign in once more.

## Review Focus

1. **Old and new session cookies that disagree.** The new name wins, in every reader. Pinned in Task 1.
2. **Signing out with an old cookie.** The session behind it must end on the server, and both cookie names must be deleted; otherwise the next page load signs the person back in. Pinned in Task 1.
3. **Renewal for a refused session.** An expired or revoked old cookie, or a call with a developer token, must not be given a new cookie. Pinned in Task 1.
4. **Blocked or partly migrated storage.** A browser that refuses storage must still load the dashboard, and a new key that exists must not be overwritten by its old twin. Pinned in Task 3.
5. **DAST on this pull request.** The job signs in to the *master* image, which still sets `thoth_session`. The workflow must accept either name, or the job fails on the PR and passes only after the merge. Pinned in Task 2.

---

### Task 1: Sign-in cookies

**Files:**
- Modify: `control-plane/src/adrie_control_plane/api/dependencies.py`, `api/routes/auth.py`, `api/app.py:600`
- Modify: `docs/control-plane.md:427-430`
- Test: `control-plane/tests/api/test_auth_routes.py`, `test_auth_principal.py`, `test_me_routes.py`

**Interfaces:**
- Produces, in `api/dependencies.py`: `SESSION_COOKIE = "adrie_session"`; `old_cookie_name(name: str) -> str`, which maps `adrie_x` to `thoth_x`; `read_cookie(request: Request, name: str) -> str | None`, which returns the new cookie, else the old one, and treats an empty value as missing.

- [ ] **Step 1: Write the failing tests** in `test_auth_routes.py`

```python
def as_old_browser(api) -> dict[str, str]:
    """Rename the signed-in browser's cookies to the names it held before the rename."""
    held = {cookie.name: (cookie.value, cookie.path) for cookie in api.cookies.jar}
    api.cookies.clear()
    for name, (value, path) in held.items():
        api.cookies.set(name.replace("adrie_", "thoth_"), value, domain="localhost.local", path=path)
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
```

  Python's cookie jar files `http://localhost:8088` under the domain `localhost.local`. In the same three test files, change the existing `thoth_session` and `thoth_challenge` literals to `adrie_`.

- [ ] **Step 2: Run them to see them fail**

Run: `bash scripts/dev/pytest-wsl.sh tests/api/test_auth_routes.py tests/api/test_auth_principal.py tests/api/test_me_routes.py -q`
Expected: the new tests and the renamed assertions fail, because the API still sets `thoth_` names.

- [ ] **Step 3: Implement**
  - `dependencies.py`: the three names under Interfaces. `resolve_principal` reads the session through `read_cookie`.
  - `auth.py`: `DEVICE_COOKIE = "adrie_device"`, `CHALLENGE_COOKIE = "adrie_challenge"`, `NEXT_KEY = "adrie_next"`. Every `request.cookies.get(...)` becomes `read_cookie(request, ...)`.
  - `auth.py`: `_delete_cookie(response: Response, name: str, *, path: str) -> None` deletes the new and the old name. Logout and verify use it.
  - `auth.py`: `_signed_in` also deletes the old session cookie, and the old device cookie when it sets a new one.
  - `auth.py`: `me` takes the injected `response: Response`. When `principal.via == "session"`, it sets each of the session and device cookies that arrived only under the old name, with the same value, path and lifetime as `_signed_in`.
  - `app.py`: `session_cookie="adrie_oauth"`.
  - `docs/control-plane.md`: the new names in the table, and one line under it: the API still reads the `thoth_` session, device and challenge cookies until the fallback is removed.

- [ ] **Step 4: Run the same command**

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add control-plane docs/control-plane.md
git commit -m "feat: name the sign-in cookies adrie and read the old ones"
```

### Task 2: Headers, the preview cookie and the DAST sign-in

**Files:**
- Modify: `control-plane/src/adrie_control_plane/api/app.py:619,741`, `api/routes/render_jobs.py:311`, `infrastructure/editor_preview.py:22`
- Modify: `control-plane/openapi.json`, `dashboard/src/api/generated/control-plane.ts` (both generated), `dashboard/src/api/control-plane.test.ts:553`
- Modify: `.github/workflows/dast.yml:91-100`
- Test: `control-plane/tests/api/test_workflows.py`, `test_render_jobs.py`, `test_editor_assets.py`, `tests/deployment/test_appsec_workflows.py`

**Interfaces:**
- Produces: `PREVIEW_COOKIE_NAME = "adrie_editor_preview"`.

- [ ] **Step 1: Write the failing tests**
  - `test_workflows.py`: each of the four contract-version assertions checks both `X-Adrie-Contract-Version` and `X-Thoth-Contract-Version` for `"1"`. Add a cross-origin request with an allowed `Origin` whose `access-control-expose-headers` names both.
  - `test_render_jobs.py`: both `x-adrie-render-checksum` and `x-thoth-render-checksum` equal `CHECKSUM`.
  - `test_editor_assets.py`: `assert PREVIEW_COOKIE_NAME == "adrie_editor_preview"`.
  - `test_appsec_workflows.py`: the DAST text contains `$6 ~ /^(adrie|thoth)_session$/` and does not contain `thoth_session=`.

- [ ] **Step 2: Run them to see them fail**

Run: `bash scripts/dev/pytest-wsl.sh tests/api/test_workflows.py tests/api/test_render_jobs.py tests/api/test_editor_assets.py tests/deployment/test_appsec_workflows.py -q`
Expected: FAIL on the new names.

- [ ] **Step 3: Implement**
  - Set both header names in `add_contract_version` and in the render download, and list both in `expose_headers`.
  - Change `PREVIEW_COOKIE_NAME`. Regenerate the contract with `control-plane/scripts/export_openapi.py`, then the types with `bun run generate:control-plane-types` in `dashboard/`. The only change in both files is the cookie name; stop if anything else moves.
  - `dast.yml`: read the name and the value together, then use both everywhere the literal stood:

```bash
          # Either name: a pull request scans the master images, which may predate the rename.
          cookie="$(awk '$6 ~ /^(adrie|thoth)_session$/ {print $6 "=" $7; exit}' jar.txt)"
          rm -f jar.txt
          session="${cookie#*=}"
          test -n "${session}"
          echo "::add-mask::${session}"
          curl -fsS -o /dev/null -H "Cookie: ${cookie}" "${SITE}/auth/me"
```

    and `echo "${cookie}" > "${RUNNER_TEMP}/zap-cookie"`.

- [ ] **Step 4: Run the Step 2 command, then actionlint on `dast.yml` and `bun test src/api` in `dashboard/`**

Expected: all pass; actionlint exits 0.

- [ ] **Step 5: Commit**

```bash
git add control-plane dashboard/src/api .github/workflows/dast.yml
git commit -m "feat: send the adrie headers and rename the preview cookie"
```

### Task 3: Browser storage keys

**Files:**
- Create: `dashboard/src/lib/storage-names.ts`, `dashboard/src/lib/storage-names.test.ts`
- Modify: `dashboard/src/main.tsx`
- Modify the key constants: `components/AppShell.tsx:45`, `features/studio/timeline_height.ts:7`, `features/workflows/OpenInStudio.tsx:45`, `lib/active-project.ts:3`, `lib/locale.tsx:19`, `lib/notifications.ts:3-4`, and the literals in their tests
- Modify: `e2e/offline/dashboard.config.ts:21` and the five `e2e/tests-write/*.e2e.ts` files that set `thoth.activeProject`

**Interfaces:**
- Produces: `moveOldStorageKeys(): void`.

- [ ] **Step 1: Write the failing test**

```ts
import { afterEach, expect, test } from "bun:test";
import { moveOldStorageKeys } from "./storage-names";

afterEach(() => localStorage.clear());

test("every old key moves to its new name, whatever follows the prefix", () => {
  localStorage.setItem("thoth.locale", "id");
  localStorage.setItem("thoth.studioImport.p1.wf_1", '{"key":"k"}');
  localStorage.setItem("other.app", "kept");
  moveOldStorageKeys();
  expect({ ...localStorage }).toEqual({
    "adrie.locale": "id",
    "adrie.studioImport.p1.wf_1": '{"key":"k"}',
    "other.app": "kept",
  });
});

test("a new value wins and the old key still goes", () => {
  localStorage.setItem("thoth.locale", "id");
  localStorage.setItem("adrie.locale", "en");
  moveOldStorageKeys();
  expect({ ...localStorage }).toEqual({ "adrie.locale": "en" });
});

test("a value removed later does not come back on the next start", () => {
  localStorage.setItem("thoth.activeProject", "deleted");
  moveOldStorageKeys();
  localStorage.removeItem("adrie.activeProject");
  moveOldStorageKeys();
  expect(localStorage.getItem("adrie.activeProject")).toBeNull();
});

test("blocked storage never stops the dashboard", () => {
  const real = Object.getOwnPropertyDescriptor(globalThis, "localStorage")!;
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    get() {
      throw new DOMException("denied", "SecurityError");
    },
  });
  try {
    expect(moveOldStorageKeys).not.toThrow();
  } finally {
    Object.defineProperty(globalThis, "localStorage", real);
  }
});
```

- [ ] **Step 2: Run it to see it fail**

Run, in `dashboard/`: `bun test src/lib/storage-names.test.ts`
Expected: FAIL, module not found.

- [ ] **Step 3: Implement**
  - `storage-names.ts`: collect the keys that start with `thoth.` first, because removing while walking the index skips keys. For each: write the new key when it is missing, and only then remove the old one, so a full storage loses nothing. One `try` around the whole body.
  - `main.tsx`: call `moveOldStorageKeys()` before `createRoot(...)`. No module reads storage while it is imported, so this runs first.
  - Rename the constants and the test and e2e literals from `thoth.` to `adrie.`.

- [ ] **Step 4: Run the dashboard checks**

Run, in `dashboard/`: `bun test`, `bunx tsc -b`, `bun run build`
Expected: all pass, and `git grep -n '"thoth\.\|`thoth\.' -- dashboard/src e2e` shows only `storage-names.ts` and its test.

- [ ] **Step 5: Commit**

```bash
git add dashboard e2e
git commit -m "feat: move the browser storage keys to adrie names"
```

### Task 4: Drag types and the composition font

**Files:**
- Modify: `dashboard/src/features/studio/timeline_domain.ts:28`, `story/MaterialsPanel.tsx:13`, `packages/remotion-composition/src/fonts.ts:16`
- Test: `AssetLibrary.test.tsx`, `Timeline.test.tsx`, `story/BeatStrip.test.tsx`, `story/MaterialsPanel.test.tsx`, `story/StoryMode.test.tsx`, `AdvancedTimelineComposition.test.tsx:706`, `packages/remotion-composition/src/preview-projection.test.ts:93`

- [ ] **Step 1: Change the test literals** to `application/x-adrie-asset`, `application/x-adrie-material` and `AdrieComposition`.

- [ ] **Step 2: Run them to see them fail**

Run, in `dashboard/`: `bun test src/features/studio`; in `renderer/`: `bun run test`
Expected: FAIL on the new names.

- [ ] **Step 3: Change the three constants.** Stored style code imports `COMPOSITION_FONT_FAMILY` from the SDK at run time, so stored styles follow the new name.

- [ ] **Step 4: Run the Step 2 commands, then `bun run typecheck` in `renderer/`**

Expected: all pass.

- [ ] **Step 5: Verify the goldens.** Copy `D:/thoth-tmp/fixes/f1_verify3.sh`, change its two `THOTH_` environment names to `ADRIE_`, and run it detached inside WSL on this worktree.

Expected: `vertical_text_story-v1`, `story_mode-v1` and `effects-v1` each exit 0 against the approved goldens. A difference stops the task and goes to the operator with the frames.

- [ ] **Step 6: Commit**

```bash
git add dashboard packages
git commit -m "refactor: rename the drag types and the composition font to adrie"
```

### Task 5: Whole-branch checks and records

**Files:**
- Modify: `CHANGELOG.md`, `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md` (PR 2b as built)

- [ ] **Step 1: Look for stragglers**

Run: `git grep -niE "x-thoth|thoth_(session|device|challenge|oauth|next|editor_preview)|application/x-thoth|ThothComposition|[\"'\`]thoth\.[a-z]" -- control-plane/src dashboard e2e packages renderer .github docs/control-plane.md`
Expected: only the `X-Thoth-` header copies, `storage-names.ts` with its test, the DAST pattern, the docs line about the fallback, and `*.thoth.*` host names in test fixtures.

- [ ] **Step 2: Run everything**

Run: `make lint`, `make test`, `make test-postgres`; the dashboard and renderer checks again; then the offline browser suite from `e2e/` against the new build: `npx e2e run --config offline/dashboard.config.ts --workers 1`.
Expected: all pass. Report every number.

- [ ] **Step 3: Record.** In the spec's PR 2 section, note the storage move, the preview cookie and the kept `@thoth/*`, `thoth_pat_` and vault names. In `CHANGELOG.md`, add this work with its evidence and Next steps, and the 2026-12-21 deploys of `d55aa88d` to the local stack and the VPS, with the VPS edge proxy on the web image and the repaired `COMPOSE_FILE`.

- [ ] **Step 4: Commit**

```bash
git add CHANGELOG.md
git add -f docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md
git commit -m "docs: record the adrie browser names and the d55aa88d deploys"
```

## After this plan

- Operator gates, each with its own approval: push and pull request, merge, deploy to the local stack, deploy to the VPS.
- After each deploy: reload the dashboard in a browser that was signed in before it. It must stay signed in, with the same project, language and timeline height.
- The fallback removal later drops the old cookie reads, the `X-Thoth-` copies and `storage-names.ts`.
- Next in the spec: PR 3 (task queues, new workflow IDs, container code paths).
