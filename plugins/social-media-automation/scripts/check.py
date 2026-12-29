"""Validate adapters, discovery and sample analytics without any credentials or live posts."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml
from hosts import NAME, build
import sync_tzdata

sync_tzdata.check()

root = Path.cwd()
version = json.loads(Path('plugin.json').read_bytes())['version']
files = build(version)
for path, expected in files.items():
    assert json.loads(Path(path).read_bytes()) == expected, path
skills = Path('skills')
assert {d.name for d in skills.iterdir()} == {'social-calendar','social-delivery','social-performance','yt-title','yt-hook','yt-seo'}
for folder in skills.iterdir():
    start, header, body = (folder/'SKILL.md').read_text(encoding='utf8').split('---', 2)
    meta = yaml.safe_load(header)
    assert not start and meta['name'] == folder.name and meta['description'].strip() and body.strip()
    if folder.name.startswith('yt-'):
        assert (folder/'LICENSE').is_file() and '~/.claude' not in body
    for f in folder.rglob('*'):
        assert not f.is_symlink()
        if f.suffix=='.py':
            ast.parse(f.read_text(encoding='utf8'))
targets = [
    ('mcp.json', 'PLUGIN_ROOT'),
    ('.claude-plugin/plugin.json', 'CLAUDE_PLUGIN_ROOT'),
    ('.cursor-plugin/plugin.json', 'CURSOR_PLUGIN_ROOT'),
    ('gemini-extension.json', 'extensionPath'),
]
assert files['.codex-plugin/plugin.json']['mcpServers']=='./mcp.json'
requests = [('initialize',{'protocolVersion':'2025-06-18'}), ('tools/list',{}),
            ('tools/call',dict(name='analyze_performance',arguments={'csv_path':str(root/'examples/performance.csv')}))]
messages = ''.join(json.dumps(dict(jsonrpc='2.0',id=i,method=m,params=p))+'\n'
                   for i,(m,p) in enumerate(requests,1))
for file, var in targets:
    server = files[file]['mcpServers'][NAME]
    assert server['command']=='python3'
    args = [a.replace('${'+var+'}',str(root)) for a in server['args']]
    with tempfile.TemporaryDirectory() as cwd:
        proc = subprocess.run([sys.executable,*args],input=messages,text=True,capture_output=True,
                              cwd=cwd,env=dict(os.environ,SOCIAL_MEDIA_HOME=cwd),timeout=20,check=True)
    init, tools, result=[json.loads(line)['result'] for line in proc.stdout.splitlines()]
    assert init['serverInfo']['version']==version
    assert len(tools['tools'])==11
    assert result['structuredContent']['by_platform']['instagram']['engagement_percent']==3.75
    print(file, '11 tools, analytics OK')
