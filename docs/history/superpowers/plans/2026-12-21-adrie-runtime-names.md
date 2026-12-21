# Adrie task queues and container paths (rename PR 3) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Temporal task queues, the code paths and user inside the images, and the scratch names are `adrie`, and no run is stranded when it deploys.

**Architecture:** The three queue constants change, so every client starts new work on the new names. For the transition the worker opens a second poller per queue under the old name. The images keep their code in `/opt/adrie` under the user `adrie`, with the same UID and GID. Compose and the scripts call `uvicorn`, `python` and `adrie-control` by name through the image's `PATH`, so one set of Compose files runs the old and the new image.

**Tech Stack:** Python 3.12, Temporal Python SDK, Docker BuildKit, Compose, Bun and Remotion (images only).

**Spec:** `docs/history/superpowers/specs/2026-12-20-adrie-internal-rename-design.md`, section "PR 3".

## Global Constraints

- Task queues become `adrie-control-plane`, `adrie-prompt-proposals` and `adrie-style-harness`. The worker polls both the old and the new names; clients start new work on the new names.
- Container code paths move from `/opt/thoth` to `/opt/adrie`, and the user from `thoth` to `adrie`, with the same UID and GID (10001).
- Kept names do not change: Compose project `thoth-stage1-local`, network `stage1-private`, Temporal namespace `thoth-stage1`, database and role `thoth_editor`, bucket `thoth-media`, the data paths under `/var/lib/thoth/`, the `@thoth/*` packages, `thoth_pat_`, and the vault context `thoth-source-accounts/fingerprint/v1`.
- The local default `ADRIE_CONTROL_PLANE_ARTIFACT_ROOT=.thoth-artifacts` stays: it names a folder that developers already have.
- The three golden sets must verify unchanged. No golden is re-approved or promoted.
- `AGENTS.md` stays untouched, because the operator has uncommitted edits to it. History documents keep their names.
- No new packages, no migration, no env edit to deploy.
- Commits: one line each, a Conventional Commits prefix, at most 72 characters, no body and no trailer.
- In Git Bash, set `MSYS_NO_PATHCONV=1` before a grep for `/opt/...`. Without it the shell rewrites the pattern and the search silently misses files.

## Rulings made while planning

- **Workflow IDs do not change.** The spec asks for `adrie-` prefixes, but no ID carries `thoth`: they are `wf_<digest>`, `narration/…`, `narration-revoice/…`, `prompt-proposal/…`, `story-assist/…`, `style-generate/…` and `style-harness/…`. The `wf_` ID is also the idempotency check: it is derived from the actor and the idempotency key, so a new prefix would let a retry across the deploy start the same run twice.
- **Data paths stay under `/var/lib/thoth/`.** The spec allows a move because no stored row depends on them: a scan of every text and JSON column in the local editor database found none. Moving them gains only the name, and it would tie the images and the Compose files together again through the profile mount.
- **`/opt/thoth/python` becomes `/opt/adrie/control-plane`**, the folder's name in the repository.
- **Compose calls programs by name.** Both the old and the new image put their virtual environment first on `PATH` (checked in the running worker). This keeps DAST green on the pull request, which runs the master images with the new Compose files. It also means a rollback needs only the old image pins.
- **No compatibility link from `/opt/thoth`.** No env file, on the local stack or the VPS, and none of the VPS's own Compose files names a path there.
- **Scratch prefixes and page markers are included.** The spec does not list them. They live inside one process or one container, so they need no fallback, and leaving them would keep `thoth` in the code for no reason. Task 3 can be dropped without touching the others.

## Review Focus

1. A run that is in progress while the worker restarts: it continues on its old queue and finishes (Task 1, old pollers and the replay test).
2. A rollback after new work started: an old worker does not poll the new queues, so that work would wait forever. The rollback must first see zero running workflows (Task 4 documents it; nothing in the repository enforces it today).
3. A source account's sealed Camoufox profile written by the old image, whose browser lived in `/home/thoth`: it opens in the new image and keeps its cookies (Task 2, step 6).
4. The new Compose files with the old images, and the old image pins after a rollback: the API and its health check start (Task 2, step 5).
5. An operator's own `ADRIE_WHISPER_MODEL_DIR=/opt/thoth/...`: the worker refuses to start with `whisper_model_missing`, never silently without speech (existing `check_media_tools` behaviour and tests).

## Files

- Task 1: `infrastructure/temporal_gateway.py`, `activities/prompt_proposal.py`, `domain/style_harness.py`, `worker.py` (all under `control-plane/src/adrie_control_plane/`), their tests, `docs/RUNNING.md`, `docs/control-plane.md`.
- Task 2: `Dockerfile`, `Dockerfile.renderer`, `Dockerfile.renderer-f1`, `compose.local.yml`, `compose.local.renderer.yml`, `scripts/ops/deploy-local.sh`, `docker/test-browser-offline.sh`, `docker/test-renderer-offline.sh`, `config.py`, `cli.py`, `.env.local.example`, `docs/control-plane.md`, comments in `renderer/src/probe-server.test.ts`, the deployment tests.
- Task 3: the scratch prefixes and page markers in `control-plane/src/` and `renderer/src/`, with their tests.
- Task 4: full checks, spec, `docs/operations/local-docker.md`, `CHANGELOG.md`, finished plans to `docs/history/`.

---

### Task 1: Task queues

**Interfaces:**
- Produces: `TASK_QUEUE = "adrie-control-plane"`, `PROMPT_PROPOSAL_TASK_QUEUE = "adrie-prompt-proposals"`, `STYLE_HARNESS_TASK_QUEUE = "adrie-style-harness"`; in `worker.py`, `old_queue_name(queue: str) -> str`, and a keyword `task_queue: str` on `build_source_investigation_worker`, `build_prompt_proposal_worker` and `build_style_harness_worker` that defaults to the queue's constant.

- [ ] **Step 1: Write the failing tests**

In `tests/test_worker.py`, `test_run_worker_serves_the_prompt_proposal_queue` records every queue. Let its `source_worker` stub record its `task_queue` keyword too, and assert:

```python
    assert sorted(queues) == [
        "adrie-control-plane",
        "adrie-prompt-proposals",
        "adrie-style-harness",
        "thoth-control-plane",
        "thoth-prompt-proposals",
        "thoth-style-harness",
    ]
```

Change the queue literals in `test_prompt_proposal_gateway.py`, `test_prompt_proposal.py` (two) and `test_style_harness_workflow.py` to the new names. Then add to `tests/workflows/test_narration_workflow.py`, following its existing environment and stub activities:

```python
async def test_a_run_started_before_the_queue_rename_still_replays() -> None:
    """Its history names the old queues; the new code must not call that non-deterministic."""
    # Run NarrationWorkflow to completion as the tests above do, then fetch its history.
    history = (await handle.fetch_history()).to_json()
    assert "adrie-prompt-proposals" in history
    old = history.replace("adrie-prompt-proposals", "thoth-prompt-proposals")
    await Replayer(workflows=[NarrationWorkflow], data_converter=pydantic_data_converter).replay_workflow(
        WorkflowHistory.from_json(handle.id, old)
    )
```

- [ ] **Step 2: Run them and see them fail**

Run: `bash scripts/dev/pytest-wsl.sh tests/test_worker.py tests/workflows tests/infrastructure/test_prompt_proposal_gateway.py -q`
Expected: the changed assertions fail on the old names.

- [ ] **Step 3: Implement**

Change the three constants. `old_queue_name` returns `"thoth-" + queue.removeprefix("adrie-")`, with a comment that it goes when the rename's fallback goes. In `run_worker`, replace the three-part `async with` by a `contextlib.AsyncExitStack` that enters every builder twice, for the new name and for `old_queue_name(...)`. Build the narration activities once and share them, as today.

Each poller keeps its own `max_concurrent_activities`. While a run from before the deploy is still active, one source activity can therefore run next to one from the new queue. Say so in a comment; a deploy should wait for zero running workflows, so this is the exception.

- [ ] **Step 4: Run the tests again**

Same command. Expected: all pass, among them the existing replay tests over the stored histories, which name `thoth-control-plane`.

- [ ] **Step 5: Prove the old poller with a real server**

Run one throwaway check against the SDK's local test server: start a stub workflow on `old_queue_name(TASK_QUEUE)` with a worker built the way `run_worker` builds it, and expect it to complete. If the harness in `tests/conftest.py` can hold it in a few lines, keep it as a test.

- [ ] **Step 6: Docs and commit**

Update the queue name in `docs/RUNNING.md:63` and `docs/control-plane.md:15`.

```bash
git add control-plane docs/RUNNING.md docs/control-plane.md
git commit -m "feat: name the task queues adrie and still poll the old ones"
```

---

### Task 2: Paths and user in the images

**Interfaces:**
- Produces: `/opt/adrie/control-plane` (code, `.venv`, migrations), `/opt/adrie/models`, `/opt/adrie/assets`, `/opt/adrie/bin`, `/opt/adrie/renderer`, `/opt/adrie/packages`; user and group `adrie` (10001), home `/home/adrie`; `/usr/local/share/adrie-apt`.

- [ ] **Step 1: Change the contracts first**

In `tests/deployment/test_container_contract.py`, `test_local_compose_contract.py` and `tests/domain/test_attribution_events.py`, change `/opt/thoth/python` to `/opt/adrie/control-plane`, every other `/opt/thoth` to `/opt/adrie`, `/home/thoth` to `/home/adrie`, `--chown=thoth:thoth` to `--chown=adrie:adrie` and `USER thoth` to `USER adrie`. Leave every `/var/lib/thoth` assertion.

Add to `test_local_compose_contract.py`:

```python
def test_compose_and_scripts_call_the_image_by_program_name() -> None:
    """One set of files runs the images from before and after the path rename (PR 3)."""
    for name in (
        "compose.local.yml",
        "compose.local.renderer.yml",
        "scripts/ops/deploy-local.sh",
        "docker/test-browser-offline.sh",
        "docker/test-renderer-offline.sh",
    ):
        assert ".venv/bin/" not in _repo_text(name), name
```

In `tests/deployment/test_adrie_names.py`, extend `OLD` with `|/(?:opt|home)/thoth\b|\bthoth:thoth\b|\bUSER thoth\b`, and add a test that no current file outside the tests contains `thoth-control-plane`, `thoth-prompt-proposals` or `thoth-style-harness`.

- [ ] **Step 2: Run them and see them fail**

Run: `bash scripts/dev/pytest-wsl.sh tests/deployment tests/domain/test_attribution_events.py -q`
Expected: failures that name the old paths.

- [ ] **Step 3: Implement**

- The three Dockerfiles: the paths, user, group and home above. Keep the order of the layers, the UID and GID, and `/var/lib/thoth`. In `Dockerfile.renderer`, the check that compares `COMPOSITION_ENTRY_POINT` uses the new path.
- `compose.local.yml`: the API command starts with `uvicorn`, and the health check runs `python -c`. `compose.local.renderer.yml`: the renderer's work root is `/tmp/adrie-renderer`.
- `deploy-local.sh`: run `adrie-control`. `test-browser-offline.sh`: `--entrypoint python`. `test-renderer-offline.sh`: `uvicorn` and `python`, `/tmp/adrie-renderer`; its check that the renderer holds no control plane becomes `test ! -e /opt/adrie/control-plane`.
- `config.py` (four model paths), `cli.py:794` (asset catalog), `.env.local.example`, `docs/control-plane.md`, and the two path mentions in `renderer/src/probe-server.test.ts`.

- [ ] **Step 4: Run the tests again, and lint the workflow**

Same command. Expected: all pass. Run `actionlint` only if a workflow file changed.

- [ ] **Step 5: Build the images and run them offline**

Build all three images and the web image from the worktree, detached in WSL. The first build runs every heavy layer again (models, browsers, dependencies). Expected, in this order:

1. `docker/test-browser-offline.sh <image>` prints `scrapling_capability=true`, for the new image and for the current master image.
2. `docker/test-renderer-offline.sh <image> <renderer> <web>` passes with the new images.
3. The same smoke passes with the current master API image. This is the case that DAST and a rollback depend on.
4. `D:/thoth-tmp/fixes/f1_verify4.sh` reports 0 changed pixels in every frame of the three releases. A difference stops the task and goes to the operator.
5. `docker run --rm --entrypoint id <image>` prints `uid=10001(adrie) gid=10001(adrie)`.

- [ ] **Step 6: Open an old browser profile in the new image**

With no network: in the current master image, open a Camoufox persistent profile in a scratch directory, set a persistent cookie from a page served on loopback, and close it. Open the same directory in the new image and read the cookie back. Expected: the same value. Use `AccountProfiles` for the seal and unseal, so the archive format is covered too. No real account or profile is used.

- [ ] **Step 7: Commit**

```bash
git add Dockerfile Dockerfile.renderer Dockerfile.renderer-f1 compose.local.yml compose.local.renderer.yml scripts docker control-plane renderer .env.local.example docs/control-plane.md
git commit -m "refactor: keep the image code in /opt/adrie under user adrie"
```

---

### Task 3: Scratch names

**Interfaces:** none; every name is used inside one process or one container.

- [ ] **Step 1: Change the tests' literals, and see them fail**

Change them in `tests/acquisition/accounts/test_profiles.py`, `tests/acquisition/test_browser.py`, `tests/acquisition/test_x_service.py` and `tests/footage/test_service.py`. Then extend the queue-name test of Task 2 with:

```python
SCRATCH = re.compile(r"data-thoth|__thothCard|thoth-no-card|[\"']thoth-[a-z-]+-?[\"'*]")
```

It applies to `control-plane/src/` and `renderer/src/`, except test files, with two allowed values: the bucket `thoth-media` and `old_queue_name`'s prefix `"thoth-"`.

- [ ] **Step 2: Implement**

Rename the temporary-directory prefixes (`thoth-profile-`, `thoth-session-`, `thoth-media-`, `thoth-media-verify-`, `thoth-region-`, `thoth-discovery-`, `thoth-frames-`, `thoth-frame-`, `thoth-footage-`, and the renderer's), the page markers `data-thoth-card`, `data-thoth-comment` and `window.__thothCard`, and `thoth-no-card`, to `adrie`. Two pairs must change together, or a cleanup silently stops working: `mkdtemp` and the glob in `profiles.py`, and the downloader's prefix and `SCRATCH_GLOB` in `footage/service.py`.

- [ ] **Step 3: Run the tests**

Run: `bash scripts/dev/pytest-wsl.sh tests/acquisition tests/footage tests/deployment tests/attribution tests/assembly -q`, and `bun run test` with `bun run typecheck` in `renderer/`.
Expected: all pass. On Windows the renderer tests need the repository's `ffmpeg.exe` at the worktree root; remove the copy afterwards.

- [ ] **Step 4: Commit**

```bash
git add control-plane renderer
git commit -m "refactor: rename the scratch folders and page markers to adrie"
```

---

### Task 4: Full checks and records

- [ ] **Step 1: Look for stragglers**

Run, with `MSYS_NO_PATHCONV=1`: `git grep -niE "thoth" -- control-plane/src renderer/src dashboard/src packages Dockerfile* compose* scripts docker`
Expected: only the kept names, the fallbacks (settings, cookies, headers, storage keys, old pollers, the second CLI name) and prose about the past. List what remains in the report.

- [ ] **Step 2: Full checks**

`make lint`, `make test` and `make test-postgres` from WSL; the dashboard's tests, `tsc -b` and build; the renderer's tests and type check. If Task 3 changed a file after the images were built, build again and repeat the two smokes and the goldens.

- [ ] **Step 3: Spec and operations docs**

In the spec's PR 3 section, record the rulings on workflow IDs, data paths and `/opt/adrie/control-plane`. Its "Removing the fallback" section already lists the old pollers.

In `docs/operations/local-docker.md`, "Restart and rollback preparation", add: before a deploy, and before a rollback to an image older than this change, check that no workflow is running. An older worker does not poll the `adrie-` queues, so after a rollback a run on them would wait forever. Give the `temporal workflow count` command.

- [ ] **Step 4: History**

This is the design's last pull request. Move the spec and the four plans that finish with it (`2026-12-20-local-stack-names.md`, `2026-12-20-adrie-settings-names.md`, `2026-12-21-adrie-browser-names.md` and this one) to `docs/history/superpowers/`, and fix the links that name them, except in `CHANGELOG.md`.

- [ ] **Step 5: `CHANGELOG.md` and commit**

One entry for this work, with evidence and next steps. One entry for the deploys of 2026-12-21: master `7a61c6e0` (PR #195) runs on the local stack and the VPS, no migration, no running workflow, healthy, no errors in the logs; not tested there: a render and a new run.

```bash
git add CHANGELOG.md docs
git commit -m "docs: record the adrie runtime names and the 7a61c6e0 deploys"
```

## After the merge (each step needs its own approval)

1. **Deploy to the local stack, then the VPS.** The images are new from the first layer up, so each machine downloads all of them once. That is several gigabytes; use the resumable download if the registry resets. Check for zero running workflows first.
2. **Check after each deploy:** four pollers on each of the three new queues and on each of the three old ones, a clean log, and one real run started by the operator.
3. **Rollback:** only with zero running workflows. It needs the old image pins; the new Compose files can stay.
4. **Removing the fallbacks** (settings, cookies, headers, storage keys, old pollers) stays a separate, later change, once the env files carry the new names.
