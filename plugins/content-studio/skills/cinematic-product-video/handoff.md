# Handoff to social-media-automation

Prepare a draft only when the user requests distribution prep. Keep the approved asset in a delivery directory with a unique basename. Use Python 3.10+ with FFprobe on PATH and run the bundled script from its skill directory.

```sh
python scripts/handoff.py "/path/to/delivery/demo.mp4" --title "Fit test" --caption "A closer look at the final fit." --brief "Vertical demo. Pair with demo.png. English audience."
```

The command creates `demo.mp4.handoff.json` beside the asset. Each sidecar describes one file. Run it separately for a cover. The relative path is resolved from the JSON directory. Title, caption and brief are optional UTF-8 strings. Put audience, language, target platform, supporting evidence, rights or remaining approvals in the brief. Leave credentials and private information out.

Provide the finished file and its sidecar to `social-media-automation` if available and requested. Confirm its input contract and match SHA-256 before use. If unavailable, return the pair to the user. Keep the draft local until the user explicitly authorizes a posting destination and action. This helper never uploads, schedules or publishes.
