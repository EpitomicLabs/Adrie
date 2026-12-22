# Instagram carousel videos as attribution candidates

Date: 2026-12-22. Size: a small change. Status: awaiting operator approval.

## Intent

Source attribution never compares a video that sits inside an Instagram carousel. Anonymous
profile discovery treats every carousel (`media_type` 8) as a photo post and drops its videos
(`acquisition/instagram_discovery.py`, `parse_profile`). An acquired candidate is then compared
through its first video only (`activities/source_attribution.py`, `_video`). A repost whose
original is a carousel clip therefore always ends `unresolved` / `no_match`, even with the credit
read correctly.

Found while diagnosing run `wf_608d5ee480a4406235b24488` (credit `@desta80s`). That run's
original was most likely an Instagram Story, so this change would not have resolved it. The
carousel gap is real on its own.

## Goals

- A carousel on the profile grid that holds at least one video becomes a video candidate, with
  its post URL, like a single-video post. It goes through the same time window, ranking and
  detail fetch.
- When repost frames exist, every video of an acquired candidate is compared (up to a cap), not
  only the first. The candidate is accepted when any one of them matches, by the existing rule
  (`min_matched_frames` frames at `min_inliers`, or the masked-text `is_copy` fallback).

## Non-goals

- Instagram Stories or Highlights.
- The signed-in Reels discovery path (`InstagramReelsDiscovery`): the Reels tab lists no
  carousels.
- The unmeasured path (no repost video, topic check): it keeps using the first video's
  transcript.
- Recording which carousel item matched in the report.

## Anti-goals

- A carousel without a video must never become a candidate: it would take a finalist slot
  (`max_finalists` 4) from a real video.
- No change to the acceptance thresholds.

## Approaches

1. Carousels with a video become candidates; only the first video is compared. This is the
   smallest change, but it misses a match on the second or a later video.
2. **Chosen by the operator (2026-12-22):** approach 1, plus compare every video of the acquired
   candidate. About three times the change; each extra video costs frame sampling and an ORB
   comparison.

## Design

- **Discovery** (`parse_profile`): a `media_type` 8 node whose `_media_of(node)` holds a
  `video` item also yields a `DiscoveredVideo` (via `_video`). It stays in `photos` too, since
  its images still feed the photo slides. It is no longer counted in `drops.photo_posts`.
  A carousel with no video item behaves as today.
- **Acquired candidate** (`attribution/ports.py`, `AcquiredCandidate`): add
  `other_videos: tuple[Path, ...] = ()`, the report's later video items in report order. It
  defaults to empty, so existing callers and replays keep working. `RunnerAcquirer` fills it with
  the same path checks as `_video` (inside the artifact root, file exists).
- **Comparison** (`AttributionService._check`, measured path only): compare the first video as
  today. If it is not accepted, compare each of `other_videos` in turn, up to
  `AttributionTuning.carousel_videos` (default 5, the first video included), and stop at the
  first that is accepted.
  - The finalist keeps the accepted video's `matched_frames` and `inliers`. With none accepted,
    it keeps the best one's and is rejected `no_match`.
  - A video whose frames fail is skipped. `frames_failed` is the reason only when every video
    failed. `no_video` is the reason only when no video produced a comparison.
- **Log:** one `info` line when a later carousel video is the one that matched, with the item
  position.

## Constraints

- Test-first. Unit tests sit next to the existing ones in
  `tests/acquisition/test_instagram_discovery.py` and `tests/attribution/`.
- Offline only: no live request is needed for the code or the tests.
- The real anonymous grid nodes are assumed to carry `carousel_media` with `video_versions`. The
  photo path already relies on this. The sanitized fixture `tests/fixtures/instagram/profile.json`
  holds videos only, so it does not prove it. Proving it on a real profile is a separate live
  check that needs its own operator approval.

## Left to the builder

- Helper names, and whether `_check` loops inline or through a small helper.
- The test layout inside the existing test files.
