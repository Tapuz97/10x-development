"""Validate catalog pointers against public main branches and published REA releases."""
import sys
from distribute import distribute
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import urllib.request

PROJECTS = {
    'webdesign': 'webdesign-plugin',
    'browser-automation': 'browser-automation-plugin',
    'content-studio': 'content-studio-plugin',
    'social-media-automation': 'social-media-automation-plugin',
    'blender-engineering': 'blender-engineering-plugin',
    'makerworld': 'makerworld-studio',
    'marketplace-automation': 'marketplace-automation',
}


def api(path):
    return json.loads(subprocess.check_output([
        'gh', 'api', 'repos/' + path, '-H', 'Accept: application/vnd.github.raw+json'
    ], timeout=45))


def version(value):
    assert re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', value), value
    return tuple(map(int, value.split('.')))


def catalog(path, names):
    doc = json.loads(Path(path).read_text(encoding='utf8'))
    assert doc['name'] == '10x-development'
    entries = {p['name']: p for p in doc['plugins']}
    assert len(entries) == len(doc['plugins']) and entries.keys() == names, path
    return entries


def check_rea(source):
    repo = api('morluto/rea')
    assert (repo['id'], repo['owner']['id']) == (1209966933, 76467478)
    assert source == dict(source='npm', package='rea-agents', version=source['version'])
    release = api('morluto/rea/releases/latest')
    with urllib.request.urlopen('https://registry.npmjs.org/rea-agents/latest', timeout=30) as r:
        pkg = json.load(r)
    v = pkg['version']
    assert version(v) >= version(source['version']), 'Refusing a downgrade'
    assert not (release['draft'] or release['prerelease'])
    assert release['tag_name'] == 'rea-agents-' + v, 'GitHub and npm releases differ'
    assert pkg['name'] == 'rea-agents' and pkg['license'] == 'MIT'
    assert pkg['repository']['url'] == 'git+https://github.com/morluto/rea.git'
    url = f'https://registry.npmjs.org/rea-agents/-/rea-agents-{v}.tgz'
    assert pkg['dist']['tarball'] == url
    with urllib.request.urlopen(url, timeout=90) as r:
        data = r.read(128 * 1024 * 1024)
    assert pkg['dist']['integrity'] == 'sha512-' + base64.b64encode(hashlib.sha512(data).digest()).decode()
    # Read metadata only. Never extract or execute the package.
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for path in ('.claude-plugin/plugin.json', '.codex-plugin/plugin.json'):
            member = archive.getmember('package/' + path)
            assert member.isfile() and member.size < 1024 * 1024
            manifest = json.load(archive.extractfile(member))
            assert manifest['name'] == 'rea' and manifest['version'] == v
    print('rea', v, release['html_url'], flush=True)
    return v


def check_brag(codex, claude, copilot):
    repo = 'latent-spaces/brag'
    github = dict(source='github', repo=repo, ref='main')
    assert codex['source'] == dict(source='url', url=f'https://github.com/{repo}.git', ref='main')
    assert codex['category'] == 'Creativity'
    assert claude == copilot and claude['source'] == github
    metadata = api(repo)
    assert (metadata['id'], metadata['owner']['id']) == (1271560627, 292754346)
    assert not metadata['archived'] and metadata['default_branch'] == 'main'
    sha = api(repo + '/commits/main')['sha']
    files = ('plugin.json', '.codex-plugin/plugin.json', '.claude-plugin/plugin.json')
    manifests = [api(repo + '/contents/' + f + '?ref=' + sha) for f in files]
    v = manifests[0]['version']
    version(v)
    assert all(m['name'] == 'brag' and m['version'] == v and m['license'] == 'MIT' for m in manifests)
    tree = api(repo + '/git/trees/' + sha + '?recursive=1')
    paths = {f['path'] for f in tree['tree'] if f['type'] == 'blob' and f.get('size')}
    assert {'skills/brag/SKILL.md', 'skills/brag-slim/SKILL.md', 'LICENSE'} <= paths
    print('brag', v, sha, flush=True)


def main():
    names = set(PROJECTS) | {'rea', 'brag'}
    codex = catalog('.agents/plugins/marketplace.json', names)
    claude = catalog('.claude-plugin/marketplace.json', names)
    copilot = catalog('.github/plugin/marketplace.json', names - {'rea'})
    readme = Path('README.md').read_text(encoding='utf8')
    for name in names:
        description = claude[name]['description'].strip()
        assert description and description in readme, name
        if name == 'brag':
            assert 'raw.githubusercontent.com/latent-spaces/brag/' in readme
            check_brag(codex[name], claude[name], copilot[name])
            continue
        icon = f'assets/{name}.svg'
        assert icon in readme and Path(icon).is_file(), name
    assert codex['rea']['source'] == claude['rea']['source']
    sources = {}
    for name, slug in PROJECTS.items():
        repo = 'Tapuz97/' + slug
        url = f'https://github.com/{repo}.git'
        subdir = 'plugins/marketplace-automation' if name == 'marketplace-automation' else ''
        extra = {'path': subdir} if subdir else {}
        github = dict(source='github', repo=repo, ref='main', **extra)
        assert codex[name]['source'] == dict(source='local', path='./plugins/' + name)
        assert claude[name]['source'] == (dict(source='git-subdir', url=url, ref='main', **extra) if subdir else github)
        assert copilot[name]['source'] == github and copilot[name]['description'] == claude[name]['description']
        meta = api(repo)
        assert not meta['private'] and not meta['archived'] and meta['owner']['id'] == 103029727
        assert meta['default_branch'] == 'main'
        sha = api(repo + '/commits/main')['sha']
        root = repo + '/contents/' + (subdir + '/' if subdir else '')
        files = ('plugin.json', '.codex-plugin/plugin.json', '.claude-plugin/plugin.json',
                 '.cursor-plugin/plugin.json', 'gemini-extension.json')
        manifests = [api(root + f + '?ref=' + sha) for f in files]
        v = manifests[0]['version']
        version(v)
        assert all(m['name'] == name and m['version'] == v for m in manifests), (name, sha)
        sources[name] = (repo, sha, subdir, v)
        print(name, v, sha, flush=True)
    v = check_rea(codex['rea']['source'])
    distribute(sources, '--refresh' in sys.argv)
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            print('version=' + v, file=out)


if __name__ == '__main__':
    main()
