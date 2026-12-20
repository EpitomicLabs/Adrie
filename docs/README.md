# Adrie documentation

[Repository home](../README.md) · [Run locally](RUNNING.md) · [Change history](../CHANGELOG.md)

## Choose a starting point

| I want to… | Start here |
| --- | --- |
| Open the dashboard or run a development server | [Running Adrie](RUNNING.md) |
| Work on the dashboard or Studio | [Frontend development](../dashboard/README.md) and [design guidelines](DESIGN.md) |
| Test the UI without a live account | [Offline dashboard preview](../e2e/README.md#offline-redesign-preview) |
| Work on workflows or the API | [Control plane setup](../control-plane/README.md), [HTTP contract](control-plane.md#v1-http-contract), and [events](control-plane.md#events-and-reconnect) |
| Configure sign-in or developer access | [Authentication and tokens](control-plane.md#sign-in-and-developer-access) |
| Prepare or check a Docker deployment | [Local stack operations](operations/local-docker.md) |
| Use the approved logos | [Light Pen and Bloom](../design/adrie-logo/README.md) |

## Understand the project

- [Blueprint](../BLUEPRINT.md) describes the architecture and subsystem status.
- [Roadmap](ROADMAP.md) records priorities and dated milestones. Check the
  [changelog](../CHANGELOG.md) for work completed since each milestone.
- [Architecture decisions](adr) explain major trade-offs.
- [Design files](../design/README.md) and the [active specifications](superpowers/specs) cover work in progress.
- [History](history/) keeps finished specifications and plans, session notes and the migration roadmap.
  A spec or plan moves there in the pull request that completes it.

## Names in the repository

**Epitomic** is the organization and **Adrie** is the product. Older design files,
migration plans, and historical records use Thoth or CLIPPER. The executable
`adrie-control`, Python package `adrie_control_plane`, `ADRIE_*` settings, and
`@thoth/*` imports are still active identifiers. Use their exact spelling. The older `THOTH_*`
setting names still work until the env files are renamed.

## Verify a change

From the repository root in WSL, use `make help` for the task list.

| Scope | Checks |
| --- | --- |
| Python | `make test` and `make lint` |
| Dashboard | `make dashboard-test` and `make dashboard-build`, then `bun run lint` inside `dashboard/` |
| Browser behavior | [Deterministic browser tests](../e2e/README.md) |

Keep credentials in the local environment. Remove secrets, signed URLs, and
private media from screenshots, reports, and issue descriptions.
