"""Generate the local entry points for each supported host. No secrets or absolute paths."""
import argparse
import json
from pathlib import Path

NAME = 'social-media-automation'
TITLE = 'Social Media Automation'
DESC = 'Plan campaigns, review local posts, export a calendar and analyze performance. Optionally hand approved posts to a connected Buffer scheduler.'
AUTHOR = {'name': 'Tapuz97'}
BASE = 'https://agent-plugins.org/schemas/1.0.0/'


def command(root):
    return {'command': 'python3', 'args': ['-B', root + '/server/main.py']}


def build(version):
    common = dict(name=NAME, description=DESC, version=version)
    meta = dict(common, author=AUTHOR)
    ui = dict(displayName=TITLE, developerName='Tapuz97', category='Productivity',
              shortDescription='Plan and review social posts', longDescription=DESC,
              logo='./assets/icon.svg', composerIcon='./assets/icon.svg',
              defaultPrompt=['Plan a week of posts for this campaign.', 'Review due posts and check their source files.',
                             'Compare engagement by platform from my analytics CSV.'])
    def servers(root):
        return {NAME: command('${' + root + '}')}
    portable = dict(type='stdio', cwd='${PLUGIN_ROOT}', **command('${PLUGIN_ROOT}'))
    return {
        'plugin.json': {'$schema': BASE+'plugin.schema.json', **meta,
                        'extensions': {'com.openai': {'interface': ui}}},
        'mcp.json': {'$schema': BASE+'mcp.schema.json', 'mcpServers': {NAME: portable}},
        '.codex-plugin/plugin.json': dict(meta, skills='./skills/', mcpServers='./mcp.json', interface=ui),
        '.claude-plugin/plugin.json': dict(meta, mcpServers=servers('CLAUDE_PLUGIN_ROOT')),
        '.cursor-plugin/plugin.json': dict(meta, displayName=TITLE, mcpServers=servers('CURSOR_PLUGIN_ROOT')),
        'gemini-extension.json': dict(common, mcpServers=servers('extensionPath')),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--bump', action='store_true')
    parser.add_argument('--write', action='store_true')
    options = parser.parse_args()
    root = Path('plugin.json')
    version = json.loads(root.read_text())['version'] if root.exists() else '0.1.0'
    if options.bump:
        base, patch = version.rsplit('.', 1)
        version = base + '.' + str(int(patch) + 1)
    for filename, data in build(version).items():
        path = Path(filename)
        if options.bump or options.write:
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')
        if json.loads(path.read_text(encoding='utf8')) != data:
            raise ValueError('Stale host manifest: '+filename)
    print(NAME, version, 'host manifests agree')
