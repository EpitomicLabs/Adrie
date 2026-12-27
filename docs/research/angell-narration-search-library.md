# Angell | Voice timing, evidence search and asset selection

[Silent revision](case-001-carousel-revision.md) · [Search options and pilot](free-search-audit.md) · [Asset sources and reuse gates](asset-source-audit.md)

## Weaknesses before adding sound

- The first silent revision gave the answer at 6 seconds, a manually chosen time. Its voice-free caption durations cannot establish whether spoken emphasis will land. The earlier audit's low-change metric conflates subject motion, captions and camera motion. It is not a retention score.
- A [continuity editing experiment](https://onlinelibrary.wiley.com/doi/full/10.1111/j.1551-6709.2011.01202.x) considers cuts in relation to narrative event boundaries. Test whether viewers connect the filtered portrait to the dated archive, not just whether a cut occurred. [Eye tracking of translated subtitles](https://www.benjamins.com/catalog/tcb.00022.sza) found comprehension varied with speech rate. That population and language pair cannot set a timing threshold for an Indonesian short.
- The uniform is a clue. The job title is attributed speech. Neither verifies an appointment. Replacing the archived portrait with unrelated children could imply they attend that school. The creator's own joke already provides a reaction beat. Avoid a stock meme or an applause track here.
- The education message is still text-led. The jacket motion does not explain student rights. Keep the date, assess recall and obtain supporting material before illustrating a specific event.

## Voice pilot

The operator authorized ElevenLabs using the local master configuration. One direct [timestamped synthesis](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps) used the repository's default Indonesian narration voice and eleven_v4. Script length 285 characters. No footage sent. At the [listed rate](https://elevenlabs.io/pricing/api) of USD 0.08 per thousand, nominal cost is USD 0.0228. Provider character-cost header was 63. This is not an invoice. No key in outputs, logs or repository. No second generation, music or effects.

The reported character sequence matches the script. Added a 100 ms lead and split the recording at 13.14 seconds in a measured pause. Inserted 1.8 seconds of silence to let the filtered photo carry the joke. Kept speech speed. The prepared August sequence now uses frames 60–299 from the prior safe crops. At 30 fps the first visible answer moved to frame 245 (8.17 s), matching the aligned word. The original appointment date remains unknown.

| Seconds | Editorial choice | Follow-up |
| --- | --- | --- |
| 0–5.53 | Separate guesses, visual clue and return | Check pronunciation of Angell and whether the question is clear. |
| 5.53–8.17 | Personal portrait and attribution before the answer | Check whether the wait feels excessive. |
| 8.17–13.23 | Reported answer, then SD in the cropped label | Test removing the second spoken role if it feels redundant. |
| 13.23–15.00 | Filtered portrait, no added words | Native text is small. Test readability before adding effects. |
| 15–23 | Dated archive and education question | Ask what was already said in August and what she wanted changed. |

Local folder %TEMP%/adrie-DhNarQlkwc5/cuts-20261225-carousel-edit-voice. Angell-review.zip contains the narrated cut and a stream-copied silent control with identical H.264, optional SRT from alignment, script lines and diagnostics. Separate SRT can duplicate burned-in editorial text. Do not enable it for the matched comparison. Confirmed 690 states, 690 decoded frames, 720 × 1280, 30 fps, audio and video 23.00 s. Decoded AAC measured −16.1 LUFS integrated, −1.85 dBTP and a 2.18 s quiet interval at −42 dB. Checked samples including frames 244/245, 396/397 and 449/450. The script has not been validated through a human listening or first-view study. Do not rerun voice.py for local tests.

## Why catalog scale is a retrieval problem

On research 39baf92a and the inspected master, the relevant code paths already exist. [Asset records](../../control-plane/src/adrie_control_plane/domain/workspace_assets.py) include workspace, kind, checksum, labels and media metadata. [CLI import](../../control-plane/src/adrie_control_plane/cli.py#L797) and [normalization](../../control-plane/src/adrie_control_plane/application/sfx_library.py) are available. [Repository list](../../control-plane/src/adrie_control_plane/infrastructure/workspace_asset_repository.py#L61) retrieves the workspace. [Narration](../../control-plane/src/adrie_control_plane/activities/narration.py#L120) filters audio effects in memory. [Prompt assembly](../../control-plane/src/adrie_control_plane/application/narration_script.py#L186) lists every offered description and moment even though the default maximum selected is three. Placement lists the workspace again. A later approval check must also validate selected IDs before copying a file.

catalog_test.py measured a synthetic line-format proxy. This is a character count, not product latency, tokens or retrieval accuracy. The full side assumes all rows in the current workspace. The shortlist fixture also tests foreign rows, duplicate identifiers, unapproved assets, speech and mismatched duration. At 100, 1,000, 10,000 and 100,000 rows, full lines used 8,646, 86,490, 864,996 and 8,650,000 characters. Up to six examples per eligible moment used 519, 1,038, 1,038 and 1,038. Zero candidates for unsupported moments. Tests used synthetic metadata only. No media library was imported.

## Recommended implementation order

1. Establish a local decision set with 30 original reaction layouts, 60 reviewed nonmusical SFX and deliberate no-insert controls. Compare top-three usefulness and unsupported reaction rate. For Angell test a brief paper cue at the role label, never over the punchline by default.
2. Preserve workspace isolation. Use the existing PostgreSQL repository and object store. Filter by workspace, reviewed license, intended action, kind, language, no speech, intensity and duration before ranking by meaning, timing and recent use. Use bounded queries and pagination. Cap pilot results at 12 total, allow none and recheck IDs at placement. Do not add another vector store or indexer.
3. Keep a discovery record separate from an approved file. Track provider ID, author, source and license URLs, date checked, permitted uses including redistribution, credit text, moderation status and checksum. Separate a meme layout from its underlying media and localized caption. Deduplicate exact binaries within the workspace. Keep multiple usable segments as in/out offsets. Do not expose a private workspace's inventory or give raw files to an editor without the relevant rights.
4. Run a 100,000-row staged benchmark before bulk import. Measure database latency, prompt bytes, missing assets, quota usage and false inserts. A metadata catalog is cheaper than a media mirror. At 100,000 items averaging 500 kB, originals alone take 50 GB in decimal units. At 10 MB per clip, that rises to 1 TB. Excludes previews, replicas and backups.
5. Add optional external discovery only for an explicit missing fact or illustration after local checks. Apply a per-case cap, no paid fallback, no credentials or private text in queries and human review before use. Results are leads. They do not confer re-use rights or fix the R10 claim-review misses. See both linked audits for sources and restrictions.
