"""Validate metadata, source provenance and portable skill layout."""
import ast
import sync_brag
from pathlib import Path
import re
import subprocess
import yaml
from sync import MANIFESTS, REPO, SKILLS, LICENSE, LOCK, read, git_id

sync_brag.check()
base = read('plugin.json')
assert base['name'] == 'content-studio'
assert re.fullmatch(r'\d+\.\d+\.\d+', base['version'])
for file in MANIFESTS:
    data = read(file)
    assert all(data[key] == base[key] for key in ('name','version','description')), file
    assert 'mcpServers' not in data
ui = base['extensions']['com.openai']['interface']
assert ui == read('.codex-plugin/plugin.json')['interface']
assert len(ui['shortDescription']) <= 30
assert ui['displayName'] == read('.cursor-plugin/plugin.json')['displayName'] == 'ContentStudio'
lock = read(LOCK)
assert lock['repository'] == REPO
assert re.fullmatch('[a-f0-9]{40}',lock['commit'])
assert lock['files']['licenses/iart-ai.txt'] == LICENSE
assert {path.name for path in Path('skills').iterdir()} == set(SKILLS) | {
    'cinematic-product-video','product-thumbnail','highlight-review','brag','brag-slim'}
for skill in Path('skills').iterdir():
    start, header, body = (skill/'SKILL.md').read_text(encoding='utf8').split('---',2)
    meta = yaml.safe_load(header)
    assert not start and meta['name'] == skill.name and body.strip()
    assert isinstance(meta['description'], str) and 0 < len(meta['description']) <= 1024
    for file in skill.rglob('*'):
        assert not file.is_symlink()
        if file.is_file() and skill.name in SKILLS:
            assert file.as_posix() in lock['files'], file
        if file.suffix == '.mjs':
            subprocess.run(['node', '--check', str(file)], check=True)
        if file.suffix == '.py':
            ast.parse(file.read_text(encoding='utf8'))
for name, oid in lock['files'].items():
    assert git_id(Path(name).read_bytes()) == oid, name
print('ContentStudio',base['version'],'passed all ten skill checks')
