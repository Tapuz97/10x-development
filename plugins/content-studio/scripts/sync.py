"""Sync a reviewed subset of iArt skills as data. No upstream code runs here."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import urllib.request

REPO = 'iart-ai/motion-skills'
LICENSE = 'a61b911146037f2ef312f67e9b45de6c99b7f870'
SKILLS = ('animated-infographic', 'animation-principles', 'chart-animation',
          'lower-thirds', 'motion-art-direction')
MANIFESTS = ('plugin.json', '.claude-plugin/plugin.json', '.codex-plugin/plugin.json',
             '.cursor-plugin/plugin.json', 'gemini-extension.json')
LOCK = Path('upstream.json')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def save(path, obj):
    Path(path).write_bytes((json.dumps(obj, indent=2, sort_keys=True)+'\n').encode())


def api(path):
    return json.loads(subprocess.check_output(
        ['gh','api',f'repos/{REPO}'+path], timeout=45))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git_id(content):
    return hashlib.sha1(b'blob %d\0'%len(content)+content).hexdigest()


def main():
    info = api('')
    require((info['id'], info['owner']['id'], info['full_name']) ==
            (1276940779,113883324,REPO), 'Unexpected upstream repository')
    revision = api('/commits/master')['sha']
    old = read(LOCK) if LOCK.exists() else {}
    if old.get('commit') == revision:
        print('Already current')
        return
    tree = api('/git/trees/'+revision+'?recursive=1')
    require(not tree['truncated'], 'Incomplete tree')
    ids = {}
    for item in tree['tree']:
        path = item['path']
        if item['type'] == 'tree':
            continue
        if path == 'LICENSE':
            path = 'licenses/iart-ai.txt'
        elif not path.startswith(tuple(f'skills/{k}/' for k in SKILLS)):
            continue
        elif path.endswith('/README.md') and item.get('size') == 0:
            continue
        require(all(re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9._-]*', part)
                    for part in path.split('/')), path)
        require(item['mode'] in ('100644','100755') and item['size'] < 500000, path)
        require(Path(path).suffix in ('.md','.txt','.mjs','.sh','.html'), path)
        ids[path] = item['sha']
    require(ids['licenses/iart-ai.txt'] == LICENSE, 'Review iArt licensing before updating')
    require(all('skills/'+name+'/SKILL.md' in ids for name in SKILLS), 'Missing skill')
    require(len(ids) <= 80, 'Review expanded file set')
    if old:
        require(ids.keys()==old['files'].keys(), 'Review file additions or removals')
        for path, oid in ids.items():
            if not path.endswith('.md'):
                require(old['files'][path]==oid, 'Review new helper or template: '+path)
        if old['files'] == ids:
            print('No selected skill changes')
            return

    def fetch(path):
        upstream = 'LICENSE' if path == 'licenses/iart-ai.txt' else path
        url = f'https://raw.githubusercontent.com/{REPO}/{revision}/{upstream}'
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read()
        require(git_id(data) == ids[path], 'Unexpected bytes for '+path)
        return data

    with ThreadPoolExecutor(6) as pool:
        files = dict(zip(ids, pool.map(fetch, ids)))
    for name, content in files.items():
        path = Path(name)
        require(not path.is_symlink() and path.resolve().is_relative_to(Path.cwd()), name)
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(content)
        if path.suffix == '.sh':
            path.chmod(0o755)
    if old:
        major, minor, patch = map(int,read('plugin.json')['version'].split('.'))
        for path in MANIFESTS:
            data = read(path)
            data['version'] = f'{major}.{minor}.{patch+1}'
            save(path, data)
    save(LOCK, dict(repository=REPO, commit=revision, files=ids))
    print('Synchronized',len(files),'files at',revision)


if __name__ == '__main__':
    main()
