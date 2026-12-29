# WebDesign

WebDesign combines four UI skills and two component registry servers in one Codex plugin. Its plugin files live at the repository root. Install WebDesign from the [10x-development marketplace](https://github.com/Tapuz97/10x-development). The servers use Node.js and npx to fetch the versions pinned in [mcp.json](mcp.json).

## Choose a workflow

| Skill | Example request | Source and license |
| --- | --- | --- |
| MotionSites Web Builder | Build a responsive studio homepage with a video hero. | [MotionSites](https://github.com/Motionsites-AI/claude-skill) · [license](skills/motionsites-web-builder/LICENSE) |
| Walk-in | Turn my café photos into a scroll-driven walkthrough. | [MotionSites](https://github.com/Motionsites-AI/walk-in-skill) · [MIT](skills/walk-in/LICENSE) |
| Cinematic Scroll | Reveal the product in three scenes and provide a reduced-motion fallback. | [MotionSites](https://github.com/Motionsites-AI/cinematic-scroll) · [MIT](skills/cinematic-scroll-websites/LICENSE) |
| Unslop | Audit this dashboard at desktop and mobile widths, then fix the layout. | [Damir Sokolovsky, @heydamir](https://github.com/heydamir/unslop) · [CC BY 4.0](skills/unslop/LICENSE) |

Web Builder includes instructions for retrieving individual references at the pinned revision. Its restricted examples and media collections are excluded. Supply your own assets when offline. Walk-in uses a quoted YAML description for compatibility.

The [shadcn](https://github.com/shadcn-ui/ui) and [Shadcn Space](https://github.com/shadcnspace/shadcnspace-mcp) MCP servers support component discovery. The plugin does not bundle their npm packages.

## Maintain the plugin

[Refresh creator releases](.github/workflows/refresh.yml) checks the four repositories on main and the two npm latest versions daily at 04:23 UTC. To run it on demand, select **Actions → Refresh creator releases → Run workflow** on main. Changed skill licenses or unexpected repository identities stop the refresh for review. Checked updates increment the plugin patch version and go directly to main. [upstream.json](upstream.json) records revisions, package versions and integrity metadata.

[Validate WebDesign](.github/workflows/validate.yml) checks pushes and pull requests. It verifies manifests, server arguments, skill metadata, license hashes and script syntax without starting either MCP server. These checks do not review the behavior of upstream code.

For local development, use Python 3.10+, PyYAML 6.0.3 and Node.js. From a clean checkout with an authenticated GitHub CLI, run the following commands and review the diff before committing.

```sh
python scripts/sync.py
python scripts/check.py
git diff
```

The refresh replaces upstream skill files. Keep persistent changes in the adaptation logic in [scripts/sync.py](scripts/sync.py) and its note template.

## Update verification

Every daily or manual main-branch refresh verifies npm archives against their SHA-512 metadata, checks the plugin files and asks each MCP server for its available tools. The runtime check runs on a disposable runner without write permission or persisted checkout credentials. A separate job regenerates any proposed changes and pushes to main only when the resulting Git tree matches the tested tree. When dependencies are current, the publish job is skipped. Inspect the refresh run in Actions if a license, upstream format or runtime changes.

## Supported clients

This repository shares one skills directory and MCP configuration across clients.

| Client | Entry point |
| --- | --- |
| Codex and ChatGPT desktop with local plugins | [10x-development](https://github.com/Tapuz97/10x-development) or the portable Agent Plugins 1.0 files |
| Claude Code | The same marketplace, or load the checkout with `claude --plugin-dir .` |
| GitHub Copilot CLI | Load the checkout with `copilot --plugin-dir .` |
| Cursor | Import this repository as a plugin in a client that supports custom plugins |
| Gemini CLI | Install the repository as an extension with `gemini extensions install https://github.com/Tapuz97/webdesign-plugin` |

The MCP processes run locally. ChatGPT web and mobile cannot launch these commands. A hosted integration would need separate deployment and authentication. This repository does not publish a directory listing or transmit your local configuration.

After editing the portable files, regenerate host metadata with `python scripts/hosts.py --write`. CI checks the generated files and the published Agent Plugins schemas. Both the scheduled updater and manual refresh propagate new versions and MCP pins to all supported manifests.
