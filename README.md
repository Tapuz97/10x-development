# 10x-development

A public plugin catalog curated by [Tapuz97](https://github.com/Tapuz97). This repository contains the [catalog](.agents/plugins/marketplace.json) and its checks. Each plugin lives in its own project.

## Available in the marketplace

| Plugin | Source | What it does |
| --- | --- | --- |
| [WebDesign](https://github.com/Tapuz97/webdesign-plugin) | [MotionSites](https://motionsites.ai/skills), [Unslop](https://github.com/heydamir/unslop), [shadcn](https://github.com/shadcn-ui/ui), [Shadcn Space](https://github.com/shadcnspace/shadcnspace-mcp) | Build responsive websites with shadcn components, add scroll animations and refine existing layouts. |
| [Browser Automation](https://github.com/Tapuz97/browser-automation-plugin) | [OpenAI's Playwright skill](https://github.com/openai/skills/tree/main/skills/.curated/playwright), [Microsoft Playwright CLI](https://github.com/microsoft/playwright-cli) and [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Use Playwright to test workflows in Chrome, capture screenshots and diagnose browser errors. |
| [ContentStudio](https://github.com/Tapuz97/content-studio-plugin) | Tapuz97 and [iArt](https://github.com/iart-ai/motion-skills) | Create product videos, short clips, animated charts and thumbnails. Export a draft for review or scheduling. |
| [Social Media Automation](https://github.com/Tapuz97/social-media-automation-plugin) | Tapuz97 and [Pedrambuilds](https://github.com/pedrambuilds/youtube-agent-skill) | Plan campaigns, review posts and track performance. Send approved posts to Buffer for scheduling when connected. |
| [REA](https://github.com/morluto/rea) | [morluto's official npm package](https://www.npmjs.com/package/rea-agents) | Inspect compiled programs and trace how they behave at runtime with reverse engineering tools from morluto. |

## Standalone plugins

These plugins have separate setup instructions and are not yet in the marketplace picker.

| Plugin | Access | What it does |
| --- | --- | --- |
| [Blender Engineering](https://github.com/Tapuz97/blender-engineering-plugin) | Public | Model mechanical parts in Blender, check assembly fit and verify dimensions before 3D printing. |
| [MakerWorld Studio](https://github.com/Tapuz97/makerworld-studio) | Public | Prepare print photos, covers, listings and OpenSCAD apps for MakerWorld. Save a draft or publish a verified release on request. |
| [Marketplace Automation](https://github.com/Tapuz97/marketplace-automation) | Public | Improve product photos, research Israeli asking prices and write Hebrew listings for Facebook Marketplace and Yad2. Publish through Chrome on request. |

## Browse the catalog

```sh
codex plugin marketplace add Tapuz97/10x-development --ref main
codex plugin list --marketplace 10x-development --available --json
```

Choose an entry in the plugin picker or install one by ID, for example `codex plugin add webdesign@10x-development`. Review the plugin's permissions and prerequisites first. If you already run a standalone MCP server, check for duplicates.

## Updates and attribution

The Git-backed entries follow the main branches of independent packaging repositories. Each repository tracks creator updates and retains its own notices and license files. REA follows the version in its [official catalog](https://github.com/morluto/rea/blob/main/.agents/plugins/marketplace.json). The daily catalog workflow checks the pointers and refreshes that version.

Run `codex plugin marketplace upgrade 10x-development` to refresh the catalog snapshot. Installed plugins have a separate update lifecycle. For a plugin issue, use the linked plugin repository. For a broken pointer, open an issue here.

The daily catalog check also flags disabled or failing Git-backed plugin updates, or a gap of more than 52 hours since the last completed main-branch refresh. This monitor runs independently of REA pointer updates. [View checks](https://github.com/Tapuz97/10x-development/actions/workflows/catalog.yml).

## Client compatibility

| Client | How to find the plugins |
| --- | --- |
| Codex and ChatGPT desktop with local plugin support | Use the [Codex catalog](.agents/plugins/marketplace.json) and the local marketplace commands above. |
| Claude Code | Run `/plugin marketplace add Tapuz97/10x-development` and browse the [Claude catalog](.claude-plugin/marketplace.json). |
| GitHub Copilot CLI | Run `copilot plugin marketplace add Tapuz97/10x-development` and browse the [Git catalog](.github/plugin/marketplace.json). |
| Cursor | Use the selected Git-backed plugin repository directly in clients that support custom Cursor plugins. |
| Gemini CLI | Use the selected Git-backed plugin repository URL with `gemini extensions install`. |

REA uses its creator's npm distribution in the Codex and Claude catalogs. The Copilot catalog includes only Git-backed sources. Other REA integrations are managed by the [original project](https://github.com/morluto/rea).

The tools run on the client machine. ChatGPT web and mobile require a separately hosted integration to reach local MCP services. The catalog does not provision network access or publish to a vendor directory.

### Adding a packaged plugin

Provide a portable Agent Plugins manifest, skills and MCP configuration, plus Codex, Claude Code, Cursor and Gemini metadata. Keep version and command updates synchronized and test the package before publishing. Verify Claude and Gemini with their validators, and check local discovery through Copilot CLI. Add the matching pointers in each supported catalog. Preserve the creator's licenses and document any host restrictions.
