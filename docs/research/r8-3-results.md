# R8.3 | The midnight crossing

[Roadmap](ROADMAP.md) · [Earlier context failures](r8-2c-results.md)

**Question.** Can an editor choose a visual relationship from a new brief, explain the choice and revise it without changing the factual claim?

## Scope and source

This is a separate creative direction pilot. The assistant chose a fictional overnight coach scenario and wrote a local generator before seeing the trip ID and times. The first draw was retained. The assistant then read the brief, wrote all copy, selected treatments and critiqued its own choice. The designer knew the kind of puzzle. This is neither blind evaluation nor independent model inference inside Adrie. The prior language rules remain unsuitable for automatic inserts.

At Teras, L54 was scheduled for 28 February 2026 at 23:53 WIB (T) and recorded as departing on 1 March at 00:05 WIB (D). Seven minutes to midnight and five more give a twelve-minute departure delay. Record X is L55 at 00:01. Using it would yield eight minutes for the wrong coach. A bystander guessed why L54 waited. The story offers no verified explanation, arrival time or passenger wait. The graphics are illustrative, not authentic documents.

## Story and choice

| Seconds | Intended viewer question | Editorial move |
| --- | --- | --- |
| 0–3 | How can a coach leave the next month? | Introduce the month change without a duration. |
| 3–6 | When was departure scheduled? | Mark the schedule and date. |
| 6–9 | What happened? | Show the reported departure with a new date. |
| 9–13 | How long did the crossing take? | Connect the two intervals across midnight. |
| 13–16 | What is the answer? | Hold on twelve minutes of departure delay. |

A uses two paper slips as a control. It preserves the source roles but asks the viewer to do the addition. B turns a page boundary into the shared midnight line. The widths follow the 7:5 split. C puts two minute offsets on one dial. They can be mistaken for two hands indicating one clock reading. B is the editorial candidate. No audience result supports a winner.

**Revision.** B originally repeated both dates and both times above the duration bar. The revision removes that block and keeps the midnight divider and the two numbers. It relies more on memory of the preceding shot. Switch B at 9–13 seconds to isolate this change. The three designs also vary in typography and color. Do not infer causality from a preference across designs. All are static proposals with matched Indonesian copy. No new video or audio.

## Verification and limits

The checker accepts only short intervals crossing one midnight in WIB for this exercise. It requires one scheduled record and one actual departure for the target at the same stop. Wrong journey, missing or duplicate record, different zone or stop, arrival, bad or reversed timestamps and stale totals were tested. Initial measurement tests failed, then ten tests passed. The builder also pins the original brief hash. Its text checks cover literal answer timing and total only. They cannot verify all wording or select an edit.

Local folder: %TEMP%/adrie-DhNarQlkwc5/r8-3. Open compare.html directly. The verified R8-3-review.zip bundles the input, protocol, draft, revision, tests, standalone page and screenshot. Preserve brief.json. Running brief.py again creates a different problem and is unnecessary. In an extracted folder with the installed local Chromium headless shell, run:

```powershell
$browser = "$env:LOCALAPPDATA\ms-playwright\chromium_headless_shell-1255\chrome-headless-shell-win64\chrome-headless-shell.exe"
rtk proxy python -B verify.py "$browser"
```

The verifier rebuilt compare.html byte for byte in a temporary folder. A local Chromium test checked all five views for captions and overflow, isolated B's revision and restored it at 390, 820 and 1150 pixels. The 1150 × 930 screenshot was inspected visually. The ZIP manifest verified 16 files. ZIP SHA-256 ffa731231c332b317a9408f0a4d37369350604153f5da264744e93fffcf1d68c.

## Next steps

Review B's two versions at 9–13 seconds. Test the ability to withhold a graphic when the departure record is absent. Keep the R8.2C speaker and topic failures open. First-view recall, sound and real-source transfer remain untested. Audience contact, new capture, provider use, commit, push, PR, merge and deployment each require separate authorization.
