"""Refresh curated sources as data. Never import or run upstream code here."""
import base64
import hashlib
import json
import re
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LOCK = Path('upstream.json')
SOURCES = {
    'motionsites-web-builder': ('Motionsites-AI/claude-skill', 1434017230, 348156401),
    'walk-in': ('Motionsites-AI/walk-in-skill', 1505143237, 348156401),
    'cinematic-scroll-websites': ('Motionsites-AI/cinematic-scroll', 1510956759, 348156401),
    'unslop': ('heydamir/unslop', 1438623288, 97800728),
}
PACKAGES = {
    'shadcn': ('shadcn-ui/ui', 'MIT'),
    'shadcnspace-mcp': ('shadcnspace/shadcnspace-mcp', 'MIT'),
}

def read(f):
    return json.loads(f.read_text(encoding='utf8'))

def save(f, obj):
    f.write_text(json.dumps(obj, indent=2) + '\n', encoding='utf8')

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def api(repo, path):
    return json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/{path}'.rstrip('/')], timeout=60))

def version(v):
    require(re.fullmatch(r'\d+\.\d+\.\d+', v), v)
    return tuple(map(int, v.split('.')))

def npm(name, requested, old):
    repo, license_id = PACKAGES[name]
    url = 'https://registry.npmjs.org/' + name.replace('/', '%2F') + '/' + requested
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)
    v = data['version']
    require(data['name'] == name and data['license'] == license_id, name)
    require(data['repository']['url'] == f'git+https://github.com/{repo}.git', repo)
    require(requested in ('latest', v) and version(v) >= version(old.get('version','0.0.0')), name)
    integrity = data['dist']['integrity']
    require(re.fullmatch(r'sha512-[a-zA-Z0-9+/]{86}==', integrity), name)
    if old.get('version') == v:
        require(old['integrity'] == integrity, name)
    return dict(version=v, repository=repo, license=license_id, integrity=integrity)

def blob(repo, sha):
    data = base64.b64decode(api(repo, 'git/blobs/' + sha)['content'])
    require(hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() == sha, sha)
    return data

def source(name, previous):
    repo, repo_id, owner = SOURCES[name]
    info = api(repo, '')
    require((info['id'],info['owner']['id'],info['full_name']) == (repo_id,owner,repo), repo)
    rev = api(repo, 'commits/main')['sha']
    if previous.get('commit') == rev:
        return previous, None
    tree = api(repo, 'git/trees/' + rev + '?recursive=1')
    require(not tree['truncated'], repo)
    entries = {e['path']:e for e in tree['tree']}
    record = dict(repository=repo, commit=rev)
    prefix = 'skills/unslop/' if name=='unslop' else f'plugins/{name}/skills/{name}/'
    licenses = {'LICENSE':'LICENSE'}
    record['license'] = entries['LICENSE']['sha']
    if previous:
        require(previous['license']==record['license'], 'Review changed license: '+repo)
    files = dict(licenses)
    for path,e in entries.items():
        if not path.startswith(prefix) or e['type']=='tree':
            continue
        rel = path[len(prefix):]
        if name=='motionsites-web-builder' and rel.split('/')[0].lower() in ('media','examples'):
            continue
        require(all(re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]*',part) for part in rel.split('/')), rel)
        require(e['mode'] in ('100644','100755') and e['size']<5000000, rel)
        require(rel in licenses or Path(rel).suffix in ('.md','.js','.mjs','.py','.yaml','.webp','.sh','.svg','.png'),rel)
        files[rel] = path
    require('SKILL.md' in files and len(files)<200,repo)
    ids = {r:entries[p]['sha'] for r,p in files.items()}
    record['tree'] = hashlib.sha256(json.dumps(ids,sort_keys=True).encode()).hexdigest()
    if previous.get('tree') == record['tree'] and name!='motionsites-web-builder':
        return previous,None
    with ThreadPoolExecutor(5) as pool:
        data = dict(zip(ids,pool.map(lambda sha:blob(repo,sha),ids.values())))
    return record,data

def adapt(name, files, rev):
    def replace(path, before, after):
        text = files[path].decode()
        require(before in text, 'Review upstream change in '+path)
        files[path] = text.replace(before,after).encode()
    if name=='walk-in':
        text = files['SKILL.md'].decode().splitlines()
        if text[2].startswith('description: Build'):
            text[2] = 'description: '+json.dumps(text[2][13:].strip())
            files['SKILL.md'] = ('\n'.join(text)+'\n').encode()
    if name=='motionsites-web-builder':
        note = Path('scripts/web-builder-note.md').read_text(encoding='utf8').format(revision=rev)
        replace('SKILL.md','## Workflow',note+'\n## Workflow')

def main():
    old = read(LOCK)
    with ThreadPoolExecutor(3) as pool:
        updates = dict(zip(SOURCES,pool.map(lambda k:source(k,old['skills'][k]),SOURCES)))
    records = {k:v[0] for k,v in updates.items()}
    packages = {k:npm(k, 'latest',old['npm'].get(k,{})) for k in PACKAGES}
    if old == dict(skills=records,npm=packages):
        print('Already current')
        return
    for key,(record,files) in updates.items():
        if files is None:
            continue
        adapt(key,files,record['commit'])
        dest=Path('skills')/key
        for path in dest.rglob('*'):
            if path.is_file() and path.relative_to(dest).as_posix() not in files:
                require(subprocess.run(['git','ls-files','--error-unmatch',str(path)],capture_output=True).returncode==0,path)
                path.unlink()
        for rel,content in files.items():
            path=dest/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(content)

    mcp=read(Path('mcp.json'))
    for server in mcp['mcpServers'].values():
        args=server['args']
        pkg=args[1].rsplit('@',1)[0]
        args[1]=pkg+'@'+packages[pkg]['version']
    save(Path('mcp.json'),mcp)
    for f in [Path('plugin.json'),Path('.codex-plugin/plugin.json')]:
        data=read(f)
        major,minor,patch=version(data['version'])
        data['version']=f'{major}.{minor}.{patch+1}'
        save(f,data)
    from hosts import verify
    verify(write=True)
    save(LOCK,dict(skills=records,npm=packages))
    print('Updated WebDesign',data['version'])

if __name__=='__main__':
    main()
