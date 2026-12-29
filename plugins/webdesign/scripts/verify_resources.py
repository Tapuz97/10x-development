"""Verify the exact npm artifacts referenced by the proposed upstream lock."""
import base64
import hashlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from sync import LOCK, read, require


def verify_package(item):
    name, entry = item
    filename = name.split('/')[-1] + '-' + entry['version'] + '.tgz'
    url = f'https://registry.npmjs.org/{name}/-/{filename}'
    with urllib.request.urlopen(url, timeout=45) as response:
        require(response.url == url, 'Unexpected archive redirect')
        digest = hashlib.file_digest(response, 'sha512')
    actual = 'sha512-' + base64.b64encode(digest.digest()).decode()
    require(actual == entry['integrity'], f'Archive hash mismatch for {name}')
    print('Verified', name, entry['version'])


lock = read(LOCK)
with ThreadPoolExecutor(2) as pool:
    list(pool.map(verify_package, lock['npm'].items()))

import re
from pathlib import Path

revision = lock['skills']['motionsites-web-builder']['commit']
root = ('https://raw.githubusercontent.com/Motionsites-AI/claude-skill/'
        + revision + '/plugins/motionsites-web-builder/skills/motionsites-web-builder/')
script = Path('skills/cinematic-scroll-websites/assets/scrub.js').read_text()
cdn = re.search(r"https://unpkg\.com/mp4box@[0-9.]+/dist/mp4box\.all\.min\.js", script)
require(cdn, 'Review the new scroll player dependency')
for url in [root + 'examples/INDEX.md', root + 'media/MEDIA.md', root + 'media/sheet-1.jpg', cdn.group()]:
    with urllib.request.urlopen(url, timeout=30) as response:
        sample = response.read(128)
        require(len(sample) == 128 and b'<html' not in sample.lower(), url)
        if url.endswith('.jpg'):
            require(sample.startswith(b'\xff\xd8'), url)
    print('Available', url)
