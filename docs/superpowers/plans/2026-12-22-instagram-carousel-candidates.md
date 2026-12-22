# Instagram Carousel Candidates Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Instagram carousels that hold a video become attribution candidates, and every video of
an acquired candidate is compared, up to a cap.

**Architecture:**
- Anonymous profile discovery (`parse_profile`) also yields a `DiscoveredVideo` for a carousel
  with a video item.
- `AcquiredCandidate` gains `other_videos`, filled by `RunnerAcquirer`.
- `SourceAttributor._check` compares those videos in order after the first and stops at the
  first accepted one.

**Tech Stack:** Python 3.12, pydantic, pytest-asyncio, ruff. Tests run in WSL through
`make test`.

**Spec:** `docs/superpowers/specs/2026-12-22-instagram-carousel-candidates-design.md`

## Global Constraints

- Work in `D:/thoth-tmp/wt-carousel` on branch `fix/instagram-carousel-videos`. Never touch the
  main checkout.
- Run tests from WSL:
  `wsl -e bash -lc 'cd /mnt/d/thoth-tmp/wt-carousel && make test T=<path>'`.
  Lint with `make lint` the same way.
- Offline only: no live request, push, PR or deploy.
- Commits: one line, `git commit -m "<prefix>: <subject>"`, at most 72 characters, with no body
  and no trailer.
- New fields get a default: `other_videos: tuple[Path, ...] = ()` and `carousel_videos: int = 5`.
- A carousel without a video item never becomes a candidate.
- The acceptance thresholds (`min_inliers`, `min_matched_frames`, `is_copy`) do not change.
- The unmeasured path (no repost frames) keeps using the first video only.

## Review Focus

- **Carousel whose first item is an image and second is a video:** it is a candidate, and the
  video compared first is that video (`_video` takes the first `video` item). Pinned by Task 2's
  image-first test.
- **A later carousel video lies outside the artifact root, or is missing on disk:** it is
  dropped from `other_videos` and never sampled. Pinned in Task 2.
- **The first video's frames fail but the second matches:** the candidate is accepted, not
  `frames_failed`. Pinned in Task 3.
- **More than 5 videos:** the 6th and later are never sampled, which keeps ffmpeg and ORB cost
  bounded. Pinned in Task 3.
- **A repost without a video (photo post):** the topic check transcribes only the first
  candidate video. Pinned in Task 3.

---

### Task 1: Discovery yields carousels with a video

**Files:**
- Modify: `control-plane/src/adrie_control_plane/acquisition/instagram_discovery.py`
  (`parse_profile`, around lines 172-201)
- Test: `control-plane/tests/acquisition/test_instagram_discovery.py`

**Interfaces:**
- Consumes: `_media_of(node) -> list[ResolvedMedia]` (items carry `kind` `"video"` or
  `"image"`), and the existing `_video(node, owner)` and `_photo(node, owner)`.
- Produces: nothing new. `DiscoveryResult.videos` may now hold carousel posts, with a
  `canonical_url` of `/p/<code>/`.

- [ ] **Step 1: Write the failing tests**

  In `test_photo_posts_are_listed_with_their_images` (line 324), node 3 is a carousel holding a
  video. Change its last assertion to `assert result.drops.photo_posts == 1`, and add:

  ```python
  assert "3100000000000000003" in [video.post_id for video in result.videos]
  ```

  Add `test_a_carousel_with_a_video_is_a_candidate_and_one_without_is_not`. Nodes:
  `_node(1)`, a carousel `_node(2, media_type=8, carousel_media=[image, image])` and a carousel
  `_node(3, media_type=8, carousel_media=[image, video])`, where `image`/`video` are the dicts
  from the test above. Assert:

  ```python
  assert sorted(v.post_id for v in result.videos) == ["3100000000000000001", "3100000000000000003"]
  assert sorted(p.post_id for p in result.photos) == ["3100000000000000002", "3100000000000000003"]
  assert result.drops.photo_posts == 1
  ```

- [ ] **Step 2: Run the tests to verify they fail**

  Run: `make test T=tests/acquisition/test_instagram_discovery.py`
  Expected: the two tests FAIL (`photo_posts` 2 instead of 1; the carousel is missing from
  `videos`).

- [ ] **Step 3: Implement it in `parse_profile`**

  For a non-video node, a node whose `_media_of(node)` holds a `kind == "video"` item also goes
  through `_video(node, owner)` into `videos`. It is not counted in `photo_posts`. It is still
  offered to `_photo`. Every other non-video node behaves as today. Update the `_photo`
  docstring: "its videos are left out" now reads "its videos are candidates through `_video`".

- [ ] **Step 4: Run the tests to verify they pass**

  Run: `make test T=tests/acquisition/test_instagram_discovery.py`
  Expected: all PASS.

- [ ] **Step 5: Commit**

  ```bash
  git add control-plane/src/adrie_control_plane/acquisition/instagram_discovery.py control-plane/tests/acquisition/test_instagram_discovery.py
  git commit -m "fix: list instagram carousels with a video as candidates"
  ```

### Task 2: The acquired candidate carries its later videos

**Files:**
- Modify: `control-plane/src/adrie_control_plane/attribution/ports.py:138-141`
  (`AcquiredCandidate`)
- Modify: `control-plane/src/adrie_control_plane/activities/source_attribution.py:118-147`
  (`_video`, `RunnerAcquirer.acquire`)
- Modify: `control-plane/tests/attribution/replay.py:223-235` (`ReplayAcquirer.acquire`)
- Test: `control-plane/tests/activities/test_source_attribution.py`

**Interfaces:**
- Produces:
  - `AcquiredCandidate.other_videos: tuple[Path, ...] = ()`: the report's video items after the
    first, in report order, each resolved inside the artifact root and an existing file.
  - `_videos(report: SourceReport, artifact_root: Path) -> list[Path]`: every valid video path
    in report order. `_video` is then the first item of `_videos(...)`, or `None` when the list
    is empty.
  - `ReplayAcquirer`: an acquired entry may hold `"more_frames": ["<key>", ...]`, which becomes
    `other_videos=(Path("<key>.mp4"), ...)`.

- [ ] **Step 1: Write the failing tests**

  Add `test_the_runner_acquirer_returns_every_video_of_a_carousel`.
  - Build the report from `_report(candidate)` with `media` set to:
    1. an image item;
    2. a video at `a.mp4`;
    3. a video at `b.mp4`;
    4. a video at `../../outside.mp4`;
    5. a video at `missing.mp4`.

    Each location sits under the candidate's report directory, like `report.media[0].location`.
  - Write files for `a.mp4`, `b.mp4` and the outside path only.
  - Assert:

  ```python
  assert acquired.video == (tmp_path / loc_a).resolve()
  assert acquired.other_videos == ((tmp_path / loc_b).resolve(),)
  ```

  The existing `test_the_runner_acquirer_returns_the_candidate_and_its_video` gets
  `assert acquired.other_videos == ()`.

- [ ] **Step 2: Run the tests to verify they fail**

  Run: `make test T=tests/activities/test_source_attribution.py`
  Expected: FAIL with `AttributeError ... other_videos`.

- [ ] **Step 3: Implement `_videos` and the new field, and fill it in `RunnerAcquirer.acquire`**

  Also extend `ReplayAcquirer` as in the Interfaces block. Build `AcquiredCandidate` with a
  keyword `other_videos=`.

- [ ] **Step 4: Run the tests to verify they pass**

  Run: `make test T=tests/activities/test_source_attribution.py tests/attribution`
  Expected: all PASS.

- [ ] **Step 5: Commit**

  ```bash
  git add control-plane/src/adrie_control_plane/attribution/ports.py control-plane/src/adrie_control_plane/activities/source_attribution.py control-plane/tests/attribution/replay.py control-plane/tests/activities/test_source_attribution.py
  git commit -m "feat: keep every video of an acquired attribution candidate"
  ```

### Task 3: Compare every carousel video of a finalist

**Files:**
- Modify: `control-plane/src/adrie_control_plane/attribution/service.py`
  (`Tuning` near line 102; `_check` lines 585-622)
- Test: `control-plane/tests/attribution/test_service.py`

**Interfaces:**
- Consumes: `AcquiredCandidate.other_videos` (Task 2); `ReplayAcquirer` `"more_frames"`
  (Task 2).
- Produces: `Tuning.carousel_videos: int = 5`. This is the most videos compared per finalist,
  the first included.

- [ ] **Step 1: Write the failing tests**

  All tests use `_case()` and `_identify`. The key `"other"` has 2 frames and matches
  `[3, 0, 12]`; the key `"original"` matches `[120, 64, 0]`.

  1. `test_a_later_carousel_video_that_matches_resolves_the_original`:
     - Set `case["acquired"][_url(3)]` to `{"frames": "other", "more_frames": ["original"]}`,
       keeping its report.
     - Assert `verdict == "replaced"`, the source URL `== _url(3)`, and
       `ports.frames.calls.count("original") == 1`.
  2. `test_a_carousel_whose_videos_all_miss_is_no_match`:
     - Give `_url(3)` `"frames": "other", "more_frames": ["other2"]`. Add frames
       `"other2": _frames(2)` and matches `"other2": [5, 0, 0]`.
     - Give `_url(2)` the same `"frames": "other"`.
     - Assert `("unresolved", "no_match")` and `candidates["no_match"] == 2`.
  3. `test_a_first_video_that_fails_to_sample_falls_through_to_the_next`:
     - Set `_url(3)` to `"frames": "unreadable", "more_frames": ["original"]`.
     - Assert `verdict == "replaced"` and that `"frames_failed"` is not in `candidates`.
  4. `test_a_carousel_whose_every_video_fails_is_frames_failed`:
     - Set `_url(3)` to `"frames": "unreadable", "more_frames": ["unreadable2"]`.
     - Assert `candidates["frames_failed"] == 1`.
  5. `test_carousel_videos_past_the_cap_are_never_sampled`:
     - Set `_url(3)` to `"frames": "other", "more_frames": ["other", "other", "original"]`.
     - Call with `carousel_videos=3`.
     - Assert `"original" not in ports.frames.calls` and `candidates["no_match"] >= 1`.
  6. `test_an_unmeasured_carousel_finalist_reads_only_its_first_video`:
     - Use a repost report with `video=False`, and the existing `ON_TOPIC` setup copied from the
       nearest unmeasured test.
     - Give `_url(3)` `"frames": "original", "more_frames": ["other"]`.
     - Assert `ports.transcriber.candidate_calls` holds `"original"` and never `"other"`.

- [ ] **Step 2: Run the tests to verify they fail**

  Run: `make test T=tests/attribution/test_service.py`
  Expected:
  - Tests 1, 3 and 5 FAIL: verdict `unresolved`, or `frames_failed` counted, or a `TypeError`
    on the unknown `carousel_videos`.
  - Tests 2, 4 and 6 may already pass. They pin behavior that must not change; record which.

- [ ] **Step 3: Implement it in `_check`**

  The measured path loops over `[acquired.video, *acquired.other_videos][: carousel_videos]`.
  For each video:
  - Sample its frames. On failure, skip it.
  - Prepare and compare it. With no summary, skip it.
  - Keep the best `(matched_frames, inliers)` by inliers.
  - Accept it when `matched_frames >= min_matched_frames` or `_masked_match(...)` holds. Then
    set the finalist from it and return.

  With no video accepted, the reason is:
  - `frames_failed` when every video failed to sample;
  - otherwise `no_video` when none produced a summary;
  - otherwise `no_match`, with the best numbers kept.

  Log at `info` when the accepted video is not the first:
  `"attribution matched carousel video candidate=%s item=%d"`.

  The unmeasured path (`if not repost`) keeps its current first-video code. Keep the existing
  early `frames_failed` return for the unmeasured path only.

- [ ] **Step 4: Run the tests to verify they pass**

  Run: `make test T=tests/attribution`
  Expected: all PASS.

- [ ] **Step 5: Commit**

  ```bash
  git add control-plane/src/adrie_control_plane/attribution/service.py control-plane/tests/attribution/test_service.py
  git commit -m "feat: compare every carousel video of an attribution finalist"
  ```

### Task 4: Full verification and records

**Files:**
- Modify: `CHANGELOG.md` (a new top entry dated 2026-12-22)

- [ ] **Step 1: Run the full suite and lint**

  Run, in one WSL call:
  `make test > ~/thoth-tmp/carousel-suite.log 2>&1; tail -5 ~/thoth-tmp/carousel-suite.log; make lint`
  Expected: the suite has 0 failures, and ruff check and ruff format --check are clean.

- [ ] **Step 2: Write the CHANGELOG entry**

  Title: `## 2026-12-22 - Compare Instagram carousel videos in source attribution`.

  The entry covers:
  - the gap, and the run that surfaced it (`wf_608d5ee480a4406235b24488`, most likely a Story,
    so this change would not have resolved it);
  - the change, the tests and the suite numbers;
  - the local deploy record of `6bc50bff`, deployed to the local stack on 2026-12-22 with
    rollback at `D:/thoth-tmp/deploy-6bc50bff/rollback.sh`;
  - **Next steps**:
    - push and PR, needing its own approval;
    - one anonymous live read of a profile with a video carousel, to prove the grid carries
      `carousel_media`;
    - deploying this branch, and `6bc50bff` to the VPS;
    - Story discovery stays parked.

- [ ] **Step 3: Commit**

  ```bash
  git add CHANGELOG.md
  git commit -m "docs: record instagram carousel candidates and local deploy"
  ```
