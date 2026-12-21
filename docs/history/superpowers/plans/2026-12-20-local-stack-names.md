# Local stack names (rename design PR 4a) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The local Docker stack stops being called "stage1" in file names, commands and docs, while running containers, volumes, stored data and the operator's own `.env.stage1.local` keep working.

**Architecture:** Files move with `git mv` and every reference follows. Two fallbacks carry the transition: scripts and the preflight read `.env.local` when it exists, otherwise `.env.stage1.local`; the old preflight command name stays as a hidden alias. The Compose project name and the Temporal namespace do not change, so Docker finds the same volumes and Temporal the same history.

**Tech Stack:** Docker Compose, GNU Make, Bash, Typer, pytest.

**Spec:** `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md`, section "PR 4". The operator split PR 4 on 2026-12-20: 4a (this plan: files, commands, docs) now; 4b (`THOTH_STAGE1_*` to `ADRIE_LOCAL_*`) with PR 2, which brings the settings fallback.

## Global Constraints

- Keep `name: thoth-stage1-local` in the Compose file and the Temporal namespace `thoth-stage1`: volumes, networks and workflow history derive from them.
- Keep every `THOTH_STAGE1_*` setting name (4b renames them).
- Keep the TikTok soak names (`operations tiktok-stage1-soak`, `tiktok-stage1-soak-*` files): the final soak is still to run under them.
- Never read, copy, move or print `.env.stage1.local` or any provider env file. Tests use temporary files.
- Ignore rules keep matching the old secret file names and add the new ones.
- History (`CHANGELOG.md` entries before this one, `docs/history/`, `docs/adr/`, `docs/research/`, `docs/ROADMAP.md`) keeps "stage1".
- One-line Conventional Commit subjects, no body, no trailer.

## Review Focus

1. Commands outside the repository that name the old Compose files break after a pull: the operator's VPS stack under `/opt/adrie` and the rollback and helper scripts under `D:/thoth-tmp` (47 files). The PR body lists them; the VPS is the operator's to change.
2. Both `.env.local` and `.env.stage1.local` present: `.env.local` wins, and the Makefile, deploy script and preflight say which file they read.
3. `docker compose config` from the new files equals the old one (same project, services, volumes, networks), apart from file paths.
4. CI workflows that name the Compose files or `stage1.ci.env` follow the rename, or CI stops testing the stack.
5. The hidden `stage1-local-preflight` alias still works for scripts and muscle memory.

---

### Task 1: Move the files and follow every reference

**Files:**
- Move: `compose.stage1.local.yml` to `compose.local.yml`; `compose.stage1.providers.yml` to `compose.local.providers.yml`; `compose.stage1.renderer.yml` to `compose.local.renderer.yml`; `compose.stage1.web.yml` to `compose.local.web.yml`; `.env.stage1.local.example` to `.env.local.example`; `.env.stage1.providers.example` to `.env.local.providers.example`; `docs/operations/stage1-local-docker.md` to `docs/operations/local-docker.md`; `dashboard/scripts/preview-stage1.ts` to `dashboard/scripts/preview-local.ts`; `scripts/ops/deploy-stage1.sh` to `scripts/ops/deploy-local.sh`; `control-plane/src/adrie_control_plane/operations/stage1_local_preflight.py` to `local_preflight.py`; `.../stage1_provider_preflight.py` to `provider_preflight.py`; tests `test_local_stage1_compose_contract.py` to `test_local_compose_contract.py`, `test_stage1_local_preflight.py` to `test_local_preflight.py`, `test_stage1_provider_preflight.py` to `test_provider_preflight.py`.
- Modify: every current file that names a moved path (Makefile, workflows, `.dockerignore`, `.gitignore`, docs, scripts, tests, `cli.py` imports).
- Test: `control-plane/tests/deployment/test_adrie_names.py`

- [ ] **Step 1: Extend the guard test**

Add `test_no_current_file_is_named_stage1`: `git ls-files` (filesystem fallback as in the existing test) minus history paths and the soak names returns no path whose name contains `stage1`. Add `compose.stage1.` and `stage1_local_preflight` / `stage1_provider_preflight` to the existing old-name regex, so references fail too.

- [ ] **Step 2: Run it**

Run: `make test T=tests/deployment/test_adrie_names.py`
Expected: FAIL, listing the 14 files above and their references.

- [ ] **Step 3: `git mv` the files and rewrite references**

Rewrite path strings in current files only. CI-only names follow too: `stage1.ci.env` to `local.ci.env`, `stage1.dast.env` to `local.dast.env`. Rename symbols in the moved modules only where the name says stage1 (`Stage1PreflightError` to `LocalPreflightError`, `check_stage1_local_environment` to `check_local_environment`, `load_stage1_local_environment` to `load_local_environment`, `check_stage1_provider_file` to `check_provider_file`). Ignore rules: add `.env.local` and `/local.providers.env` beside the old entries.

- [ ] **Step 4: Run the guard, the deployment tests and lint**

Run: `make test T="tests/deployment tests/test_cli.py" && make lint`
Expected: PASS.

- [ ] **Step 5: Commit** `refactor: rename the stage1 files to local stack names`

### Task 2: Read `.env.local`, fall back to `.env.stage1.local`

**Files:**
- Modify: `Makefile`, `scripts/ops/deploy-local.sh`, `control-plane/src/adrie_control_plane/cli.py`
- Test: `control-plane/tests/deployment/test_local_compose_contract.py`, `control-plane/tests/test_cli.py`

**Interfaces:**
- Produces: `default_local_env_file(root: Path) -> Path` in `operations/local_preflight.py`: `root / ".env.local"` if it exists, else `root / ".env.stage1.local"`.

- [ ] **Step 1: Write the failing tests**

`test_default_env_file_prefers_env_local` (both files in `tmp_path`: returns `.env.local`), `test_default_env_file_falls_back_to_the_old_name` (only `.env.stage1.local`: returns it), `test_default_env_file_names_env_local_when_neither_exists`. Contract test `test_make_and_deploy_pick_env_local_then_the_old_name`: the Makefile holds `$(if $(wildcard .env.local),.env.local,.env.stage1.local)`, and `deploy-local.sh` tests `-f .env.local` before using `.env.stage1.local` and prints `using <file>` to stderr.

- [ ] **Step 2: Run them**

Run: `make test T="tests/deployment/test_local_compose_contract.py tests/test_cli.py tests/deployment/test_local_preflight.py"`
Expected: FAIL (`default_local_env_file` missing, Makefile unchanged).

- [ ] **Step 3: Implement** `default_local_env_file`, use it as the preflight's `--env-file` default (resolved at call time, not import time), and the Makefile and deploy script selection above.

- [ ] **Step 4: Run them again**

Expected: PASS.

- [ ] **Step 5: Commit** `feat: read .env.local and fall back to .env.stage1.local`

### Task 3: `local-preflight` beside the old command

**Files:**
- Modify: `control-plane/src/adrie_control_plane/cli.py`, and every current doc, script and workflow that runs the preflight.
- Test: `control-plane/tests/test_cli.py`

- [ ] **Step 1: Write the failing test**

`test_both_preflight_names_run_the_same_check`: with a temporary env file that fails the check, `operations local-preflight --env-file X` and `operations stage1-local-preflight --env-file X` both exit with the same non-zero code and message; `operations --help` lists `local-preflight` and not `stage1-local-preflight`.

- [ ] **Step 2: Run it**

Expected: FAIL (no `local-preflight`).

- [ ] **Step 3: Register the command as `local-preflight` and the old name with `hidden=True`** on the same function; switch docs, `deploy-local.sh` and the workflows to the new name.

- [ ] **Step 4: Run it again**

Expected: PASS.

- [ ] **Step 5: Commit** `feat: add local-preflight beside stage1-local-preflight`

### Task 4: Docs and records

**Files:**
- Modify: `docs/RUNNING.md`, `docs/control-plane.md`, `docs/operations/local-docker.md`, `README.md`, `BLUEPRINT.md`, `dashboard/README.md` (where they say Stage 1 for the local stack), `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md` (PR 4 split into 4a and 4b), `CHANGELOG.md`.
- Not modified: `AGENTS.md`, which holds the operator's uncommitted edits; its "Stage 1 Docker stack" line is listed as a follow-up.

- [ ] **Step 1:** Replace "Stage 1 local stack" and similar with "local stack" (and "VPS" where the server is meant) in the files above. Leave historical sentences that date an event.
- [ ] **Step 2:** CHANGELOG entry with the operator actions after a pull: rename `.env.stage1.local` to `.env.local` when convenient (optional), and update any command or script outside the repository that names `compose.stage1.*.yml`.
- [ ] **Step 3: Commit** `docs: call the local Docker stack the local stack`

### Task 5: Verify

- [ ] `make lint`, `make test`, `make test-postgres`; dashboard `bun test`, `tsc -b`, build; renderer `bun run test` (with the repo-root `ffmpeg.exe` copied in on Windows); offline browser suite on a free port.
- [ ] In WSL, `docker compose --env-file .env.stage1.local.example -f compose.stage1.local.yml -f compose.stage1.renderer.yml -f compose.stage1.web.yml config` from master files against the same command with the new names from this branch, both run in one directory: the two outputs differ only in file paths.
- [ ] Self-review of the whole branch against this plan and the Review Focus, recorded in the ledger.
