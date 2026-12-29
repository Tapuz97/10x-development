"""Optional manual Android handoff. This file is never imported by the MCP server."""
import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from contextlib import closing
from pathlib import Path

if __package__:
    from .main import home, local_path
else:
    from main import home, local_path

APPS = {
    'youtube': 'com.google.android.youtube',
    'tiktok': 'com.zhiliaoapp.musically',
    'facebook': 'com.facebook.katana',
    'instagram': 'com.instagram.android',
    'linkedin': 'com.linkedin.android',
    'x': 'com.twitter.android',
}
SERIAL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
MAX_BYTES = 2 * 1024**3
REMOTE = '/sdcard/Movies/SocialMedia'


def adb(*args, timeout=20):
    result = subprocess.run(['adb', *args], shell=False, timeout=timeout,
                            stdin=subprocess.DEVNULL, capture_output=True, check=True)
    return result.stdout


def devices(run):
    for line in run('devices', '-l').decode(errors='replace').splitlines():
        fields = line.split()
        if line.startswith(('List of devices', '*')) or len(fields) < 2:
            continue
        if SERIAL.fullmatch(fields[0]):
            yield dict(serial=fields[0], state=fields[1])


def approved_snapshot(post_id, snapshot):
    if not re.fullmatch(r'[0-9a-f]{32}', post_id):
        raise ValueError('Invalid post ID')
    database = home() / 'queue.sqlite3'
    with closing(sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)) as db:
        row = db.execute("SELECT media_path,media_sha256 FROM posts WHERE post_id=? AND status='approved'",
                         (post_id,)).fetchone()
    if not row:
        raise ValueError('Select a locally approved post')
    source = local_path(row[0])
    if source.suffix.lower() != '.mp4' or not source.is_file() or not 0 < source.stat().st_size <= MAX_BYTES:
        raise ValueError('An approved MP4 up to 2 GiB is required')
    # Freeze the bytes so a later change to the original cannot alter the transfer.
    digest = hashlib.sha256()
    with source.open('rb') as src, snapshot.open('xb') as dest:
        header = src.read(12)
        if len(header) != 12 or header[4:8] != b'ftyp':
            raise ValueError('Missing MP4 file type header')
        src.seek(0)
        while chunk := src.read(1024*1024):
            if dest.tell()+len(chunk) > MAX_BYTES:
                raise ValueError('File exceeds 2 GiB')
            digest.update(chunk)
            dest.write(chunk)
    if digest.hexdigest() != row[1]:
        raise ValueError('Media changed after approval')
    return row[1]


def execute(opts, run=adb):
    if not opts.enable_devices:
        raise ValueError('Device access is disabled. Explicit --enable-devices is required each time.')
    if opts.action == 'list':
        return dict(devices=list(devices(run)))
    if not SERIAL.fullmatch(opts.serial):
        raise ValueError('An explicit device serial is required')
    if opts.action == 'screenshot' and not opts.allow_screenshot:
        raise ValueError('An explicit --allow-screenshot is required')
    if opts.action == 'open' and opts.platform not in APPS:
        raise ValueError('Unsupported platform')

    def selected():
        matching = [d['state'] for d in devices(run) if d['serial'] == opts.serial]
        if matching != ['device']:
            raise ValueError('Selected device is unavailable or unauthorized')

    def command(*args, timeout=20):
        return run('-s', opts.serial, *args, timeout=timeout)

    if opts.action == 'stage':
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder)/'approved.mp4'
            digest = approved_snapshot(opts.post_id, snapshot)
            selected()
            remote = f'{REMOTE}/{uuid.uuid4().hex}.mp4'
            command('shell', 'mkdir', '-p', REMOTE)
            command('push', str(snapshot), remote, timeout=300)
            received = command('shell','sha256sum',remote, timeout=180).split()
            if not received or received[0] != digest.encode():
                raise ValueError('Transfer not verified. Check the destination on the device before proceeding.')
            return dict(staged=True, published=False, remote_path=remote, sha256=digest)

    selected()
    if opts.action == 'open':
        package = APPS[opts.platform]
        if not command('shell','pm','path',package).strip().startswith(b'package:'):
            raise ValueError('Selected app is not installed')
        output = command('shell','monkey','-p',package,'-c','android.intent.category.LAUNCHER','1')
        if b'Events injected: 1' not in output:
            raise ValueError('Launcher request was not confirmed')
        return dict(launch_requested=True, platform=opts.platform, published=False)
    if opts.action == 'screenshot':
        png = command('exec-out','screencap','-p')
        if not png.startswith(b'\x89PNG\r\n\x1a\n') or len(png) > 32*1024*1024:
            raise ValueError('Expected a PNG screenshot under 32 MiB')
        folder = home()/'screenshots'
        if folder.is_symlink() or folder.resolve().parent != home():
            raise ValueError('Use a local screenshots directory')
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = folder/(uuid.uuid4().hex+'.png')
        with path.open('xb') as target:
            target.write(png)
        return dict(screenshot_path=str(path), published=False)
    raise ValueError('Unknown operation')


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--enable-devices', action='store_true')
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('list')
    for name in ['stage','open','screenshot']:
        p = commands.add_parser(name, allow_abbrev=False)
        p.add_argument('--serial', required=True)
        if name == 'stage':
            p.add_argument('--post-id', required=True)
        elif name == 'open':
            p.add_argument('--platform', required=True, choices=sorted(APPS))
        else:
            p.add_argument('--allow-screenshot', action='store_true')
    return parser.parse_args(argv)


if __name__ == '__main__':
    try:
        print(json.dumps(execute(parse())))
    except ValueError as exc:
        sys.exit(str(exc))
    except (sqlite3.Error, OSError, subprocess.SubprocessError):
        sys.exit('Local file, queue, or ADB operation failed. No publication was requested.')
