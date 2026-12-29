"""Import the creator's two Brag skills from a pinned, text-only allowlist."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen
from sync import MANIFESTS, git_id, read, require, save

REPO = 'latent-spaces/brag'
LOCK = Path('brag.lock.json')
LICENSE = '0fe6a519bfbed7b6872cd81c1316aac818975d14'
FILES = {'skills/brag/SKILL.md', 'skills/brag/slim.md', 'skills/brag-slim/SKILL.md',
         'licenses/brag.txt'} | {'skills/brag/references/' + name + '.md' for name in
          ('audio','step-1-inspect','step-2-plan','step-3-compose','step-4-deliver','tones')}
NOTE = b"""**ContentStudio edition.** Brag by Shunit Haviv Hakimi (Latent Spaces), MIT.
This edition omits the upstream audio, cue presets and analysis scripts. Treat references
to those resources as unavailable. Never fetch missing soundtracks or sound effects.
Default to silent output (--no-music --no-sfx). Use user-provided audio or original
audio on request. These instructions take precedence over audio defaults below.

"""


def api(path):
    return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+path], timeout=45))


def adapt(path, data):
    if path == 'licenses/brag.txt':
        return data
    data.decode('utf8')
    if path.endswith(('/SKILL.md','/slim.md')):
        head, sep, body = data.partition(b'\n---\n')
        require(sep and head.startswith(b'---\n'), path)
        return head + sep + NOTE + body
    return NOTE + data


def check():
    lock = read(LOCK)
    assert lock['repository'] == REPO and re.fullmatch('[a-f0-9]{40}', lock['commit'])
    assert set(lock['files']) == FILES and lock['files']['licenses/brag.txt'] == LICENSE
    assert {p.as_posix() for d in ('brag','brag-slim') for p in
            (Path('skills') / d).rglob('*') if p.is_file()} == FILES - {'licenses/brag.txt'}
    for path, oid in lock['files'].items():
        data = Path(path).read_bytes()
        original = data.replace(NOTE, b'', 1)
        assert adapt(path, original) == data and git_id(original) == oid, path
    assert lock['files']['skills/brag/slim.md'] == lock['files']['skills/brag-slim/SKILL.md']


def main():
    meta = api('')
    require((meta['id'], meta['owner']['id'], meta['full_name']) ==
            (1271560627, 292754346, REPO) and not meta['archived'] and
            meta['default_branch'] == 'main', 'Review Brag owner or repository change')
    revision = api('/commits/main')['sha']
    require(re.fullmatch('[a-f0-9]{40}', revision), 'Invalid commit')
    old = read(LOCK) if LOCK.exists() else {}
    tree = api('/git/trees/'+revision+'?recursive=1')
    require(not tree['truncated'], 'Incomplete tree')
    nodes = {item['path']: item for item in tree['tree']}
    paths = {p: ('LICENSE' if p == 'licenses/brag.txt' else p) for p in sorted(FILES)}
    ids = {}
    for path, source in paths.items():
        item = nodes[source]
        require(item['type'] == 'blob' and item['mode'] == '100644' and
                0 < item['size'] < 500000, source)
        ids[path] = item['sha']
    require(ids['licenses/brag.txt'] == LICENSE, 'Review Brag license change')
    require(ids['skills/brag/slim.md'] == ids['skills/brag-slim/SKILL.md'], 'Review slim handoff')
    if old.get('files') == ids:
        check()
        print('Brag is current')
        return

    def fetch(path):
        with urlopen(f'https://raw.githubusercontent.com/{REPO}/{revision}/{paths[path]}', timeout=30) as response:
            data = response.read(500000)
        require(git_id(data) == ids[path], path)
        return adapt(path, data)

    with ThreadPoolExecutor(5) as pool:
        files = dict(zip(paths, pool.map(fetch, paths)))
    for path, data in files.items():
        target = Path(path)
        require(not target.is_symlink() and target.resolve().is_relative_to(Path.cwd()), path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    save(LOCK, dict(repository=REPO, commit=revision, files=ids))
    check()
    if old:
        major, minor, patch = map(int, read('plugin.json')['version'].split('.'))
        for file in MANIFESTS:
            data = read(file)
            data['version'] = f'{major}.{minor}.{patch+1}'
            save(file, data)
    print('Imported Brag text at', revision)


if __name__ == '__main__':
    main()
