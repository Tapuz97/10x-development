"""Create a draft sidecar for one finished local video or cover."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess


def inspect(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected a regular media file')
    if path.suffix.lower() not in {'.mp4', '.mov', '.webm', '.jpg', '.jpeg', '.png', '.webp'}:
        raise ValueError('Unsupported delivery format')
    before = path.stat()
    command = ['ffprobe', '-v', 'error', '-protocol_whitelist', 'file',
               '-select_streams', 'V:0', '-show_entries',
               'stream=width,height,codec_name:format=duration', '-of', 'json', str(path.absolute())]
    probe = json.loads(subprocess.check_output(command, timeout=45))
    if not probe.get('streams'):
        raise ValueError('No video or image stream found')
    stream = probe['streams'][0]
    media = dict(width=stream['width'], height=stream['height'], codec=stream['codec_name'])
    if min(media['width'], media['height']) < 1:
        raise ValueError('No valid frame dimensions')
    if path.suffix.lower() in {'.mp4', '.mov', '.webm'}:
        duration = float(probe.get('format', {}).get('duration', 0))
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError('No valid video duration')
        media['duration_seconds'] = duration
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    after = path.stat()
    if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
        raise ValueError('Asset changed while reading')
    return dict(path=path.name, sha256=digest.hexdigest(), media=media,
                target='social-media-automation', status='draft')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('asset', type=Path)
    for field in ('title', 'caption', 'brief'):
        parser.add_argument('--'+field)
    options = vars(parser.parse_args())
    path = options.pop('asset')
    try:
        draft = inspect(path)
        draft.update({key: value for key, value in options.items() if value is not None})
        output = path.with_name(path.name+'.handoff.json')
        with output.open('x', encoding='utf8') as handle:
            json.dump(draft, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(output)


if __name__ == '__main__':
    main()
