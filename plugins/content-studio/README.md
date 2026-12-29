# ContentStudio

Ten skills for making a product demo, explaining data in motion and preparing a cover. The plugin runs in your agent's existing production environment. It has no background service, account login or publishing credentials.

| Task | Skill |
| --- | --- |
| Create a launch video with Hyperframes | [brag](skills/brag/SKILL.md) |
| Make a video directly from a project or site | [brag-slim](skills/brag-slim/SKILL.md) |
| Record a real product flow, plan cuts and inspect the final master | [cinematic-product-video](skills/cinematic-product-video/SKILL.md) |
| Review permitted footage and export vertical clips | [highlight-review](skills/highlight-review/SKILL.md) |
| Choose a strong frame and compare cover variants at feed size | [product-thumbnail](skills/product-thumbnail/SKILL.md) |
| Define the visual treatment | [motion-art-direction](skills/motion-art-direction/SKILL.md) |
| Refine timing, spacing and easing | [animation-principles](skills/animation-principles/SKILL.md) |
| Sequence numbers, icons and supporting text | [animated-infographic](skills/animated-infographic/SKILL.md) |
| Animate comparisons and rankings from data | [chart-animation](skills/chart-animation/SKILL.md) |
| Deliver an overlay with transparency | [lower-thirds](skills/lower-thirds/SKILL.md) |

## Launch videos

Use `/brag` or `/brag-slim` in ContentStudio. No separate Brag installation is required. Both skills come from [Shunit Haviv Hakimi at Latent Spaces](https://github.com/latent-spaces/brag). This edition omits the audio library, cue presets and analysis scripts. Videos default to silence. Provide your own audio or request an original soundtrack.

## Start a project

Select **ContentStudio** in your marketplace. You can also load a checkout through a local plugin directory in Claude Code or Copilot. The root contains the portable Agent Plugins manifest, Codex, Cursor and Claude Code manifests and a Gemini CLI extension manifest. Each points to the same skills by convention.

> Use this recording to show how the customer finds a saved item. Make a 15-second vertical demo, a cover from the payoff frame and a draft handoff. Keep personal details hidden.

Use existing production tools when available. The original workflows support a renderer of your choice. Some upstream examples use Remotion, which has [separate licensing terms](https://www.remotion.dev/docs/license). No external rendering engine or soundtrack is included. The lower-thirds helper needs Node 18+, Playwright Core, Chrome or Chromium, FFmpeg and FFprobe. Optional verification scripts use Bash and FFmpeg or Playwright. The screenshot helper uses npx, which can fetch Playwright. Use trusted local input and a new output directory because some render helpers overwrite existing output paths.

## Trim a local highlight

Use Python 3.10+, FFprobe and FFmpeg with libx264 on a local drive supporting hard links. The default fit mode preserves the original frame with padding. A centered crop is opt-in. Choose a new filename and a source range of at most 180 seconds.

    python skills/highlight-review/scripts/clip.py probe source.mp4
    python skills/highlight-review/scripts/clip.py export source.mp4 demo.mp4 --start 5 --duration 15 --mode fit
    python skills/highlight-review/scripts/clip.py qa demo.mp4
    python skills/cinematic-product-video/scripts/handoff.py demo.mp4 --brief "Original footage, vertical cut"

The export uses H.264 at 1080 × 1920 and 30 fps, with AAC if audio is present. Add `--mute` for silence. The QA step decodes the export and checks its format. Watch the result for context and framing before delivery.

For owned or explicitly permitted Twitch material, see [optional source acquisition](scripts/twitch_source.md). [Clips Studio](https://github.com/ColinGPT9/clips-studio) is a separate optional tool. No creator accounts, device controls or publishing integrations are bundled.

## Deliver a draft

Follow [the handoff guide](skills/cinematic-product-video/handoff.md) to create one JSON sidecar per approved video or thumbnail with Python 3.10+ and FFprobe. An independent **social-media-automation** workflow can consume the file and its brief. Posting needs separate authorization.

## Maintain the package

The **Refresh ContentStudio** workflow checks iArt and Brag every day at 05:17 UTC and on manual dispatch from main. It checks the source identity, MIT license and blob hashes, imports selected Markdown changes, increments the patch version across all five manifests and validates the package before pushing. Changes to iArt helpers, iArt templates, licensing or required file removals stop the refresh for review. Run `python scripts/sync_brag.py` for the [pinned Brag files](brag.lock.json).

Run `python scripts/sync.py` with authenticated GitHub CLI access. Use `python scripts/check.py` with PyYAML and Node, `python scripts/test_handoff.py` and `python scripts/test_clip.py` with FFmpeg and FFprobe, `python tests/test_twitch_source.py` for acquisition checks, and `python scripts/check_portable.py` with jsonschema and network access. See [credits](ATTRIBUTION.md) and [pinned source files](upstream.json).
