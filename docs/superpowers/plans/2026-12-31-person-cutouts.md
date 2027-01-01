# Person cut-outs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** when the voice says a name, the person the operator matched to that name appears within a few frames.

**Architecture:** the narration workflow reads the story's faces while the script is written. The script card asks which face belongs to each name the script says. After approval a step makes one picture per chosen person, and the draft write puts them at the spoken names on a track of their own.

**Tech Stack:** existing YuNet and ArcFace readers, SAM 2.1 small (ONNX, Apache 2.0) on `onnxruntime`, OpenCV, Temporal, React.

**Spec:** `docs/superpowers/specs/2026-12-31-person-cutouts-design.md` (approved 2026-12-31).

## Global Constraints

- The right person, or nobody: a picture needs an operator's choice, and the face in the cut frame must match that choice again (`MATCH`).
- Nobody accused and no child gets a row.
- Any failure leaves the video as it is today and is logged.
- On in Style A, off in Style B. Fields the older version does not know are left out while empty.
- Entrance scales 0.85, 1.01, 1.03, 0.90, 0.94, 0.98, 1.00, then a slow push to 1.02. In on the frame the name starts, out on the next cut but not before 30 frames.
- No paid call, no download at run time, no name of a real person in the repository.

## Changed from the design, by measurement (2026-12-31)

- **SAM 2.1 instead of BiRefNet.** BiRefNet needs 5.5 to 6.8 GB for one picture and was stopped at 6 GB on the VPS. SAM 2.1 needs 1.3 GB and 2 to 3 s there. It also follows one face, so it separates people who touch, and it scores its own mask.
- **Faces are read during the script step,** not after it, so the row is ready when the operator is.

## Review Focus

- A name said only inside the spoken title: the picture waits for the next mention in that part, it never covers the title.
- Two people who share a family name: the shared word shows nobody.
- An approval before the faces are read: the narration goes on without pictures.
- A re-voice of one line: other lines keep the pictures the operator moved or deleted.
- A name that is also an everyday word: only a capitalised word counts.

---

### Task 1: Who may be asked about, and when a name is said

**Files:** Create `control-plane/src/adrie_control_plane/domain/people.py`; Modify `domain/studio_imports.py` (`MaterialFigure.description: str = ""`) and where the figures are filled; Test `control-plane/tests/domain/test_people.py`.

**Produces:** `may_be_shown(role, description) -> bool`, `said_names(script, names, blocked) -> list[str]` (at most 4), `mentions(name, others, words) -> list[int]` (word indexes), and the models `PersonFace(face_id, seconds, image)`, `StoredFace(PersonFace; template, frames)`, `FaceFrame(asset_id, at)`, `PersonPicture(name, asset, framed)`, `PeopleRecord(names, blocked, faces, chosen, pictures)`, `PeopleChoice(names, faces)`.

- [ ] Tests: accused and child roles refused, a governor whose description mentions children allowed, `Speed` found for `IShowSpeed`, a lowercase everyday word not found, a shared family name found for nobody, a name in a sentence with "terduga" not asked.
- [ ] Red, implement, green, commit `feat: tell which people a script names`.

### Task 2: Read the story's faces

**Files:** Modify `footage/adapters/faces.py`, `footage/faces.py` (`Face.at: float = 0.0`, `Face.quality: float = 0.0`); Create `footage/people.py`; Test `tests/footage/test_people_faces.py`.

**Produces:** `faces_of_story(groups, limit=8) -> list[StoredFace]`: longest on screen first, up to 5 frames each, best quality first and at least 2 s apart.

- [ ] Red, green, commit `feat: keep the best frames of each face in a story`.

### Task 3: Make the picture

**Files:** Create `footage/adapters/person_cutter.py`; Modify `docker/fetch_speech_models.py`, `Dockerfile`, `config.py` (`ADRIE_CUTOUT_MODELS_DIR`); Test `tests/footage/test_person_cutter.py`, `tests/deployment/test_speech_models.py`, `tests/deployment/test_container_contract.py`.

**Produces:** `PersonCutter(models_dir).picture(frames: list[(image, face, others)]) -> tuple[bytes, bool] | None` (a 1080x1920 PNG with the person 590 px tall in the middle, and whether it is a framed photo).

- [ ] A mask is clean when its score is at least 0.90, it holds the chosen face and no other, and it does not run into the left or right edge. Else the best frame becomes a framed photo.
- [ ] Red, green, commit `feat: cut one person out of a frame`.

### Task 4: Put the pictures at the names

**Files:** Create `assembly/people_pictures.py`; Test `tests/assembly/test_people_pictures.py`.

**Produces:** `without_people(document)`, `with_people(narrated, before, pictures, others, voiced, placing) -> EditDocumentV2`. Clip ids `clip_person_<beat>_<n>`, track `track_people` above the b-roll, no `source_role`, so beats, styles and fingerprints do not see them.

- [ ] Red, green, commit `feat: show a person when the voice names them`.

### Task 5: Store, state, decision and style switch

**Files:** Create `migrations/editor/0045_narration_people.sql` with its Alembic file; Modify `editor_models.py`, `narration_store.py`, `domain/narration.py` (`NarrationState.people`, `NarrationDecision.people`), `application/narrations.py`, `domain/style_templates.py` (`NarrationRules.show_people`), `openapi.json`, dashboard types; Tests beside each.

- [ ] Red, green, commit `feat: let the operator match faces to names`.

### Task 6: Workflow, activities and worker

**Files:** Modify `workflows/narration.py` (patch `narration-people`), `activities/narration.py` (`narration_faces`, `narration_pictures`, `_write`), `worker.py`; Tests beside each.

- [ ] Red, green, commit `feat: read faces while the script is written`.

### Task 7: The script card (dashboard, another agent)

**Files:** Create `dashboard/src/features/studio/script/PeopleChoice.tsx` with its test; Modify `ScriptPanel.tsx`, `lib/i18n.ts`.

- [ ] One radio group per name with the faces and "No picture", a waiting line while the faces are read, the choice sent with the approval.

### Task 8: Proof on real pictures

- [ ] Automatic pictures from stored stories, rated blind by an agent who did not write the code, criterion written first: one whole person, nothing of another person, no hole or straight cut.
- [ ] The stream story made by the product code and rendered beside the version the operator chose.
- [ ] Whole Python suite, Ruff, dashboard tests, `tsc -b`, build; CHANGELOG and checkpoint.
