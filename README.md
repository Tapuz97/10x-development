<img src="assets/10x-development.svg" width="92" alt="10x">

# 10x-development

A public plugin catalog curated by [Tapuz97](https://github.com/Tapuz97). This repository contains the [catalog](.agents/plugins/marketplace.json) and generated Codex packages. Each plugin has its own source repository.

## Available in the marketplace

| Plugin | Source | What it does |
| --- | --- | --- |
| <img src="assets/webdesign.svg" width="44" alt=""><br>[WebDesign](https://github.com/Tapuz97/webdesign-plugin) | [MotionSites](https://motionsites.ai/skills), [Unslop](https://github.com/heydamir/unslop), [shadcn](https://github.com/shadcn-ui/ui), [Shadcn Space](https://github.com/shadcnspace/shadcnspace-mcp) | Build responsive websites with shadcn components, add scroll animations and refine existing layouts. |
| <img src="assets/browser-automation.svg" width="44" alt=""><br>[Browser Automation](https://github.com/Tapuz97/browser-automation-plugin) | [OpenAI's Playwright skill](https://github.com/openai/skills/tree/main/skills/.curated/playwright), [Microsoft Playwright CLI](https://github.com/microsoft/playwright-cli) and [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Use Playwright to test workflows in Chrome, capture screenshots and diagnose browser errors. |
| <img src="assets/content-studio.svg" width="44" alt=""><br>[ContentStudio](https://github.com/Tapuz97/content-studio-plugin) | Tapuz97, [Shunit Haviv Hakimi / Latent Spaces](https://github.com/latent-spaces/brag) and [iArt](https://github.com/iart-ai/motion-skills) | Create product videos, clips, animated charts and thumbnails. Make launch videos with Brag or Brag Slim. |
| <img src="assets/social-media-automation.svg" width="44" alt=""><br>[Social Media Automation](https://github.com/Tapuz97/social-media-automation-plugin) | Tapuz97 and [Pedrambuilds](https://github.com/pedrambuilds/youtube-agent-skill) | Plan campaigns, review posts and track performance. Send approved posts to Buffer for scheduling when connected. |
| <img src="assets/reverse-api-engineer.svg" width="44" alt=""><br>[Reverse API Engineer](https://github.com/kalil0321/reverse-api-engineer) | [kalil0321](https://github.com/kalil0321) | Generate typed API clients from browser workflows on websites you own or have permission to test. |
| <img src="assets/rea.svg" width="44" alt=""><br>[REA](https://github.com/morluto/rea) | [morluto's official npm package](https://www.npmjs.com/package/rea-agents) | Inspect compiled programs and trace how they behave at runtime with reverse engineering tools from morluto. |
| <img src="assets/blender-engineering.svg" width="44" alt=""><br>[Blender Engineering](https://github.com/Tapuz97/blender-engineering-plugin) | Tapuz97 | Model mechanical parts in Blender, check assembly fit and verify dimensions before 3D printing. |
| <img src="assets/makerworld.svg" width="44" alt=""><br>[MakerWorld Studio](https://github.com/Tapuz97/makerworld-studio) | Tapuz97 | Prepare print photos, covers, listings and OpenSCAD apps for MakerWorld. Save a draft or publish a verified release on request. |
| <img src="assets/marketplace-automation.svg" width="44" alt=""><br>[Marketplace Automation](https://github.com/Tapuz97/marketplace-automation) | Tapuz97 | Improve product photos, research Israeli asking prices and write Hebrew listings for Facebook Marketplace and Yad2. Publish through Chrome on request. |

### Content creation

**ContentStudio** includes `brag` and `brag-slim` by [Shunit Haviv Hakimi / Latent Spaces](https://github.com/latent-spaces/brag). Install ContentStudio once for both skills. This edition omits the upstream sound library and defaults to silent video. If you already installed standalone Brag, disable it to avoid duplicate skills.

## Installation

Choose your client below. The examples install **WebDesign**. To install another plugin, replace `webdesign` with its ID. Check the linked repository for prerequisites and avoid enabling a second copy of an MCP server you already use.

| Plugin ID | Codex, ChatGPT desktop and Claude Code | Copilot CLI |
| --- | --- | --- |
| `webdesign` | Available | Available |
| `browser-automation` | Available | Available |
| `content-studio` | Available | Available |
| `social-media-automation` | Available | Available |
| `blender-engineering` | Available | Available |
| `makerworld` | Available | Available |
| `marketplace-automation` | Available | Available |
| `reverse-api-engineer` | Available | Available |
| `rea` | Requires npm support | See [creator instructions](https://github.com/morluto/rea) |

**Reverse API Engineer** includes [kalil0321’s CLI](https://github.com/kalil0321/reverse-api-engineer#readme). Install `reverse-api-engineer` from this marketplace and use `@reverse-api-engineer`. The skill runs the bundled command with Python 3.11+ and uv or pip. First use needs internet access to download pinned dependencies. Each release uses a private environment under the user cache, shared across projects. The launcher leaves the system PATH and project environments unchanged.

Agent mode also needs Node.js 20.19+ with npx and access to a model provider. Optional SDKs and browsers require separate setup. Use only authorized workflows and keep captured requests and session data private. The separate `rea` plugin uses morluto’s npm package.

For Blender Engineering, install Blender and the Blender Lab extension. For MakerWorld Studio, follow the [dependency and browser setup](https://github.com/Tapuz97/makerworld-studio#install-and-test). Marketplace Automation requires Python and uv. Signing in to a seller account is only needed for account-specific work.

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

The [Copilot CLI catalog](.github/plugin/marketplace.json) includes the Git-backed entries and the bundled Reverse API Engineer skill. [Copilot plugin commands](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)

### Cursor

Use an individual repository with a `.cursor-plugin/plugin.json` manifest. Clone it into Cursorג€™s local plugin directory from PowerShell, Bash or Zsh.

```sh
git clone https://github.com/Tapuz97/webdesign-plugin.git "$HOME/.cursor/plugins/local/webdesign"
```

Run **Developer: Reload Window** from the Command Palette, then check **Customize ג†’ Plugins**. [Cursor plugins](https://cursor.com/docs/plugins)

### Gemini CLI

Install the individual repository containing `gemini-extension.json`. Review the requested permissions and confirm that the extension appears in the list.

```sh
gemini extensions install https://github.com/Tapuz97/webdesign-plugin
gemini extensions list
```

For Cursor and Gemini CLI, use the linked repository for each Tapuz97 plugin. Marketplace Automation lives in a subfolder. Clone the project and select the plugin folder in Cursor or run the following commands for Gemini CLI.

```sh
git clone https://github.com/Tapuz97/marketplace-automation.git
gemini extensions install ./marketplace-automation/plugins/marketplace-automation
```

For REA, follow [morlutoג€™s instructions](https://github.com/morluto/rea). [Gemini CLI extensions](https://geminicli.com/docs/extensions/)

## Updates and attribution

Codex and ChatGPT desktop read the seven Tapuz97 plugins from [generated packages](plugins). This makes the artwork and descriptions available before installation. Edit the linked source repositories. The [lock file](plugins.lock.json) records each version, commit, executable path and package digest. Every six hours and on manual dispatch, CI rebuilds packages from public `main` commits, verifies metadata and icons, and publishes changes together. Run `python .github/check_catalog.py --refresh` from a clean checkout with GitHub CLI authenticated to reproduce the refresh.

Claude Code and Copilot keep their Git pointers. ContentStudio checks the original Brag project during its own refresh. The [catalog workflow](https://github.com/Tapuz97/10x-development/actions/workflows/catalog.yml) validates the seven projects and monitors their update workflows.

[Reverse API Engineer](plugins/reverse-api-engineer) follows kalil0321’s stable releases every six hours. The catalog checks ownership, the release tag, the MIT license and the upstream skill. It matches the PyPI wheel to the GitHub release checksum and tagged source, then exports hashed dependencies from the creator’s lockfile. The marketplace adapts the skill’s setup and command examples to use the bundled launcher. CI tests startup and reuse in two clean projects before publishing the matching package digest.

REA is maintained by [morluto](https://github.com/morluto/rea). CI matches the stable [npm release](https://www.npmjs.com/package/rea-agents) to GitHub Releases and verifies the archive integrity, license and plugin manifests. Claude installs the npm package directly. Codex lists a local package with the creatorג€™s skill documentation and the catalogג€™s REA icon. On first use, `npx` needs network access to load the matching version of the official runtime. Check the supported Node versions with `npm view rea-agents engines`.

Run `codex plugin marketplace upgrade 10x-development` to refresh the catalog snapshot. Installed plugins have a separate update lifecycle. For a plugin issue, use the linked plugin repository. For a broken pointer, open an issue here.

### Adding a packaged plugin

Provide a portable Agent Plugins manifest, skills and MCP configuration, plus Codex, Claude Code, Cursor and Gemini metadata. Keep version and command updates synchronized and test the package before publishing. Verify Claude and Gemini with their validators, and check local discovery through Copilot CLI. Add the matching pointers in each supported catalog. Preserve the creator's licenses and document any host restrictions.
