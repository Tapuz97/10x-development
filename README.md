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

## Installation

Choose your client below. The examples install **WebDesign**. To install another plugin, replace `webdesign` with its ID. Check the linked repository for prerequisites and avoid enabling a second copy of an MCP server you already use.

| Plugin ID | Codex, ChatGPT desktop and Claude Code | Copilot CLI |
| --- | --- | --- |
| `webdesign` | Available | Available |
| `browser-automation` | Available | Available |
| `content-studio` | Available | Available |
| `social-media-automation` | Available | Available |
| `rea` | Requires npm support | See [creator instructions](https://github.com/morluto/rea) |

### Claude Code

Run these commands in a terminal. The first registers the marketplace once. The last lists installed plugins.

```sh
claude plugin marketplace add Tapuz97/10x-development
claude plugin install webdesign@10x-development
claude plugin list
```

Inside Claude Code, you can also run `/plugin marketplace add Tapuz97/10x-development` and browse **Discover** in `/plugin`. Run `/reload-plugins` in an existing session. [Claude Code installation guide](https://code.claude.com/docs/en/plugins/install)

### Codex CLI

```sh
codex plugin marketplace add Tapuz97/10x-development --ref main
codex plugin list --marketplace 10x-development --available --json
codex plugin add webdesign@10x-development
codex plugin list --marketplace 10x-development
```

### ChatGPT desktop

Run the first Codex command above on the same machine and profile. Restart the desktop app, open **Plugins Directory**, select **10x-development** in the marketplace picker and install the plugin. This requires [local plugin support](https://developers.openai.com/plugins/build/plugins). Local MCP servers need a local executor. These commands do not connect them to ChatGPT web or mobile.

### GitHub Copilot CLI

```sh
copilot plugin marketplace add Tapuz97/10x-development
copilot plugin marketplace browse 10x-development
copilot plugin install webdesign@10x-development
copilot plugin list
```

The [Copilot CLI catalog](.github/plugin/marketplace.json) includes Git-backed plugins only. [Copilot plugin commands](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)

### Cursor

Use an individual repository with a `.cursor-plugin/plugin.json` manifest. Clone it into Cursor’s local plugin directory from PowerShell, Bash or Zsh.

```sh
git clone https://github.com/Tapuz97/webdesign-plugin.git "$HOME/.cursor/plugins/local/webdesign"
```

Run **Developer: Reload Window** from the Command Palette, then check **Customize → Plugins**. [Cursor plugins](https://cursor.com/docs/plugins)

### Gemini CLI

Install the individual repository containing `gemini-extension.json`. Review the requested permissions and confirm that the extension appears in the list.

```sh
gemini extensions install https://github.com/Tapuz97/webdesign-plugin
gemini extensions list
```

For Cursor and Gemini CLI, the four Git-backed plugins above use `Tapuz97/<plugin-id>-plugin`. Blender Engineering also supports both clients through its [own repository](https://github.com/Tapuz97/blender-engineering-plugin). For REA, follow [morluto’s instructions](https://github.com/morluto/rea). [Gemini CLI extensions](https://geminicli.com/docs/extensions/)

## Updates and attribution

The Git-backed entries follow the main branches of independent packaging repositories. Each repository tracks creator updates and retains its own notices and license files. REA follows the version in its [official catalog](https://github.com/morluto/rea/blob/main/.agents/plugins/marketplace.json). The daily catalog workflow checks the pointers and refreshes that version.

Run `codex plugin marketplace upgrade 10x-development` to refresh the catalog snapshot. Installed plugins have a separate update lifecycle. For a plugin issue, use the linked plugin repository. For a broken pointer, open an issue here.

The daily catalog check also flags disabled or failing Git-backed plugin updates, or a gap of more than 52 hours since the last completed main-branch refresh. This monitor runs independently of REA pointer updates. [View checks](https://github.com/Tapuz97/10x-development/actions/workflows/catalog.yml).

### Adding a packaged plugin

Provide a portable Agent Plugins manifest, skills and MCP configuration, plus Codex, Claude Code, Cursor and Gemini metadata. Keep version and command updates synchronized and test the package before publishing. Verify Claude and Gemini with their validators, and check local discovery through Copilot CLI. Add the matching pointers in each supported catalog. Preserve the creator's licenses and document any host restrictions.
