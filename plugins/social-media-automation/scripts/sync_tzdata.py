"""Build an offline, data-only archive from the official Python tzdata wheel."""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen
from zipfile import ZipFile, ZipInfo
from zoneinfo import ZoneInfo

VENDOR = Path(__file__).resolve().parents[1] / 'vendor'
LOCK = VENDOR / 'tzdata.json'
ARCHIVE = VENDOR / 'tzdata.zip'


def fetch(url, limit=2_000_000):
    with urlopen(url, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Unexpected response size')
    return data


def api(path):
    return json.loads(subprocess.check_output(['gh','api','repos/python/tzdata'+path],timeout=30))


def version(value):
    assert re.fullmatch(r'\d{4}\.\d+', value), value
    return tuple(map(int, value.split('.')))


def check():
    record = json.loads(LOCK.read_bytes())
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == record['archive_sha256']
    with ZipFile(ARCHIVE) as z:
        assert len(z.namelist()) == record['zones'] >= 500
        for zone in z.namelist():
            assert re.fullmatch(r'[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*', zone)
            ZoneInfo.from_file(io.BytesIO(z.read(zone)), key=zone)
    for filename, digest in record['licenses'].items():
        assert hashlib.sha256((VENDOR / filename).read_bytes()).hexdigest() == digest
    print('Verified tzdata', record['version'], record['zones'], 'zones')


def main():
    repo = api('')
    assert (repo['id'], repo['owner']['id']) == (242158882, 1525981) and not repo['archived']
    index = json.loads(fetch('https://pypi.org/pypi/tzdata/json'))
    info = index['info']
    v = info['version']
    version(v)
    assert info['name'] == 'tzdata' and info['project_urls']['Source'] == 'https://github.com/python/tzdata'
    assert (info.get('license_expression') or info['license']) == 'Apache-2.0'
    assert api('/git/ref/tags/' + v)['ref'] == 'refs/tags/' + v
    wheel, = [u for u in index['urls'] if u['packagetype'] == 'bdist_wheel' and not u['yanked']]
    assert wheel['filename'] == f'tzdata-{v}-py2.py3-none-any.whl'
    url = wheel['url']
    assert url.startswith('https://files.pythonhosted.org/packages/') and url.endswith('/' + wheel['filename'])
    digest = wheel['digests']['sha256']
    if LOCK.exists():
        check()
        old = json.loads(LOCK.read_bytes())
        assert version(v) >= version(old['version'])
        if old['version'] == v:
            assert old['wheel_sha256'] == digest
            return
    data = fetch(url)
    assert hashlib.sha256(data).hexdigest() == digest
    output = io.BytesIO()
    with ZipFile(io.BytesIO(data)) as wheel_file, ZipFile(output, 'w') as out:
        assert sum(f.file_size for f in wheel_file.infolist()) < 5_000_000
        assert len(set(wheel_file.namelist())) == len(wheel_file.namelist())
        zones = wheel_file.read('tzdata/zones').decode('ascii').splitlines()
        assert 500 <= len(zones) == len(set(zones)) < 1000
        for zone in sorted(zones):
            raw = wheel_file.read('tzdata/zoneinfo/' + zone)
            assert raw.startswith(b'TZif')
            entry = ZipInfo(zone)
            entry.create_system = 3
            out.writestr(entry, raw)
        base = f'tzdata-{v}.dist-info/licenses/'
        licenses = {name: wheel_file.read(base + path) for name, path in (
            ('tzdata-LICENSE.txt', 'LICENSE'), ('Apache-2.0.txt', 'licenses/LICENSE_APACHE'))}
    for name, content in licenses.items():
        (VENDOR / name).write_bytes(content)
    ARCHIVE.write_bytes(output.getvalue())
    record = dict(package='tzdata', version=v, source=url, wheel_sha256=digest, zones=len(zones),
                  archive_sha256=hashlib.sha256(output.getvalue()).hexdigest(),
                  licenses={k: hashlib.sha256(v).hexdigest() for k,v in licenses.items()})
    LOCK.write_bytes((json.dumps(record, indent=2) + '\n').encode())
    check()


if __name__ == '__main__':
    main()
