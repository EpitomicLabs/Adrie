# Repository tidy-up

Date: 2026-12-20. Status: approach agreed by the operator on 2026-12-20 ("follow your
suggestion"); this short design awaits approval.

## Intent

The repository is public (EpitomicLabs/Adrie, MIT). Its top level and `docs/` still carry
agent scratch files, design files from the CLIPPER and Thoth eras, and 182 finished specs and
plans next to the few that are still in use. A reader should find current material first, and
history only when they look for it. Nothing that history needs is lost: git keeps every file.

## Approaches

1. **Archive** (chosen): finished specs and plans move to `docs/history/`; only active ones stay
   in `docs/superpowers/`. The agent workflow in `AGENTS.md` keeps working, and new worktrees
   still see the active documents.
2. Remove `docs/superpowers/` from git and keep it local. Cleanest tree, but a fresh worktree
   no longer has the plan it executes, so the workflow would have to change.
3. Leave `docs/superpowers/` and tidy the rest only.

## Changes

- **Agent scratch:** `git rm` `.superpowers/sdd/tiktok-click-captcha/progress.md` (the folder is
  ignored; the file was committed by mistake). `skills-lock.json` belongs to the local
  `.agents/skills` install: untrack it with `git rm --cached` and ignore it, so the local file
  and its tool keep working.
- **Old design files:** `git rm` `design/clipper-reui.pen`, `design/clipper-reui-progress.glsl`,
  `design/clipper-review-desk.pen`, `design/clipper-review-desk-assets/`,
  `design/thoth-dashboard.pen` and `design/thoth-dashboard-v2.pen` (about 18 MB). The dashboard
  in code replaced them. `design/adrie-logo/`, `design/DESIGN.md`, `design/PRD.md` and
  `design/README.md` stay; references to the removed files point at the commit that last held
  them.
- **History:** `git mv` into `docs/history/`, keeping their names:
  - every file in `docs/superpowers/specs/` and `docs/superpowers/plans/` except active work,
    to `docs/history/superpowers/specs/` and `.../plans/`. Active work today is
    `2026-12-20-adrie-internal-rename-design.md` (PRs 2 to 4 remain) and this design;
  - `docs/sessions/`, `docs/decisions/`, `docs/python-scout-migration-roadmap.md` and
    `docs/design/pen-dev-prompts.md`.
- **Links:** every path to a moved file is rewritten in all tracked files, `CHANGELOG.md`
  included, so no link breaks. A check over every relative Markdown link must find no new
  broken link.
- **Docs index:** `docs/README.md` gains one line on `docs/history/`. A spec or plan moves to
  history in the same pull request that completes it.

## Kept as they are (my calls)

- The "stage1" names: PR 4 of the rename design renames them with a fallback.
- The four Dockerfiles and four Compose files at the root: CI, deploy scripts and the
  operator's commands name them; moving them gains little.
- `control-plane/spikes/`: a test imports it.
- `docs/research/`, `docs/adr/`, `docs/operations/`, `docs/ROADMAP.md`.
- `AGENTS.md`: unchanged, because the operator holds uncommitted edits to it. Its pointer to
  `docs/superpowers/` stays correct for active work.

## Checks

- The rename guard test treats `docs/history/` as history.
- Full Python suite and lint, dashboard tests, `tsc -b` and build, renderer tests (CI covers
  the image).
- Link check over every Markdown file.
- `git status` in the operator's main checkout is not touched; after a pull, the removed
  `.superpowers` ledger and the old design files leave that working tree too (git history
  keeps them).
