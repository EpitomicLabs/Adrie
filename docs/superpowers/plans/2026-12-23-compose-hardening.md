# Compose Hardening (Phase 4, Part A) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Drop every Linux capability and privilege gain the api, worker, renderer, both Postgres
databases and MinIO do not need, and give the api and both databases read-only roots.

**Architecture:** Compose keys only, in `compose.local.yml` (api, worker, postgresql,
editor-postgresql, minio) and `compose.local.renderer.yml` (remotion-renderer), so the local
stack and the VPS take the same settings. YAML-parsed contract tests pin them. A disposable
stack built from the real Compose files proves that they start and write where they must.

**Tech Stack:** Docker Compose, pytest + PyYAML (already used by `test_renderer_isolation.py`), bash.

**Spec:** `docs/superpowers/specs/2026-12-23-compose-hardening-design.md`

## Global Constraints

- `cap_drop: [ALL]` and `security_opt: [no-new-privileges:true]` on api, worker, remotion-renderer, postgresql, editor-postgresql, minio.
- Postgres `cap_add: [CHOWN, DAC_OVERRIDE, FOWNER, SETGID, SETUID]`; no `cap_add` anywhere else in this change.
- `read_only: true` on api, postgresql and editor-postgresql only. Worker, renderer and minio stay writable (part B).
- api: `tmpfs: ["/tmp:uid=10001,gid=10001,mode=0700,size=1g"]`; `/var/lib/thoth/artifacts` on the named volume `api-artifacts`.
- Postgres: `tmpfs: ["/var/run/postgresql:uid=999,gid=999,mode=3775", "/tmp:size=256m"]`.
- Temporal and temporal-ui untouched. No memory, CPU or pid limits.
- Commits: one line, `git commit -m "<prefix>: <subject>"`, at most 72 characters, no body, no trailer.
- Never stage `.superpowers/`, `graphify-out/`, `.codegraph/`, `.serena/`, `reports/`, `research_notes/`; `git add -f` for `docs/superpowers/`.
- Tests run from WSL: `make test T=<path relative to control-plane>`, `make lint`.
- No push, PR, merge, deploy or restart of the local or VPS stack in this plan.

## Review Focus

1. A Postgres data directory that already exists (the VPS and local data): the entrypoint must still start with the five capabilities and no root writes. Task 3 restarts each database over its existing data.
2. A named volume replacing an in-image directory: the first mount must copy uid 10001 ownership, or every upload fails with permission denied. Task 3 writes into it as uid 10001.
3. `editor migrate` runs through `compose run api`, so it inherits the read-only root. Task 3 runs the migration in the disposable stack.
4. The browser smoke used by every deploy must exercise the worker's real runtime flags, or a Camoufox break caused by them would only show in a live run. Task 2.
5. The VPS overlays (`compose.vps.yml`, `compose.edge.yml`, not in the repo) only set logging, ports and environment for these services. Checked on 2026-12-23: no conflict. Task 3's `docker compose config` on the merged files proves the keys survive the merge.

---

### Task 1: Hardening keys and their contract tests

**Files:**
- Modify: `compose.local.yml` (services postgresql, editor-postgresql, minio, api, worker; top-level `volumes:`)
- Modify: `compose.local.renderer.yml` (service remotion-renderer)
- Modify: `docs/operations/local-docker.md` (one short paragraph after the data-root setup: the api's scratch lives in the `api-artifacts` volume, and which roots are read-only)
- Test: `control-plane/tests/deployment/test_local_compose_contract.py`

**Interfaces:**
- Produces: the merged Compose config Task 3 starts; the named volume `api-artifacts`.

- [ ] **Step 1: Write the failing tests** (YAML-parsed, next to the existing service tests)

```python
import yaml

HARDENED = ("api", "worker", "postgresql", "editor-postgresql", "minio")
POSTGRES = ("postgresql", "editor-postgresql")
POSTGRES_CAPS = ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID"]

def _services(relative_path: str) -> dict:
    return yaml.safe_load(_repo_text(relative_path))["services"]

def test_services_drop_capabilities_and_privilege_gain() -> None:
    services = _services("compose.local.yml")
    renderer = _services(RENDERER_OVERLAY)["remotion-renderer"]
    for name, service in [*((n, services[n]) for n in HARDENED), ("remotion-renderer", renderer)]:
        assert service["cap_drop"] == ["ALL"], name
        assert service["security_opt"] == ["no-new-privileges:true"], name
        assert service.get("cap_add") == (POSTGRES_CAPS if name in POSTGRES else None), name

def test_api_and_databases_have_read_only_roots() -> None:
    compose = yaml.safe_load(_repo_text("compose.local.yml"))
    services = compose["services"]
    api = services["api"]
    assert api["read_only"] is True
    assert api["tmpfs"] == ["/tmp:uid=10001,gid=10001,mode=0700,size=1g"]
    assert {"type": "volume", "source": "api-artifacts",
            "target": "/var/lib/thoth/artifacts"} in api["volumes"]
    assert "api-artifacts" in compose["volumes"]
    for name in POSTGRES:
        assert services[name]["read_only"] is True, name
        assert services[name]["tmpfs"] == [
            "/var/run/postgresql:uid=999,gid=999,mode=3775", "/tmp:size=256m"], name
    for name in ("worker", "minio"):
        assert "read_only" not in services[name], name
    assert "read_only" not in _services(RENDERER_OVERLAY)["remotion-renderer"]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-compose-hardening && make test T=tests/deployment/test_local_compose_contract.py'`
Expected: the two new tests FAIL with `KeyError: 'cap_drop'` / `KeyError: 'read_only'`; every other test passes.

- [ ] **Step 3: Add the keys** to the six services exactly as the Global Constraints give them, the `api-artifacts` mount in the api's `volumes:` list (beside account-profiles), and `volumes: {api-artifacts: {}}` at the top level. Then add the paragraph to `docs/operations/local-docker.md`.

- [ ] **Step 4: Run the deployment tests**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-compose-hardening && make test T=tests/deployment'`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add compose.local.yml compose.local.renderer.yml docs/operations/local-docker.md control-plane/tests/deployment/test_local_compose_contract.py
git commit -m "chore: drop container capabilities and make api and db roots read-only"
```

### Task 2: The browser smoke runs with the worker's runtime flags

**Files:**
- Modify: `docker/test-browser-offline.sh` (the `docker run` line)
- Test: `control-plane/tests/deployment/test_local_compose_contract.py`

**Interfaces:**
- Consumes: the worker's `cap_drop` and `security_opt` from Task 1.

- [ ] **Step 1: Write the failing test**

```python
def test_browser_smoke_runs_with_the_worker_runtime_flags() -> None:
    worker = _services("compose.local.yml")["worker"]
    smoke = _repo_text("docker/test-browser-offline.sh")
    assert worker["cap_drop"] == ["ALL"]
    assert "--cap-drop ALL" in smoke
    assert "--security-opt no-new-privileges:true" in smoke
```

- [ ] **Step 2: Run it to verify it fails**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-compose-hardening && make test T=tests/deployment/test_local_compose_contract.py'`
Expected: FAIL on `"--cap-drop ALL" in smoke`.

- [ ] **Step 3: Add `--cap-drop ALL --security-opt no-new-privileges:true`** to the smoke's `docker run`.

- [ ] **Step 4: Run the smoke and the tests**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-compose-hardening && make smoke-browser IMAGE=<the adrie image the local stack runs, from docker ps> && make test T=tests/deployment'`
Expected: `scrapling_capability=true`, then all tests pass. If the browser fails under the flags, stop: that is a finding against the spec, not something to work around.

- [ ] **Step 5: Commit**

```bash
git add docker/test-browser-offline.sh control-plane/tests/deployment/test_local_compose_contract.py
git commit -m "test: run the browser smoke with the worker's runtime flags"
```

### Task 3: Prove the hardened stack in a disposable project

Not committed: a scratch harness in `D:/thoth-tmp/compose-hardening-check/`, run in WSL. Evidence goes to the ledger.

**Interfaces:**
- Consumes: the Compose files from Task 1.

- [ ] **Step 1: Write `check.sh`.** It must:
  - use project name `adrie-harden-check`, a fresh data root under `~/thoth-tmp/harden-check` (with `postgres`, `editor-postgres`, `minio` and `account-profiles`, the last owned by 10001), and an env file generated with `openssl rand -hex` for every `:?` variable both Compose files require;
  - use the images the local stack runs now (from `docker ps`);
  - add an override that sets `ports: !reset []` on api and temporal-ui and does not change any hardening key;
  - only ever tear down its own project.
- [ ] **Step 2: Run, in order:**
  1. `config --quiet`, and a `config` grep showing `read_only: true` and `cap_drop` on the api.
  2. `up -d --wait` on the databases, temporal and minio.
  3. `run --rm --no-deps api adrie-control editor migrate`.
  4. `up -d --wait api worker remotion-renderer`.
  5. In the api: `touch /tmp/x` and `touch /var/lib/thoth/artifacts/temp-x` succeed; `touch /opt/x` fails with a read-only filesystem error.
  6. `restart` both databases, then `--wait` healthy.
  7. `docker inspect` shows `CapDrop=[ALL]` and `no-new-privileges` on all six.
  8. `docker diff` on worker and renderer.
  9. `down --volumes`.

  Expected: every container healthy, each probe as stated, and nothing of the project left afterwards (`docker ps -a`, `docker volume ls` filtered by the project name).
- [ ] **Step 3: Ledger the output.** On a failure, stop and use superpowers:systematic-debugging. A fix changes Task 1's keys and test together, in a new commit.

### Task 4: Records and the full suite

**Files:**
- Modify: `CHANGELOG.md` (new top entry)
- Modify: `.superpowers/sdd/compose-hardening/progress.md` (checkpoint; not committed)

- [ ] **Step 1: Write the CHANGELOG entry** with:
  - this change, with Task 3's evidence;
  - the 2026-12-23 operations it carries, each with the facts already in the operator's reports:
    - the data move local → VPS;
    - the laptop backup (DB daily, media weekly);
    - the b06aa66b VPS deploy;
    - the VPS reboot into kernel 7.0.0-56;
  - **Next steps:** PR, merge, VPS deploy (each its own gate), then part B.
- [ ] **Step 2: Run the full checks**

Run: `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-compose-hardening && make lint && make test'`
Expected: lint clean, the full suite passes (count recorded).

- [ ] **Step 3: Scan the diff** for secrets, the operator IP, the VPS IP and the operator email, with patterns kept outside the repository. It must show nothing new apart from image digests already in the repository.

- [ ] **Step 4: Commit**

```bash
git add CHANGELOG.md && git add -f docs/superpowers/specs/2026-12-23-compose-hardening-design.md docs/superpowers/plans/2026-12-23-compose-hardening.md
git commit -m "docs: record the compose hardening and the 2026-12-23 vps operations"
```
