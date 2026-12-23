# Compose hardening, phase 4 (part A)

Date: 2026-12-23. Status: draft for operator approval.

## Why

`app.adrie.ai.id` is public behind Cloudflare and the VPS now holds the only live copy of the
data. Phases 1 to 3 closed SSH, the firewall and the password sign-in. Phase 4 limits what a
compromised container could do: no Linux capabilities it does not need, no privilege gain
through setuid binaries, and, where it is safe today, no writes to the image's own files.

web, edge, docs and the renderer sandbox already run this way. This change brings the api,
worker, renderer, both Postgres databases and MinIO up to the same bar.

## Goals

- `cap_drop: [ALL]` and `security_opt: [no-new-privileges:true]` on api, worker,
  remotion-renderer, postgresql, editor-postgresql and minio.
- A read-only root filesystem on api, postgresql and editor-postgresql.
- The same Compose files harden the local stack and the VPS.

## Non-goals

- Read-only roots for the worker and the renderer (part B). They write video scratch, browser
  caches and Chromium/Camoufox state in places that only a real workflow run and a real render
  show. Part B waits for that run, which is its own gate.
- Temporal and temporal-ui: their images write config at start; not in phase 4's list.
- Memory, CPU and pid limits.

## Approaches

- **A, two parts (chosen by the operator on 2026-12-23).** Capabilities and
  no-new-privileges everywhere listed above; read-only roots only where every write path is
  known (api, both Postgres). Low risk: the api, worker and renderer already run as uid 10001
  and the sandbox proves the renderer image under the same settings.
- **B, everything at once.** Also read-only worker and renderer, with disk volumes for their
  scratch and caches. Stronger, but a missed write path breaks runs or renders, and proving it
  needs a live run.

## Design

| Service | cap_drop | cap_add | no-new-privileges | read_only | writable paths |
|---|---|---|---|---|---|
| api | ALL | none | yes | yes | `/tmp` tmpfs 1g (uid 10001, mode 0700); `/var/lib/thoth/artifacts` named volume `api-artifacts`; account-profiles bind (as today) |
| worker | ALL | none | yes | no | unchanged |
| remotion-renderer | ALL | none | yes | no | unchanged |
| postgresql, editor-postgresql | ALL | CHOWN, DAC_OVERRIDE, FOWNER, SETGID, SETUID | yes | yes | data bind (as today); `/var/run/postgresql` tmpfs (uid 999, gid 999, mode 3775, as in the image) and `/tmp` tmpfs |
| minio | ALL | none | yes | no | data bind (as today) |

- **api scratch on disk, not in RAM.** `LocalArtifactRoot` stages uploads (up to 512 MB each)
  and received render outputs (up to 2 GB) under `/var/lib/thoth/artifacts/temp`. That is too
  large for a RAM-backed tmpfs on a 15 GB host that also runs the worker. A named volume starts
  as a copy of the image's directory, so it keeps the uid 10001 owner. Unlike the container
  layer it survives a container recreate, so a temp file left by a crash stays until removed.
  The `temp/` files are short-lived, so the cost is small.
- **api `/tmp` in RAM, 1 GB.** Preview proxies, glances, style checks and the workspace
  library write only short-lived, small files there.
- **Postgres capabilities.** The official entrypoint starts as root, fixes the ownership of
  the data and socket directories, then drops to the `postgres` user with `gosu`. Those five
  capabilities are what that needs; `gosu` calls `setuid()` itself, so no-new-privileges does
  not block it.
- **MinIO** runs as root over files that root owns, so it needs no capability back.

## Verification

1. Contract tests in `control-plane/tests/deployment/` pin every row of the table above.
2. A disposable stack built from the real `compose.local.yml` and `compose.local.renderer.yml`
   (its own project name, throwaway data root, no published ports, generated secrets) must
   come up healthy. Inside it, uid 10001 can write `/tmp` and `/var/lib/thoth/artifacts` in
   the api, the api cannot write its root filesystem, and both databases survive a restart.
3. The offline browser smoke runs on the worker image with `--cap-drop ALL` and
   `--security-opt no-new-privileges:true`.
4. After the VPS deploy: every container healthy, the site answers, and `docker diff` shows
   no root-filesystem writes that the settings would now refuse.

## Rollout

Branch `chore/compose-hardening` → PR → merge → VPS deploy, each its own operator gate.
Rollback: restore the two previous Compose files and `up -d`. There is no migration, and the
data stays where it is.

## Left to the builder

- The exact Compose syntax, and how the disposable stack's override drops the published
  ports.
- Contract-test names.
