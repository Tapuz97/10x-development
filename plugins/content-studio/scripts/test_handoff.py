"""Test the draft contract with disposable fixtures and the real FFmpeg tools."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

helper = Path('skills/cinematic-product-video/scripts/handoff.py').resolve()
with tempfile.TemporaryDirectory() as tmp:
    for suffix in ('.png','.mp4'):
        asset = Path(tmp)/('sample file'+suffix)
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i',
                        'color=c=black:s=160x90:r=10:d=1', '-frames:v',
                        '1' if suffix=='.png' else '10', str(asset)],check=True)
        cmd = [sys.executable,str(helper),str(asset),'--title','מבחן','--caption','Preview']
        subprocess.run(cmd,check=True,capture_output=True)
        output = asset.with_name(asset.name+'.handoff.json')
        original = output.read_bytes()
        draft = json.loads(original)
        assert draft['path'] == asset.name and draft['title'] == 'מבחן'
        assert draft['sha256'] == hashlib.sha256(asset.read_bytes()).hexdigest()
        assert draft['status'] == 'draft' and draft['target'] == 'social-media-automation'
        assert draft['media']['width'] == 160 and draft['media']['height'] == 90
        if suffix == '.mp4':
            assert draft['media']['duration_seconds'] == 1
        assert subprocess.run(cmd, capture_output=True).returncode != 0
        assert output.read_bytes() == original
    broken = Path(tmp)/'broken.mp4'
    broken.write_bytes(b'invalid media')
    assert subprocess.run([sys.executable,str(helper),str(broken)],capture_output=True).returncode != 0
    assert not (Path(tmp)/'broken.mp4.handoff.json').exists()
print('Video, thumbnail, Unicode, overwrite protection and invalid media passed')
