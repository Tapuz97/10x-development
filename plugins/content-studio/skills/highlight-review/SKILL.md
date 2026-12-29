---
name: highlight-review
description: Review permitted local footage for highlights, rank candidate timecodes, trim a selected interval and export a quality-checked 1080 by 1920 clip with FFmpeg and a draft handoff. Use for gaming clips, demos and short vertical video edits.
---

# Highlight review

Work on owned footage or material with permission for the intended edit and destination. Record source, creator credit, allowed use, audio restrictions and unknowns. A public link alone does not establish reuse rights. Use [the optional Twitch source guide](../../scripts/twitch_source.md) only for specifically requested, authorized acquisition. [Clips Studio](https://github.com/ColinGPT9/clips-studio) is an optional separate tool for candidate discovery. Never assume it is installed.

## Find a self-contained moment

Inspect the video with available playback or frame tools and listen to the relevant dialogue when possible. Flag uncertain audio and missing context. If you can only inspect metadata, state that limitation and work from supplied timecodes.

Rank up to three candidates. Record precise in/out seconds, a hook, the decisive action, the outcome, anything a vertical crop would remove and any private material. Prefer a clear result over loudness. Leave enough setup to understand the stakes and hold briefly after the payoff. Verify each candidate by watching through both cuts. Preserve the requested range if supplied.

## Export the selected clip

Use Python 3.10+, FFmpeg with libx264 and FFprobe. Run these examples from the skill directory, with new output filenames.

```sh
python scripts/clip.py probe /path/to/source.mp4
python scripts/clip.py export /path/to/source.mp4 /path/to/highlight.mp4 --start 12.5 --duration 18 --mode fit
python scripts/clip.py qa /path/to/highlight.mp4
```

Fit retains the full picture with black padding. Use `--mode crop` only when a centered portrait crop is appropriate and approved. Check important faces, subtitles, action and interface edges first. Use `--mute` to exclude audio. The helper keeps the first audio stream otherwise. Exports are limited to 180 seconds. Use a local drive supporting hard links for atomic delivery. Commands never overwrite existing files.

Play the output. Verify the hook is visible, the outcome is intact, subtitles and game HUD remain readable, audio stays synchronized, and no private notifications or accidental frames slipped in. Report the measured duration and any remaining limitations. After approval, follow [the draft handoff](../cinematic-product-video/handoff.md) and include source timecodes and credits in the brief. No upload or account access is part of this workflow.
