# 10x-development

A public Codex plugin catalog curated by [Tapuz97](https://github.com/Tapuz97). This repository contains the [catalog](.agents/plugins/marketplace.json) and its checks. Each plugin lives in its own project.

| Plugin | Source | What it does |
| --- | --- | --- |
| [WebUi](https://github.com/Tapuz97/webui-plugin) | [MotionSites](https://motionsites.ai/skills), [Unslop](https://github.com/heydamir/unslop), [shadcn](https://github.com/shadcn-ui/ui), [Shadcn Space](https://github.com/shadcnspace/shadcnspace-mcp) | Build websites, add scroll animations and refine existing interfaces. |
| [Browser Automation](https://github.com/Tapuz97/browser-automation-plugin) | [OpenAI's Playwright skill](https://github.com/openai/skills/tree/main/skills/.curated/playwright), [Microsoft Playwright CLI](https://github.com/microsoft/playwright-cli) and [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Automate Chrome, test flows and capture screenshots. |
| [REA](https://github.com/morluto/rea) | [morluto's official npm package](https://www.npmjs.com/package/rea-agents) | Reverse engineering and software analysis. |

## Browse the catalog

```sh
codex plugin marketplace add Tapuz97/10x-development --ref main
codex plugin list --marketplace 10x-development --available --json
```

Choose an entry in the plugin picker or install one by ID, for example `codex plugin add webui@10x-development`. Review the plugin's permissions and prerequisites first. If you already run a standalone MCP server, check for duplicates.

## Updates and attribution

The first two entries follow the main branches of independent packaging repositories. Each repository tracks creator updates and retains its own notices and license files. REA follows the version in its [official catalog](https://github.com/morluto/rea/blob/main/.agents/plugins/marketplace.json). The daily catalog workflow checks the pointers and refreshes that version.

Run `codex plugin marketplace upgrade 10x-development` to refresh the catalog snapshot. Installed plugins have a separate update lifecycle. For a plugin issue, use the linked plugin repository. For a broken pointer, open an issue here.

The daily catalog check also flags disabled or failing WebUi and Browser Automation updates, or a gap of more than 52 hours since the last completed main-branch refresh. This monitor runs independently of REA pointer updates. [View checks](https://github.com/Tapuz97/10x-development/actions/workflows/catalog.yml).
