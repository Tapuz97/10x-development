"""Validate WebDesign and its pinned sources offline."""
import hashlib
import ast
import re
import subprocess
from pathlib import Path
import yaml
from sync import LOCK, SOURCES, PACKAGES, read, version

lock = read(LOCK)
assert set(lock['skills'])==set(SOURCES) and set(lock['npm'])==set(PACKAGES)
for name, record in lock['skills'].items():
    assert record['repository']==SOURCES[name][0]
    assert re.fullmatch('[a-f0-9]{40}',record['commit'])
for name, record in lock['npm'].items():
    assert (record['repository'],record['license'])==PACKAGES[name]
    version(record['version'])

name='webdesign'
plugin=Path('.')
expected={'motionsites-web-builder','walk-in','cinematic-scroll-websites','unslop'}
servers={'shadcn':'shadcn','shadcnspace':'shadcnspace-mcp'}
manifest=read(plugin/'plugin.json')
legacy=read(plugin/'.codex-plugin/plugin.json')
assert manifest['name']==name
version(manifest['version'])
for field in ('name','version','description','author'):
    assert manifest[field]==legacy[field],field
assert manifest['extensions']['com.openai']['interface']==legacy['interface']
assert len(legacy['interface']['shortDescription'])<=30
mcp=read(plugin/legacy['mcpServers'])['mcpServers']
assert mcp.keys()==servers.keys()
for server,pkg in servers.items():
    cmd=mcp[server]
    args=['-y',pkg+'@'+lock['npm'][pkg]['version']] + (['mcp'] if server=='shadcn' else [])
    assert cmd==dict(command='npx',type='stdio',args=args)
skills=plugin/legacy['skills']
assert {d.name for d in skills.iterdir() if d.is_dir()}==expected
for key in expected:
    folder=skills/key
    start,header,body=(folder/'SKILL.md').read_text(encoding='utf8').split('---',2)
    data=yaml.safe_load(header)
    assert not start and data['name']==key and body.strip()
    assert isinstance(data['description'],str) and data['description'].strip()
    license_path=folder/'LICENSE'
    license_bytes=license_path.read_bytes().replace(b'\r\n',b'\n')
    assert len(license_bytes)>100
    blob=b'blob %d\0' % len(license_bytes) + license_bytes
    assert hashlib.sha1(blob).hexdigest()==lock['skills'][key]['license'], key
    for agent in folder.glob('agents/*.yaml'):
        assert yaml.safe_load(agent.read_text(encoding='utf8'))['interface']
    for file in folder.rglob('*'):
        assert not file.is_symlink()
        if file.suffix=='.py':
            ast.parse(file.read_text(encoding='utf8'))
        if file.suffix in ('.js','.mjs'):
            subprocess.run(['node','--check',str(file)], check=True)
print(name,manifest['version'],'passed')

builder=Path('skills/motionsites-web-builder')
assert lock['skills'][builder.name]['commit'] in (builder/'SKILL.md').read_text(encoding='utf8')
assert all(not (builder/part).exists() for part in ['examples','media'])

from hosts import verify
verify()
