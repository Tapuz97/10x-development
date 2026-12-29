# Optional Twitch import

Use one explicitly selected public source you own or have permission to reuse. Keep the evidence privately and supply a short record ID. The helper records your declaration and cannot verify permission. Chat can contain names and messages. Keep it private and get separate authorization for chat collection.

Run with Python 3.10+ from the plugin root. These examples only print plans and use placeholder IDs.

```sh
python scripts/twitch_source.py clip ExampleClip new-clip --rights own --reference capture-01
python scripts/twitch_source.py vod 123456 new-vod --start 60 --end 180 --rights permission --reference grant-02
python scripts/twitch_source.py chat 123456 new-chat --start 60 --end 180 --rights permission --reference grant-03
```

Use a clip slug, numeric VOD ID or plain HTTPS Twitch link without query parameters. Clips import one whole clip. VOD and chat require integer seconds from the source start, with a maximum span of 900 seconds. Start must be between 0 and 604800.

Add `--execute` only to request the network transfer. It requires the separately installed [TwitchDownloaderCLI](https://github.com/lay295/TwitchDownloader/blob/master/TwitchDownloaderCLI/README.md) on PATH and FFmpeg for VODs. Neither tool is bundled. No login, source discovery, device control or posting is provided.

Choose a new folder inside an existing private working directory. A completed import writes `source.mp4` or `chat.json` plus `provenance.json` with source, requested range, rights reference, byte count and SHA-256. The external command has a ten-minute timeout. Treat any partial output from a failed run as unusable. Inspect media and timing before editorial use. Keep the receipt and chat outside public deliverables.
