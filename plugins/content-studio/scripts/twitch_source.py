"""Plan one rights-recorded Twitch source import. Requires explicit --execute to fetch."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory


MODES = {"clip": "clipdownload", "vod": "videodownload", "chat": "chatdownload"}
SLUG = r"[A-Za-z0-9][A-Za-z0-9_-]{0,149}"
URL = re.compile(
    rf"https://(?:clips\.twitch\.tv/({SLUG})|(?:www\.)?twitch\.tv/"
    rf"(?:[A-Za-z0-9_]{{1,25}}/clip/({SLUG})|videos/([0-9]{{1,19}})))/?"
)


def source_id(kind, source):
    match = URL.fullmatch(source)
    if match:
        source = next(item for item in match.groups() if item)
        if bool(match[3]) != source.isdigit():
            raise ValueError("Clip URLs must contain a clip slug")
    if not re.fullmatch(SLUG, source):
        raise ValueError("Expected a Twitch ID or plain HTTPS Twitch link without query parameters")
    if source.isdigit():
        if kind == "clip" or len(source) > 19 or int(source) == 0:
            raise ValueError("Expected a clip slug or valid numeric VOD ID")
    elif kind == "vod":
        raise ValueError("VOD requires a numeric ID")
    return source


def plan(args):
    identifier = source_id(args.kind, args.source)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", args.reference):
        raise ValueError("Use a short, non-sensitive rights record ID")
    filename = "chat.json" if args.kind == "chat" else "source.mp4"
    cmd = ["TwitchDownloaderCLI", MODES[args.kind], "--id", identifier,
           "--output", filename, "--collision", "Exit", "--log-level", "Error"]
    if args.kind == "clip":
        if args.start is not None or args.end is not None:
            raise ValueError("A clip import accepts only one complete clip")
        cmd.append("--encode-metadata=false")
    else:
        if (args.start is None or args.end is None or not 0 <= args.start <= 604800
                or not 0 < args.end - args.start <= 900):
            raise ValueError("VOD and chat require --start 0..604800 and --end up to 900 seconds later")
        cmd.extend(["--beginning", f"{args.start}s", "--ending", f"{args.end}s", "--threads", "2"])
    record = dict(kind=args.kind, source_id=identifier, rights=args.rights,
                  reference=args.reference, start=args.start, end=args.end, file=filename)
    return cmd, record


def executable(name):
    binary = shutil.which(name)
    if not binary or Path(binary).suffix.lower() in (".bat", ".cmd"):
        raise ValueError(f"Provide the native {name} executable on PATH")
    return str(Path(binary).resolve(strict=True))


def fetch(directory, cmd, record):
    cmd = [executable(cmd[0]), *cmd[1:]]
    if record["kind"] == "vod":
        cmd.extend(["--ffmpeg-path", executable("ffmpeg")])
    directory.mkdir(mode=0o700, exist_ok=False)
    with TemporaryDirectory(dir=directory.resolve()) as temp:
        subprocess.run([*cmd, "--temp-path", temp], shell=False, cwd=directory,
                       check=True, timeout=600, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    output = directory / record["file"]
    if output.is_symlink() or not output.is_file() or not output.stat().st_size:
        raise ValueError("Downloader produced no usable file")
    digest = hashlib.sha256()
    with output.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    receipt = dict(record, bytes=output.stat().st_size, sha256=digest.hexdigest())
    with (directory / "provenance.json").open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("kind", choices=MODES)
    parser.add_argument("source")
    parser.add_argument("directory", type=Path, help="New output directory within an existing parent")
    parser.add_argument("--rights", choices=["own", "permission"], required=True)
    parser.add_argument("--reference", required=True, help="Non-sensitive rights record ID")
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    try:
        cmd, record = plan(args)
        if args.execute:
            print(json.dumps(fetch(args.directory, cmd, record)))
        else:
            print(json.dumps(dict(dry_run=True, directory=str(args.directory), plan=record, argv=cmd)))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Source import failed: {error}\n")


if __name__ == "__main__":
    main()
