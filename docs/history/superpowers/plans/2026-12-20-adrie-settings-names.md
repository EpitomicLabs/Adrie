# ADRIE_ settings names (rename PR 2a) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every environment setting is named `ADRIE_…`, while the env files on the local stack and the VPS keep working unchanged with their `THOTH_…` names.

**Architecture:** Rename every `THOTH_` name in current files to `ADRIE_` in one mechanical pass. Then add one old-name fallback at each boundary where a deployed env file meets the code: the Python settings source, the few direct `os.environ` readers, the renderer config, the Compose interpolation, the web image build arguments and the two ops scripts. Each fallback follows the same rule. An empty value counts as unset. The new name wins. If both names are set to different values, the program stops with a message that names both and shows neither value. When only the old name is set, the program logs one warning per process.

**Tech Stack:** Python 3.12 with pydantic-settings 2.16.3 (`EnvSettingsSource`), TypeScript renderer on Node, Docker Compose interpolation, bash.

**Spec:** `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md`, sections "PR 2" (settings part only) and "PR 4" (the `THOTH_STAGE1_*` settings, called 4b).

**Split from the spec:** this plan covers the settings and the `THOTH_STAGE1_*` → `ADRIE_LOCAL_*` names. The HTTP headers, cookies, browser storage keys, drag types and the composition font follow as PR 2b with their own plan. They carry the sign-out risk and touch none of these files.

## Global Constraints

- Settings use the prefix `ADRIE_`. Every setting still accepts its `THOTH_` name during a transition, so the local stack and the VPS keep working before their env files are edited.
- When both names are set and differ, startup fails with a message naming both, so a half-edited env file is loud. When only the old name is set, the API and worker log one `warning` listing the old names in use.
- `THOTH_STAGE1_DATA_ROOT`, `THOTH_STAGE1_PROVIDER_ENV_FILE` and `THOTH_STAGE1_ACTIVITY_MODE` become `ADRIE_LOCAL_DATA_ROOT`, `ADRIE_LOCAL_PROVIDER_ENV_FILE` and `ADRIE_LOCAL_ACTIVITY_MODE`. The fallback reads the old `THOTH_STAGE1_*` name.
- Kept names do not change: the Compose project `thoth-stage1-local`, the databases and roles, the bucket `thoth-media`, the `/var/lib/thoth/` paths, the token prefix `thoth_pat_`, the Temporal namespace `thoth-stage1`, and stored workflow IDs.
- History keeps its names: `CHANGELOG.md` entries before this one, `docs/history/`, `docs/ROADMAP.md`, `docs/adr/`, `docs/research/`, older specs and plans. `AGENTS.md` stays untouched, because the operator has uncommitted edits to it.
- Deploying this PR needs no env edit. Renaming the lines in `.env.stage1.local`, the provider file and the VPS `.env` is an operator action, done later.
- Commits: one line each, a Conventional Commits prefix, at most 72 characters, no body and no trailer.

## Rulings made while planning

- **Names with no fallback:** test-only, CI-only, e2e-only and release-capture names change without a fallback. These are `THOTH_TEST_*`, `THOTH_REQUIRE_*`, `THOTH_E2E_*`, `THOTH_OFFLINE_*`, `THOTH_WEB_URL`, `THOTH_RELEASE_ROOT` and `THOTH_F1_*`. No deployed env file sets them, and the scripts that do set them move in the same commit. The cost if this is wrong: the operator's own shell exports of these names stop working until renamed. The workstation helper `D:/thoth-tmp/e2e-mcp.sh` is repointed after the merge.
- **Where the warning comes from:** the Python settings source logs it once per process. `Settings()` is built in many activities, so a per-build warning would flood the worker log.

## Review Focus

1. **New image, old Compose files.** An image from this PR may be started with the old `compose.stage1.*` files: the operator's main checkout still holds them. Those files pass only `THOTH_` names, while the image `ENV` sets `ADRIE_` defaults. Every value must still resolve, with no false conflict. Pinned in Task 3: a test that compares the Dockerfile `ENV` values with the values the old Compose files pass.
2. **Empty values.** Compose passes `NAME: ${X:-}` as an empty string. An empty `ADRIE_X` beside a set `THOTH_X` must use the `THOTH_X` value. An empty value beside a set one is not a conflict. Pinned in Tasks 1 and 3.
3. **JSON-valued settings by their old name.** `THOTH_PROMPT_PROVIDER_CATALOG` and `THOTH_PROMPT_PROVIDER_SECRETS` hold JSON. Read by the old name, they must parse exactly as they do by the new name. Pinned in Task 1.
4. **The VPS web build.** `/opt/adrie/build-web.sh` passes `--build-arg THOTH_SITE_ORIGIN` and `THOTH_PREVIEW_FRAME_ORIGIN`. The web image must still pick up those origins, or the HTTPS dashboard breaks. Pinned in Task 3.
5. **Secrets in errors.** A conflict message or a warning must never contain a value. Settings hold API keys. Pinned in Task 1.

---

### Task 1: The Python old-name fallback

**Files:**
- Modify: `control-plane/src/adrie_control_plane/config.py`
- Test: `control-plane/tests/test_settings_legacy_names.py` (new)

**Interfaces:**
- Produces: `LEGACY_PREFIXES: tuple[tuple[str, str], ...] = (("ADRIE_LOCAL_", "THOTH_STAGE1_"), ("ADRIE_", "THOTH_"))`.
- Produces: `legacy_name(name: str) -> str | None`. It maps a new name to its old one, or returns `None` when the name has no `ADRIE_` prefix.
- Produces: `read_env(name: str, environ: Mapping[str, str] = os.environ) -> str | None`. It returns the new name's value, or the old name's value when the new one is unset or empty, or `None`. It raises `SettingsValidationError` when both are set to different values.
- Produces: `class LegacyEnvSource(EnvSettingsSource)`, wired into `Settings.settings_customise_sources` in place of `env_settings`. It overrides `_load_env_vars()` to fill each missing `ADRIE_` field name from its old name, and raises on a conflict.

- [ ] **Step 1: Write the failing tests.** In the new file, build a tiny `BaseSettings` subclass with fields `ADRIE_PORT: int = 1`, `ADRIE_CATALOG: list[str] = []` and `ADRIE_LOCAL_DATA_ROOT: str | None = None`, using the same source wiring as `Settings`. Set the env with `monkeypatch`.
  - `test_old_name_fills_the_new_field`: with `THOTH_PORT=7`, `.ADRIE_PORT == 7`.
  - `test_old_json_value_parses_like_the_new_one`: with `THOTH_CATALOG='["a"]'`, the value is `["a"]`.
  - `test_stage1_name_fills_the_local_field`: with `THOTH_STAGE1_DATA_ROOT=/d`, the value is `"/d"`.
  - `test_new_name_wins_when_both_match`: both names set to `7`, the value is `7`.
  - `test_empty_new_name_uses_the_old_value`: `ADRIE_PORT=""` and `THOTH_PORT=7` give `7`.
  - `test_conflict_names_both_and_hides_values`: `ADRIE_PORT=7` and `THOTH_PORT=8` raise `SettingsValidationError`. The message contains `ADRIE_PORT` and `THOTH_PORT` and contains neither `7` nor `8`.
  - `test_warning_lists_old_names_once`: with `caplog`, build the settings twice with `THOTH_PORT=7`. Exactly one `WARNING` record mentions `THOTH_PORT`.
  - `test_read_env_rules`: `read_env` follows the same rules over a plain dict (new wins, old fills, empty is unset, a conflict raises, a name without `ADRIE_` returns `environ.get(name)`).
- [ ] **Step 2: Run the tests and see them fail.** Run `make test T=control-plane/tests/test_settings_legacy_names.py`. Expected: an ImportError on `LegacyEnvSource` and `read_env`.
- [ ] **Step 3: Implement the fallback in `config.py`.** Keep the warned names in a module-level `set[str]`, so each old name is logged once per process. The conflict message reads: `"{new} and {old} are both set to different values; keep only {new}"`. Raise `SettingsValidationError`, which already keeps no inputs.
- [ ] **Step 4: Run the tests.** Run the same command. Expected: all pass. Then run `make test T=control-plane/tests/test_config.py`. Expected: it passes, because the `THOTH_` fields still work through the plain env path, whose names have no `ADRIE_` prefix.
- [ ] **Step 5: Commit.** `feat: read ADRIE_ settings with a THOTH_ fallback`

### Task 2: Rename every current THOTH_ name

**Files:** every current file that names `THOTH_` outside the history list in Global Constraints and outside `test_settings_legacy_names.py`, found with `git grep -l 'THOTH_'`. Today that is about 60 files in `control-plane/src`, 174 in `control-plane/tests`, 7 in `renderer/`, 18 in `e2e/`, 5 in `scripts/`, the 4 Compose files, both `.env.local*.example` files, the 4 Dockerfiles, 3 workflow files, the Makefile, `dashboard/vite.auth.ts` and its test, and the current docs (`README.md`, `docs/RUNNING.md`, `docs/control-plane.md`, `docs/operations/local-docker.md`, `BLUEPRINT.md`, `e2e/README.md`).

**Interfaces:**
- Consumes: `read_env` from Task 1.
- Produces: `Settings.ADRIE_*` fields in place of `Settings.THOTH_*`. Every reader in this repo uses the new names.

- [ ] **Step 1: Rename by script.** Replace `THOTH_STAGE1_` with `ADRIE_LOCAL_` first, then `THOTH_` with `ADRIE_`, as whole-word matches across the file list. Write files back with LF endings. Leave these untouched:
  - the Task 1 test file;
  - `LEGACY_PREFIXES`;
  - `CHANGELOG.md`;
  - `AGENTS.md`;
  - the history paths.
- [ ] **Step 2: Move the direct env readers onto `read_env`.**
  - `acquisition/captcha.py`: the artifact root and the two `*_ENV` constants.
  - `acquisition/x_fxembed.py`.
  - The two `cli.py` call sites.
  - `operations/local_preflight.py`: read the data root and the provider file name from the parsed env-file values with `read_env(name, values)`, so an env file with only the old names still passes the preflight.
- [ ] **Step 3: Add the preflight test.** `test_preflight_accepts_old_stage1_names`: an env file with only `THOTH_` and `THOTH_STAGE1_` names passes `check_local_environment`. A second case with `ADRIE_LOCAL_DATA_ROOT` and `THOTH_STAGE1_DATA_ROOT` set to different paths fails, and the message names both.
- [ ] **Step 4: Run the Python checks.** Run `make test`, `make test-postgres` and `make lint`. Expected: green.
- [ ] **Step 5: Run the dashboard and renderer checks.**
  - In `dashboard/`: `bun test`, `tsc -b` and the build.
  - The renderer tests: copy `ffmpeg.exe` into the repo root for the run and delete it afterwards.
  - Expected: green.
- [ ] **Step 6: Commit.** `refactor: rename the THOTH_ settings to ADRIE_`

### Task 3: Old names at the other boundaries

**Files:**
- Modify: `renderer/src/config.ts` and every caller that passes `process.env` into a `load*` function there (`grep -rn "process.env" renderer/src`).
- Modify: the 4 `compose.local*.yml` files.
- Modify: `Dockerfile.web`.
- Modify: `scripts/ops/deploy-local.sh` and `scripts/ops/captcha-outcomes.sh`.
- Modify: `dashboard/vite.auth.ts`.
- Test: `renderer/src/config.test.ts`, `control-plane/tests/deployment/test_local_compose_contract.py`, `control-plane/tests/deployment/test_container_contract.py`, `control-plane/tests/deployment/test_captcha_outcomes_script.py`, `dashboard/vite.config.test.ts`.

**Interfaces:**
- Produces: `withAdrieNames(environment: Environment): Environment` in `renderer/src/config.ts`. It returns a copy with each missing or empty `ADRIE_X` filled from `THOTH_X`, and `ADRIE_LOCAL_X` from `THOTH_STAGE1_X`. It throws `RendererConfigInvalid(\`${newName} and ${oldName} differ\`)` on a conflict.

- [ ] **Step 1: Write the failing tests.**
  - **Renderer:** `withAdrieNames` fills `ADRIE_RENDERER_PORT` from `THOTH_RENDERER_PORT`, keeps the new value when both match, uses the old value when the new one is empty, and throws on a conflict without showing either value. `loadRendererConfig(withAdrieNames({THOTH_…}))` builds the same config as the new names do.
  - **Compose:** `test_compose_resolves_the_same_from_old_or_new_names` runs `docker compose config` twice, once with an env file holding only `THOTH_`/`THOTH_STAGE1_` names and once with the same values under `ADRIE_`/`ADRIE_LOCAL_`, and expects identical output. Skip it when `docker` is absent, like the existing Compose tests.
  - **Old Compose files against the new image:** `test_image_env_matches_what_old_compose_passes`. For each `ENV` name in `Dockerfile` and `Dockerfile.renderer`, the value that `git show 62e41d53:compose.stage1.*.yml` passes under the old name is either absent or equal to the image's value. Read the old files from git and skip the test when git is unavailable.
  - **Web build:** `test_web_build_accepts_old_origin_args`. `Dockerfile.web` declares both `ARG ADRIE_SITE_ORIGIN` and `ARG THOTH_SITE_ORIGIN` (and the same pair for the frame origin), and builds with `${ADRIE_SITE_ORIGIN:-$THOTH_SITE_ORIGIN}`. Give the `ADRIE_` ARGs no default, and put the old defaults on the `THOTH_` ARGs, so an old-name build argument is never shadowed.
  - **Scripts:** `captcha-outcomes.sh` reads `ADRIE_LOCAL_DATA_ROOT`, or `THOTH_STAGE1_DATA_ROOT` when the new name is missing. The existing script test gains one env file with each name.
  - **Dashboard:** `injectDevToken` accepts `ADRIE_DEV_TOKEN` and falls back to `THOTH_DEV_TOKEN`.
- [ ] **Step 2: Run the tests and see them fail.** Expected: each new test fails on the old behaviour.
- [ ] **Step 3: Implement the fallbacks.**
  - **Renderer:** call `withAdrieNames(process.env)` once at each entry point.
  - **Compose:** change every interpolation to `${ADRIE_X:-${THOTH_X…}}`, keeping the old required or default form on the inner `THOTH_X`. Container environment keys use the `ADRIE_` names. Confirm that `docker compose` accepts the nested form by running `docker compose config` in WSL. If it rejects a nested `:?`, drop the inner `:?` and record a ruling; the preflight still requires those values.
  - **Shell scripts:** look up `ADRIE_X`, then `THOTH_X`, and print which name was read.
- [ ] **Step 4: Run the checks.** Run the renderer tests, `make test T=control-plane/tests/deployment`, the dashboard tests and `make lint`. Expected: green.
- [ ] **Step 5: Compare against the running stack.** In WSL, run `docker compose config` from the new files against the operator's real `.env.stage1.local`. It must resolve the same images, volumes and project name as the old files from `62e41d53`, apart from the renamed environment keys. Never print the env file; compare `config --images`, `config --volumes` and the project name only.
- [ ] **Step 6: Commit.** `feat: accept THOTH_ names in the renderer, Compose and scripts`

### Task 4: The guard and the record

**Files:**
- Modify: `control-plane/tests/deployment/test_adrie_names.py`.
- Modify: `CHANGELOG.md`.
- Modify: `docs/operations/local-docker.md`, `docs/control-plane.md`.

- [ ] **Step 1: Write the guard.** `test_no_current_file_reads_a_thoth_setting`: no current file outside the history list contains `THOTH_`, except a short allowlist of fallback sites:
  - `config.py`;
  - `renderer/src/config.ts`;
  - the 4 Compose files;
  - `Dockerfile.web`;
  - the two ops scripts;
  - `dashboard/vite.auth.ts`;
  - the fallback tests.

  In those files every `THOTH_` occurrence must sit on a line that also names its `ADRIE_` counterpart, or inside `LEGACY_PREFIXES`.
- [ ] **Step 2: Run the guard.** Run `make test T=control-plane/tests/deployment/test_adrie_names.py`. Expected: PASS. If a stray `THOTH_` fails it, fix that file, not the allowlist.
- [ ] **Step 3: Update the docs.** Write `ADRIE_` names throughout. Add one paragraph to `local-docker.md`: the old names still work, and a warning in the API and worker logs lists the ones still in use. The operator renames them line by line, keeping each value. A pair with different values stops startup. Do not open or print the real env files.
- [ ] **Step 4: Update the CHANGELOG.** Add an entry "2026-12-20 - Name the settings ADRIE_" with the checks, and a second entry recording today's deploy of `b223bbdb` to the local stack and the VPS. Take the deploy evidence from `D:/thoth-tmp/deploy-b223bbdb/deploy.log` and the VPS log, without values from env files. End with a **Next steps** list: PR 2b, PR 3, the operator's env-file edits, and the fallback removal.
- [ ] **Step 5: Run the full verification.** Run `make test`, `make test-postgres` and `make lint`; the dashboard tests, `tsc -b` and build; the renderer tests; and the offline browser suite on a free port, stopping only the server you started. Expected: green.
- [ ] **Step 6: Commit.** `docs: record the ADRIE_ settings and the b223bbdb deploy`

## After the merge (operator gates, not tasks)

- **Push, PR, merge and deploy:** each needs its own approval. The deploy needs no env edit; the API and worker logs will show the warning that lists the old names.
- **Env files:** the operator renames the lines in `.env.stage1.local`, the provider file and the VPS `.env` when convenient.
- **Workstation helpers:** the `D:/thoth-tmp` deploy and rollback helpers that grep `THOTH_IMAGE` keep working on old env files. They are repointed to read `ADRIE_IMAGE` first, together with `e2e-mcp.sh`.
