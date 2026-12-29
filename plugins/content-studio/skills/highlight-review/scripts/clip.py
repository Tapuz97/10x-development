"""Probe, trim and verify local vertical video clips. No network or account access."""
import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def probe(path):
    require(path.is_file() and not path.is_symlink(), 'Expected regular local file')
    require(path.suffix.lower() in {'.mov','.mp4','.mkv','.webm','.m4v','.avi','.ts','.flv'},
            'Unsupported local video format')
    command = ['ffprobe','-v','error','-protocol_whitelist','file','-show_entries',
               'format=duration,size,format_name:stream=index,codec_type,codec_name,width,height,avg_frame_rate,pix_fmt,duration,sample_aspect_ratio:stream_disposition=attached_pic',
               '-of','json',str(path.absolute())]
    data = json.loads(subprocess.check_output(command, timeout=45))
    streams = data['streams']
    video = next((s for s in streams if s['codec_type']=='video'
                  and not s.get('disposition',{}).get('attached_pic')), None)
    require(video and video.get('width') and video.get('height'), 'No picture stream')
    duration = float(video.get('duration') or data['format'].get('duration') or 0)
    require(math.isfinite(duration) and duration > 0, 'Invalid duration')
    return dict(seconds=duration, video=video,
                audio=[s for s in streams if s['codec_type']=='audio'], format=data['format'])


def qa(path, expected=None, audio=None):
    info = probe(path)
    video = info['video']
    require('mp4' in info['format']['format_name'].split(','), 'Expected MP4')
    require((video['width'], video['height'], video['codec_name'], video['pix_fmt']) ==
            (1080,1920,'h264','yuv420p'), 'Expected portrait 1080x1920 H.264 yuv420p')
    require(Fraction(video['avg_frame_rate'])==30, 'Expected 30 fps')
    require(video.get('sample_aspect_ratio')=='1:1', 'Expected square pixels')
    require(info['seconds']<=180.05, 'Clip exceeds 180 seconds')
    if expected is not None:
        require(abs(info['seconds']-expected)<=0.1, 'Unexpected output duration')
    if audio is not None:
        require(bool(info['audio'])==audio, 'Unexpected audio state')
    require(all(s['codec_name']=='aac' for s in info['audio']), 'Expected AAC or silence')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file',
                    '-i',str(path.absolute()),'-map','0:V:0','-map','0:a?','-f','null','-'],
                   check=True, timeout=300)
    return info


def export(args):
    target = args.output.absolute()
    require(target.suffix.lower()=='.mp4' and not target.exists() and not target.is_symlink(),
            'Choose an unused MP4 output path')
    require(0 < args.duration <= 180 and args.start >= 0, 'Invalid start or duration')
    source = probe(args.input)
    require(args.start+args.duration <= source['seconds']+0.001, 'Range exceeds source')
    audio = bool(source['audio']) and not args.mute
    # Normalize display aspect ratio before scaling anamorphic input.
    normalize = "scale=trunc(iw*sar/2)*2:ih,setsar=1,"
    scale = 'scale=1080:1920:force_original_aspect_ratio='
    if args.mode == 'fit':
        vf = scale+'decrease:force_divisible_by=2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black'
    else:
        vf = scale+'increase:force_divisible_by=2,crop=1080:1920'
    if source['video'].get('sample_aspect_ratio') not in ('1:1', '0:1', None, 'N/A'):
        vf = normalize + vf
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        candidate = Path(work)/'candidate.mp4'
        command = ['ffmpeg','-nostdin','-v','error','-n','-protocol_whitelist','file',
                   '-ss',str(args.start),'-i',str(args.input.absolute()),'-t',str(args.duration),
                   '-map','0:V:0','-map_metadata','-1','-map_chapters','-1',
                   '-vf',vf+',setsar=1,fps=30','-c:v','libx264','-threads','2',
                   '-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart']
        command += ['-map','0:a:0','-c:a','aac','-b:a','160k'] if audio else ['-an']
        subprocess.run(command+[str(candidate)],check=True,timeout=900)
        result = qa(candidate,args.duration,audio)
        # Atomic creation on a local filesystem, including if another export races us.
        os.link(candidate,target)
    return dict(path=target.name, start=args.start, mode=args.mode, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command',required=True)
    for name in ('probe','qa','export'):
        action = commands.add_parser(name)
        action.add_argument('input',type=Path)
    action.add_argument('output',type=Path)
    action.add_argument('--start',required=True,type=float)
    action.add_argument('--duration',required=True,type=float)
    action.add_argument('--mode',choices=['fit','crop'],default='fit')
    action.add_argument('--mute',action='store_true')
    args = parser.parse_args()
    try:
        result = export(args) if args.command=='export' else (
            qa(args.input) if args.command=='qa' else probe(args.input))
    except (ValueError, KeyError, ZeroDivisionError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
