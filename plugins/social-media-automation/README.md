# Social Media Automation

Prepare and review a campaign across YouTube, Instagram, TikTok, Facebook, LinkedIn and X. A local Python MCP server keeps the queue in SQLite. It never logs into a platform, starts a background scheduler or sends a post. For automatic delivery use a separately connected scheduling provider such as [Buffer](https://developers.buffer.com/guides/integrations/mcp.html).

## Start with a draft

Install from [10x-development](https://github.com/Tapuz97/10x-development) or use the repository directly in a client that accepts plugins. The launch command requires Python 3.10+ available as `python3`. The server uses the Python standard library and bundled IANA time zone rules. Named zones such as `Asia/Jerusalem` work offline on Windows, macOS and Linux without a separate pip install. All clients on the same OS account share the queue by default.

> Use the handoff file from ContentStudio to prepare an Instagram Reel and a YouTube Short for next Tuesday at 18:00 in my time zone. Show both captions and a preview. Keep them pending.

1. Use [ContentStudio](https://github.com/Tapuz97/content-studio-plugin) to put a draft JSON next to the finished media, or provide a local image or video directly. Keep files in a stable location. Each draft requires a destination account label and rights reference.
2. Review the proposed time, account, media and copy. The local queue distinguishes pending, approved, rejected, scheduled and published. Approving an item alone sends nothing. Changing the media invalidates delivery checks.
3. For a real schedule, connect the provider separately, authorize the exact batch and verify the returned schedule before recording the ID. Record live URLs separately when publication is confirmed.

## Eleven tools

| Tools | Result |
| --- | --- |
| `import_handoff`, `schedule_post` | Create pending drafts with duplicate checks and SHA-256 media identity |
| `list_posts`, `review_post` | Filter, approve or reject items |
| `due_posts`, `check_delivery` | Inspect due items and revalidate the exact file before delivery |
| `record_scheduled`, `record_publication` | Store an external schedule ID or a reported post URL. The server does not verify remote claims. |
| `export_calendar`, `export_dashboard` | Private CSV and offline HTML previews |
| `analyze_performance` | Calculate weighted engagement by platform from an [example CSV](examples/performance.csv) or a normalized export |

The six skills cover [planning](skills/social-calendar/SKILL.md), [delivery](skills/social-delivery/SKILL.md), [analysis](skills/social-performance/SKILL.md), [hooks](skills/yt-hook/SKILL.md), [titles](skills/yt-title/SKILL.md) and [YouTube SEO](skills/yt-seo/SKILL.md). One post corresponds to one platform, one account and one asset. Long-form YouTube upload, automated engagement, account creation and credential management are outside the plugin.

## Optional connected scheduling

Connect [Buffer's official MCP](https://developers.buffer.com/guides/integrations/other-ai-tools.html) in a supported client using OAuth at `https://mcp.buffer.com/mcp`. Only connect an account you control. Check the account scope and provider limits before uploading. A second connection is unnecessary if the client already has Buffer tools. See the [delivery workflow](skills/social-delivery/SKILL.md) for draft-only, scheduled and manual routes. A pending or approved item does not trigger an upload at its timestamp.

## Optional manual Android staging

The standalone Android adapter is disabled by default and outside the MCP tool list. With Android platform-tools on PATH, explicitly authorize each operation. List devices with `python3 server/android_stage.py --enable-devices list`. Stage an approved MP4 using `python3 server/android_stage.py --enable-devices stage --serial SERIAL --post-id POST_ID`. The adapter checks the local and device file hashes. The separate open and screenshot commands require explicit device selection. Screenshots require an additional allow flag. No composer automation is provided.

## Local data and portability

Queue data, previews, account labels, file paths and permission records are private. The default directory is `~/.local/share/social-media-automation`. Set `SOCIAL_MEDIA_HOME` to an absolute local directory outside the checkout for an isolated queue. The database and exports are not encrypted by the plugin. Never put credentials in any field. HTML snapshots load current local files and may need regeneration after changes.

Portable Agent Plugins and Codex manifests target ChatGPT desktop with local plugins and Codex. Claude Code, Cursor and Gemini CLI have dedicated manifests. Copilot CLI can load the repository as a plugin. Web-only clients need a separate hosted integration for local tools. A local account label is not a login.

## Attribution and maintenance

[Pedrambuilds' YouTube Agent Skill](https://github.com/pedrambuilds/youtube-agent-skill) supplies three MIT-licensed editorial skills, adapted for portable file paths and user-provided channel context. Each includes its original license. [Source revisions](upstream.json) and [daily checks](.github/workflows/refresh.yml) track these files. License changes and unexpected source files require review. Upstream Python is syntax-checked without running it during refresh. The queue, dashboard and delivery workflows are independent of Buffer and the social platforms.

[Python tzdata](https://github.com/python/tzdata) supplies the time zone database. The daily refresh matches the PyPI release with the official Git tag and verifies the wheel SHA-256. It repackages only TZif records into a data-only ZIP and preserves the [copyright notice](vendor/tzdata-LICENSE.txt) and [Apache 2.0 license](vendor/Apache-2.0.txt). The [dependency lock](vendor/tzdata.json) records the exact version and hashes. Run `python scripts/sync_tzdata.py` with authenticated GitHub CLI to refresh it.

Run `python -B -m unittest discover -s server -v` for offline tests. Run `python scripts/check.py` with PyYAML and `python scripts/check_portable.py` with jsonschema for package validation. The latter downloads public manifest schemas. Run `python scripts/hosts.py --write` to regenerate adapters.
