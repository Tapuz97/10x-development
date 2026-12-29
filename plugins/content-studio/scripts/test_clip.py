"""Exercise the CLI using short synthetic local footage."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

clip = Path('skills/highlight-review/scripts/clip.py').resolve()
handoff = Path('skills/cinematic-product-video/scripts/handoff.py').resolve()


def run(*args):
    return json.loads(subprocess.check_output([sys.executable,clip,*args]))


with TemporaryDirectory() as folder:
    root = Path(folder)
    video = root/'sample video.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=red:s=320x180:r=24:d=2',
                    '-f','lavfi','-i','anullsrc=r=48000:cl=stereo:d=2','-c:v','libx264',
                    '-c:a','aac',video],check=True)
    assert run('probe',video)['seconds']==2
    for mode in ('fit','crop'):
        target = root/(mode+'.mp4')
        args = ['export',video,target,'--mode',mode,'--start','0.25','--duration','0.5']
        if mode=='crop':
            args.append('--mute')
        data = run(*args)
        assert data['seconds']==0.5 and bool(data['audio'])==(mode=='fit')
        assert run('qa',target)['video']['width']==1080
        pixels = subprocess.check_output(['ffmpeg','-v','error','-i',target,'-frames:v','1',
            '-vf','scale=8:12','-pix_fmt','rgb24','-f','rawvideo','-'])
        assert (pixels[0]<30)==(mode=='fit') and pixels[144]>190
        assert subprocess.run([sys.executable,clip,*args],capture_output=True).returncode!=0
        subprocess.run([sys.executable,handoff,target,'--brief','Review'],check=True)
        assert json.loads((root/(target.name+'.handoff.json')).read_bytes())['media']['height']==1920
    for start,duration in [('-1','1'),('1','2'),('0','181')]:
        result = subprocess.run([sys.executable,clip,'export',video,root/'bad.mp4',
                                '--start',start,'--duration',duration],capture_output=True)
        assert result.returncode!=0 and not (root/'bad.mp4').exists()
print('Fit, crop, audio, QA, handoff, overwrite and range checks passed')
