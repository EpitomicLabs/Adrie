# Adrie internal rename: design

Status: complete on 2026-12-21 with PR 3; only the removal of the fallbacks is left (section "Removing the fallback").

## Intent

The product and repository became Adrie on 2026-12-19 (PR #186). That change stopped at what people
see: the repository, the image names, the dashboard copy and the logo. The code still carries the
old name everywhere a developer looks, and the Python code lives in a folder named after its
language. The operator asked for the internal names to follow, including the `python/` folder.

The goal is a codebase where a new contributor meets one name, Adrie, without losing any stored
data, signing anyone out by surprise or breaking a running stack.

## Goals

- The Python folder is named for its role: `python/` becomes `control-plane/`.
- The Python package `thoth_control_plane` becomes `adrie_control_plane`, and the CLI
  `thoth-control` becomes `adrie-control`.
- Settings use the prefix `ADRIE_`. Every setting still accepts its `THOTH_` name during a
  transition, so stage1 and the VPS keep working before their env files are edited.
- HTTP headers, cookies, browser storage keys, drag-and-drop types, the composition font family,
  the Temporal task queues and new workflow ID prefixes use `adrie`.
- Container code paths and the container user use `adrie`.
- The local Docker stack stops being called "stage1": the name of the first migration stage (September
  2026) outlived the stage and now only confuses. Files, settings, commands and docs call it the
  local stack.

## Non-goals

- Renaming anything that names stored data (see "Kept names").
- Removing the `THOTH_` fallback. That is a later change, after the operator has edited the env files
  on stage1 and the VPS.
- Rewriting history: CHANGELOG, ROADMAP, specs, plans, ADRs and research notes keep the names they
  were written with. Test fixtures that model stored data keep their data.

## Anti-goals

This fails even if it builds when:

- a database, media bucket or Docker volume is recreated empty, or stored rows point at paths that
  no longer exist;
- a person is signed out without being told it would happen;
- a running Temporal workflow is stranded on a queue no worker polls;
- a setting silently falls back to its default because only its old name was set.

## Kept names

These name data that already exists on stage1 and the VPS. They stay as they are.

| Name | Where | Why it stays |
|---|---|---|
| Compose project `thoth-stage1-local` | `compose.stage1.local.yml` `name:` | Container, network and volume names derive from it. It stays even after PR 4 renames the files. |
| Databases `thoth_editor`, the control-plane database and their roles | compose, `.env` | Renaming a database is a migration of its own. |
| MinIO bucket `thoth-media` | settings default, stored object URLs | Every stored media reference names it. |
| In-container data paths under `/var/lib/thoth/` | Dockerfile, compose | Stored rows may hold absolute artifact and profile paths. The builder checks this; if no row holds such a path, the data paths may move too. |
| Workflow IDs already started | Temporal history, report rows | They are stored identifiers. Only new IDs get the new prefix. |
| Editor migration files and their revision numbers | `migrations/editor` | Applied migrations are recorded by number. |

## Approaches

1. **One change, everything at once, no fallback.** Rename every name in one PR and edit the env
   files on stage1 and the VPS during the same deploy. Shortest code, but any missed env line makes a
   setting silently fall back, and a rollback needs the old env files back. Rejected.
2. **Rename with a transition layer (chosen).** Rename everything in code, but read the old names
   for the settings, cookies, storage keys and queues for one transition period. Deploys need no env
   edit; the operator edits the env files when convenient, and a later small change removes the
   fallback.
3. **Leave internals as Thoth and document it.** No risk, but the operator asked for the rename.
   Rejected.

The operator agreed to approach 2 on 2026-12-20, with `control-plane/` as the folder name, and
added the "stage1" rename as PR 4 the same day.

## Design

The work lands as four pull requests, each deployable and testable on its own. Each one keeps the
full test suite, `make lint`, the dashboard checks and the offline browser suite green.

### PR 1: folder, package and CLI (no runtime behaviour change)

- `git mv python control-plane`; `git mv control-plane/src/thoth_control_plane
  control-plane/src/adrie_control_plane`. Update every import, the alembic version files, the
  `pyproject.toml` package and project names, and every path that names `python/`: Makefile,
  Dockerfile, `.github/workflows/*`, `.github/dependabot.yml`, `scripts/dev/*`, `.gitignore`,
  `dashboard/package.json` (OpenAPI generation), renderer scripts and tests that read files from the
  Python tree, e2e helpers and current docs (README files, `docs/RUNNING.md`,
  `docs/python-control-plane.md` renamed to `docs/control-plane.md`, AGENTS.md, BLUEPRINT.md).
- The CLI entry point becomes `adrie-control`; `thoth-control` stays as a second entry point to the
  same function until the fallback is removed.
- Temporal payloads use the pydantic JSON converter, so module paths are not part of stored
  payloads; the builder confirms no stored JSON names `thoth_control_plane`.
- Check: the image builds, `make test`, `make test-postgres`, and a grep shows no `python/` path or
  `thoth_control_plane` outside history.

### PR 2: settings, headers, cookies and browser names

Split on 2026-12-20: **2a** (settings, with 4b) lands first, with its own plan
`docs/history/superpowers/plans/2026-12-20-adrie-settings-names.md`; **2b** (headers, cookies, browser storage,
drag types and the font) follows with its own plan.

- Settings: each `THOTH_X` field becomes `ADRIE_X` and accepts `THOTH_X` as a second name. When both
  are set and differ, startup fails with a message naming both, so a half-edited env file is loud.
  When only the old name is set, the API and worker log one `warning` listing the old names in use.
- Every other reader of a `THOTH_` variable (CLI, captcha, renderer, e2e configs, scripts, compose
  files, `.env.stage1.local.example`) reads `ADRIE_` first and `THOTH_` second. Compose files pass
  `ADRIE_` names and interpolate `${ADRIE_X:-${THOTH_X}}` where the value comes from the host env.
- Headers: the API sends `X-Adrie-Contract-Version` and `X-Adrie-Render-Checksum`, and keeps sending
  the `X-Thoth-` copies during the transition. Nothing in the dashboard reads them today.
- Cookies: the API sets `adrie_session`, `adrie_device`, `adrie_challenge` and `adrie_oauth`, and
  still accepts the old session, device and challenge cookies. `GET /auth/me`, which the dashboard
  opens with, sets the new names for a browser that holds only the old ones, so nobody is signed
  out. The old cookies stay until the next sign-in or sign-out, so a rollback signs nobody out
  either. `adrie_oauth` and `adrie_editor_preview` are short-lived and have no fallback.
- Browser storage: on start the dashboard moves each `thoth.*` key to its `adrie.*` name (an
  existing new value wins), then reads only the new names. Moved, not copied: a kept old key would
  bring back a value the dashboard has since removed. Drag types become `application/x-adrie-*`; they
  live only inside one page, so no fallback is needed.
- Composition font family `ThothComposition` becomes `AdrieComposition`. A render of the
  `effects-v1` golden must stay pixel-identical, since only the family's name changes.

### PR 3: queues, workflow IDs and container paths

- Task queues become `adrie-control-plane`, `adrie-prompt-proposals` and `adrie-style-harness`. For
  the transition the worker polls both the old and the new names; clients start new work on the new
  names. Workflow IDs stay as they are: none carries `thoth`, and the `wf_` ID is also the
  idempotency check, so a new prefix would let a retry across the deploy start a run twice.
- Container code paths move from `/opt/thoth` to `/opt/adrie` and the user from `thoth` to `adrie`
  with the same UID and GID (10001), so file ownership on mounted volumes is unchanged. The control
  plane's code is in `/opt/adrie/control-plane`. Compose and the scripts call `uvicorn`, `python` and
  `adrie-control` by name, so the same files run the images from before and after the move.
- Data paths stay under `/var/lib/thoth/`. No stored row names them, so they could move, but that
  would only change a name and would tie the images and the Compose files together again.
- Check: the stack smoke, and on stage1 a worker that shows pollers on both the old and new queues.

### PR 4: the local stack is no longer "stage1"

Split by the operator on 2026-12-20: **4a** (files, Compose and env file names, the preflight
command, docs) lands first, with its own plan `docs/history/superpowers/plans/2026-12-20-local-stack-names.md`;
**4b** (the `THOTH_STAGE1_*` settings) lands with PR 2, which brings the settings fallback. The
deploy script keeps the hidden `stage1-local-preflight` name, because it runs the preflight inside
the image it deploys.

- Files: `compose.stage1.local.yml`, `compose.stage1.providers.yml`, `compose.stage1.renderer.yml`
  and `compose.stage1.web.yml` become `compose.local.yml`, `compose.local.providers.yml`,
  `compose.local.renderer.yml` and `compose.local.web.yml` (`git mv`). The examples become
  `.env.local.example` and `.env.local.providers.example`. `docs/operations/stage1-local-docker.md`
  becomes `docs/operations/local-docker.md`; `dashboard/scripts/preview-stage1.ts` becomes
  `preview-local.ts`.
- The `name:` line keeps `thoth-stage1-local`, so the running containers, network and volumes are the
  same ones after the files move.
- The operator's own env files: scripts and the Makefile use `.env.local` and
  `.env.local.providers` when they exist, otherwise `.env.stage1.local` and
  `.env.stage1.providers`, and say which one they read. Renaming the real files is an operator
  action; nothing renames or copies a secrets file.
- Settings: `THOTH_STAGE1_DATA_ROOT`, `THOTH_STAGE1_PROVIDER_ENV_FILE` and
  `THOTH_STAGE1_ACTIVITY_MODE` become `ADRIE_LOCAL_*`, read with the same old-name fallback as PR 2.
- CLI: `adrie-control operations stage1-local-preflight` becomes `operations local-preflight`, and
  the provider preflight likewise; the old command names stay as hidden aliases until the fallback
  removal. The modules `stage1_local_preflight.py` and `stage1_provider_preflight.py` and their tests
  are renamed to match.
- Docs, AGENTS.md and BLUEPRINT.md say "local stack" (and "VPS" for the server). History keeps
  "stage1".
- Check: Compose resolves the same project and services from the new files (`docker compose config`
  compared before and after), the preflight passes with both the old and the new env file name, and
  the offline smokes pass.

### Removing the fallback (later, not in this design's PRs)

After the operator has edited the env files on stage1 and the VPS and no warning about old names
appears, one small change removes the `THOTH_` reads, the old header copies, the old cookie names,
the second CLI entry point, the old queue pollers, the old preflight command names and the
`.env.stage1.*` file fallback. Before it, Temporal must show no open
workflow on an old queue.

## Operator gates

Each PR needs its own approval for push, merge and deploy. Deploying PR 2 or 3 needs no env edit.
Editing the env files on stage1 and the VPS is an operator action. The VPS is outside this
workstation; its overlay and env file must be updated the same way, by the operator or with their
approval.

## Left to the builder

- The exact list of files per PR, found by grep at the time of the work.
- Whether stored rows hold `/var/lib/thoth/` paths (decides whether data paths may move).
- The order of edits inside each PR, as long as each commit keeps the suite green.

## Risks

- Local tooling that names `python/` outside the repo: `D:/thoth-tmp` scripts, the codegraph and
  graphify indexes, and `e2e-mcp.sh`. They are rebuilt or repointed after PR 1 lands.
- Open pull requests that touch `python/` (Dependabot #175, and any branch in flight) will conflict
  after PR 1; they are rebased or recreated.
- Dependabot's `uv` entry and the yt-dlp update workflow name `python/`; PR 1 must move them in the
  same commit as the folder.
