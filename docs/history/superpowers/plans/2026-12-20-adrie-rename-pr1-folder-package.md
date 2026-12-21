# Adrie rename PR 1: folder, package and CLI

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the Python tree from `python/` to `control-plane/`, rename the package
`thoth_control_plane` to `adrie_control_plane` and add the `adrie-control` CLI, with no change in
runtime behaviour.

**Architecture:** A mechanical rename guarded by one repository test that fails while an old path
or package name is left outside history. Container paths, env names, queues, headers and cookies
are out of scope (PR 2 and PR 3 of the design).

**Tech Stack:** Python 3.12 with uv 0.13.x and Ruff, Bun for the dashboard and renderer, GitHub
Actions, Docker Compose.

**Spec:** `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md` (section "PR 1").

## Global Constraints

- Folder `control-plane/`; package `adrie_control_plane`; distribution name `adrie-control-plane`.
- CLI entry points: `adrie-control` and, until the fallback removal, `thoth-control`, both
  `adrie_control_plane.cli:app`.
- Unchanged in this PR: the container paths `/opt/thoth/...` and `/var/lib/thoth/...`, every
  `THOTH_*` name, the Temporal queue strings (`"thoth-control-plane"` and the others), the
  `X-Thoth-*` headers, the `thoth_*` cookies, the `thoth.*` storage keys, `ThothComposition`, the
  Compose project name, database and bucket names.
- History keeps its names: `CHANGELOG.md`, `docs/superpowers/**`, `docs/adr/**`, `docs/research/**`,
  `docs/ROADMAP.md`, `docs/history/python-scout-migration-roadmap.md`.
- `uv.lock` is regenerated only with uv 0.13.x (`uv lock`), never edited by hand.
- Use `git mv` so history follows the files. One-line Conventional Commit subjects, no body.
- The operator's uncommitted `AGENTS.md` edit in the main checkout stays untouched; this branch's
  `AGENTS.md` change is limited to path names.

## Review Focus

1. The api command in `compose.stage1.local.yml` names the module (`thoth_control_plane.api.app`):
   an image from this branch with the old compose file, or the reverse, does not start. Deploy and
   rollback must move the compose file and the image together.
2. Alembic version files import `thoth_control_plane.operations.editor_migrations`; a missed import
   fails only when migrations run, which `make test-postgres` covers.
3. `.github/dependabot.yml` (`directory: /python`) and `yt-dlp-update.yml` name the folder; a miss
   breaks the daily yt-dlp bump silently until its next run.
4. Renderer and dashboard tests read files from the Python tree (`openapi.json`, `style_skills`);
   a miss fails `bun test` in those packages, not in Python.
5. Stored data: Temporal payloads use the pydantic JSON converter, so no module path is stored. The
   implementer confirms no row in the stage1 editor database contains `thoth_control_plane`.

---

### Task 1: Guard test, then move the folder and the package

**Files:**
- Create: `python/tests/deployment/test_adrie_names.py` (moves with the folder)
- Move: `python/` to `control-plane/`; `control-plane/src/thoth_control_plane/` to
  `control-plane/src/adrie_control_plane/`
- Modify: every file the guard test names, found by `git grep`; at the time of writing:
  `.dockerignore`, `.gitignore`, `.github/workflows/{container-image,dast,yt-dlp-update}.yml`,
  `.github/dependabot.yml`, `Dockerfile`, `Makefile`, `compose.stage1.local.yml`,
  `docker/test-browser-offline.sh`, `docker/test-renderer-offline.sh`, `scripts/dev/pytest-wsl.sh`,
  `scripts/ops/deploy-stage1.sh`, `dashboard/package.json`,
  `dashboard/src/features/studio/{story_operations.test.ts,timeline_domain.ts}`,
  `packages/remotion-composition/src/style-slots.test.ts`,
  `renderer/scripts/extract-document-schema.ts`, `renderer/src/document-schema.ts`,
  `renderer/src/style-skills-examples.test.ts`, every import under `control-plane/`, and
  `control-plane/pyproject.toml`, `control-plane/uv.lock`

**Interfaces:**
- Produces: package `adrie_control_plane`; repository-relative paths `control-plane/src`,
  `control-plane/tests`, `control-plane/migrations`, `control-plane/openapi.json`.

- [ ] **Step 1: Write the failing guard test**

`test_old_paths_and_package_name_stay_out_of_current_files`: list tracked files with
`git ls-files`, skip the history paths from Global Constraints and binary files, and assert that no
file matches `(?<![\w./-])python/(src|tests|migrations|pyproject\.toml|uv\.lock|openapi\.json|README\.md)`
or `\bthoth_control_plane\b`. The failure message lists `path:line` for every hit. Find the
repository root from the test file's location (`Path(__file__).resolve().parents[3]`).

- [ ] **Step 2: Run it to see it fail**

Run: `make test T=tests/deployment/test_adrie_names.py`
Expected: FAIL listing hits such as `Makefile:7` and `Dockerfile:40`.

- [ ] **Step 3: Move and rename**

`git mv python control-plane`, then `git mv` the package folder. Replace `thoth_control_plane` with
`adrie_control_plane` and the repository-relative `python/` paths with `control-plane/` in the files
above. `scripts/dev/pytest-wsl.sh` changes `cd "$root/python"` to `cd "$root/control-plane"`.
In `pyproject.toml`: `name = "adrie-control-plane"`, `packages = ["src/adrie_control_plane"]`, the
`artifacts` glob, and `[project.scripts]` keeps `thoth-control` pointing at
`adrie_control_plane.cli:app` (Task 2 adds `adrie-control`). Then `uv lock` with uv 0.13.x.

- [ ] **Step 4: Run the guard test and the suites**

Run: `make test T=tests/deployment/test_adrie_names.py`, then `make lint`, `make test`,
`make test-postgres`, and in `dashboard/`, `renderer/` and `packages/remotion-composition/` their
`bun test`.
Expected: guard PASS; Python suite as before (5,868 passed, 263 skipped at the time of writing);
241 Postgres tests pass; no Bun failures.

- [ ] **Step 5: Commit**

`git commit -m "refactor: move python/ to control-plane/ as adrie_control_plane"`

### Task 2: The `adrie-control` CLI

**Files:**
- Modify: `control-plane/pyproject.toml`, `dashboard/src/lib/i18n.ts` (the `workshop.error.unpriced`
  text in en and id), `dashboard/src/features/templates/WorkshopChat.test.tsx`, and the operator
  docs and scripts that tell someone to run `thoth-control`: `AGENTS.md`, `BLUEPRINT.md`,
  `docs/README.md`, `docs/RUNNING.md`, `docs/operations/stage1-local-docker.md`, `e2e/README.md`,
  `scripts/ops/deploy-stage1.sh`, `docker/test-renderer-offline.sh`,
  `.github/workflows/{container-image,dast}.yml`, `Dockerfile` comments
- Test: `control-plane/tests/test_cli.py`

**Interfaces:**
- Consumes: `adrie_control_plane.cli:app` from Task 1.
- Produces: both console scripts resolve to the same Typer app.

- [ ] **Step 1: Write the failing test**

`test_both_cli_names_run_the_same_app`: read `[project.scripts]` from `pyproject.toml` with
`tomllib` and assert it equals
`{"adrie-control": "adrie_control_plane.cli:app", "thoth-control": "adrie_control_plane.cli:app"}`.

- [ ] **Step 2: Run it to see it fail**

Run: `make test T=tests/test_cli.py::test_both_cli_names_run_the_same_app`
Expected: FAIL, `adrie-control` missing.

- [ ] **Step 3: Add the entry point and switch the instructions**

Add `adrie-control` to `[project.scripts]` and run `uv lock`. Scripts and docs that run the CLI use
`adrie-control`; the i18n text says `adrie-control prices set` in both languages and the dashboard
test expects it.

- [ ] **Step 4: Run the tests**

Run: `make test T=tests/test_cli.py`, the dashboard's `bun test` and `tsc -b`.
Expected: PASS.

- [ ] **Step 5: Commit**

`git commit -m "feat: add the adrie-control command beside thoth-control"`

### Task 3: Current docs and the record

**Files:**
- Move: `docs/python-control-plane.md` to `docs/control-plane.md` (`git mv`) and fix every link to it
- Modify: `README.md`, `control-plane/README.md`, `dashboard/README.md`, `docs/README.md`,
  `docs/DESIGN.md`, `docs/agents/domain.md`, `docs/RUNNING.md`, `AGENTS.md` (the
  `python/openapi.json` path and the `make test` notes), `BLUEPRINT.md`, `CHANGELOG.md` (new entry
  with Next steps), the SDD checkpoint

- [ ] **Step 1: Check links**

Run: a link check over the changed Markdown (every relative link resolves to a file).
Expected: no broken link, and the guard test from Task 1 still passes.

- [ ] **Step 2: Commit**

`git commit -m "docs: point the guides at control-plane/"`

### Task 4: Full verification

- [ ] Run `make lint`, `make test`, `make test-postgres`, the dashboard tests, `tsc -b`, oxlint, both
  dashboard builds, the renderer tests and the offline browser suite on a port of its own.
- [ ] Build the image locally only if CI cannot (CI's "Validate image build" and the stack smoke
  are the gate for the Dockerfile and compose change).
- [ ] Confirm on stage1, read-only, that no editor row holds `thoth_control_plane`.
- [ ] Report, with Next steps: push and pull request, then the operator's deploy, which must move
  `compose.stage1.local.yml` and the image together; afterwards repoint local tooling
  (`D:/thoth-tmp` scripts, `e2e-mcp.sh`) and rebuild the codegraph and graphify indexes.
