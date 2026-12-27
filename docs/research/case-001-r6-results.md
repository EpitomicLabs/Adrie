# Case 001 · R6 motion benchmark

[Roadmap](ROADMAP.md) · [R5.1 control](case-001-r5-1-results.md) · [R5.2 object study](case-001-r5-2-results.md)

## What changed

Keep both dates, thumbnails, captions, credits and B/C reveal timing on screen as in R5.1. A ring fades in over August and moves toward December along a line with cubic smoothstep easing from local frame 10 through 46. It fades out by frame 60. The direction describes posting order only. A viewer might infer a promotion or follow the ring instead of reading the attribution.

The two engines each rendered a 540 × 702 card for frames 270–359. Only x [128,412), y [504,544) was composited over the respective decoded R5.1 video. All versions including the static controls passed through the same WSL FFmpeg H.264 CRF 15 encode. The shared base is already compressed. Comparisons refer to PNGs before final encoding. These are hybrid cuts. They do not measure full composition performance, typography generation, browser playback or automatic editing taste.

## Local reproduction and checks

Use %TEMP%/adrie-DhNarQlkwc5/cuts-20261224-r6. R6-review.zip contains the six cuts, compare.html and checks.json. Extract together. Use the transition button for review. The three players start independently and can drift. Only script syntax, stills and frame data were checked. No continuous playback or audience test.

- Local npm install scoped to hf with scripts disabled for HyperFrames and GSAP. CLI telemetry and update checks disabled. No login or footage upload. Remotion attempted an automatic browser download despite an existing copy. The run was interrupted. Both successful runs used the preinstalled Remotion headless shell via HYPERFRAMES_BROWSER_PATH. The temporary rm/node_modules junction was detached afterwards.
- For a fresh run use a new output folder with the same sibling R5 assets. Reconnect the local renderer dependencies under rm, run node rm/render.cjs and the installed HyperFrames CLI with render hf --format png-sequence --fps 30 --workers 2 --no-browser-gpu --output hyperframes. Run python build.py and python check.py with ffprobe available. Do not overwrite existing outputs.
- Each PNG matched the static reference outside the patch. Within it, 8,230 pixel locations summed over time differed between engines. Both ring centers moved monotonically with matching start, midpoint and end samples. All six files had a single 540 × 960 video stream at 30 fps and 480 readable frames. A frame 298 check distinguished the unfilled right side from the static control. ZIP integrity passed.
- Similarity under identical design direction gives no good basis to rank creative quality. Compare the static control against one animated cut before investing in engine-specific variations.

## R6 — Matched timeline motion

On 39baf92a, Remotion 4.0.548 and HyperFrames 0.10.68 rendered the same three-second connector. Of 90 PNG pairs, 55 matched exactly and 35 differed by at most 271 pixels per frame. All six silent 16-second cuts decoded fully. The benchmark covers a single motion layer. Editorial benefit remains unknown. See docs/research/case-001-r6-results.md.

### Next steps

Compare static and moving versions within one opening at normal speed. Test a different visual explanation against the same control, retain the object and paraphrase tests from R5.2. Audience outreach, new capture, provider spend, commit, push, PR, merge and deploy each require separate authorization.
