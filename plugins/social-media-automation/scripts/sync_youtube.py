"""Sync three editorial skills from a single verified GitHub revision, as data only."""
import argparse
import ast
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
REPO = "pedrambuilds/youtube-agent-skill"
REPO_ID = 1497055079
OWNER_ID = 367956762
MIT_BLOB = "7ec8614c6636482f52261c85a0588cc17c8a257d"
SKILLS = {
    "yt-hook": ("SKILL.md",),
    "yt-title": ("SKILL.md", "titlecheck.py", "titles.json"),
    "yt-seo": ("SKILL.md", "seocheck.py"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def api(endpoint=""):
    path = f"repos/{REPO}" + ("/" + endpoint if endpoint else "")
    output = subprocess.check_output(["gh", "api", "--hostname", "github.com", path], timeout=45)
    return json.loads(output)


def fetch_blob(sha):
    obj = api("git/blobs/" + sha)
    data = base64.b64decode(obj["content"])
    actual = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    require(actual == sha, "Git blob mismatch for " + sha)
    return data


def snapshot():
    info = api()
    require((info["id"], info["owner"]["id"], info["full_name"]) == (REPO_ID, OWNER_ID, REPO),
            "Review upstream repository identity")
    rev = api("commits/main")["sha"]
    require(re.fullmatch("[0-9a-f]{40}", rev), "Invalid upstream commit")
    tree = api("git/trees/" + rev + "?recursive=1")
    require(not tree["truncated"], "Incomplete upstream tree")
    expected = {"LICENSE"} | {f"skills/{name}/{p}" for name, paths in SKILLS.items() for p in paths}
    prefixes = tuple(f"skills/{name}/" for name in SKILLS)
    files = {}
    for item in tree["tree"]:
        path = item["path"]
        if path != "LICENSE" and not path.startswith(prefixes):
            continue
        require(path in expected, "Review unexpected skill path " + path)
        require(item["type"] == "blob" and item["mode"] in ("100644", "100755")
                and 0 < item["size"] < 250000, "Unexpected file type or size for " + path)
        require(re.fullmatch("[0-9a-f]{40}", item["sha"]), "Invalid Git blob for " + path)
        files[path] = item["sha"]
    require(files.keys() == expected, "Missing upstream file(s) " + str(expected - files.keys()))
    require(files["LICENSE"] == MIT_BLOB, "Review updated upstream license before syncing")
    return dict(repository=REPO, repository_id=REPO_ID, owner_id=OWNER_ID, commit=rev,
                license="MIT", files=dict(sorted(files.items())))


def adapt(name, text):
    def replace(old, new):
        nonlocal text
        require(text.count(old) == 1, "Review upstream instructions in " + name)
        text = text.replace(old, new)

    require(text.startswith("---\nname: " + name + "\n"), "Unexpected skill name")
    if name == "yt-hook":
        replace("in the user's voice from `~/.claude/youtube/voice.md`:",
                "using any voice samples the user provided:")
        replace("Read `~/.claude/youtube/retention-notes.md` if it exists: if past videos",
                "Use any retention notes the user provided. If past videos")
    else:
        script = "titlecheck.py" if name == "yt-title" else "seocheck.py"
        replace(f"   (Plugin or project install: `find ~/.claude . -path '*{name}/{script}' 2>/dev/null | head -1`.)\n\n", "")
        text = text.replace(f"~/.claude/skills/{name}/{script}", f'"<skill-dir>/{script}"')
        require(text.count("<skill-dir>") == 2, "Review helper paths in " + name)
        replace("\n1. ", "\nReplace `<skill-dir>` with the absolute directory containing this SKILL.md. "
                "Keep input files in the working project and use only the intended draft files.\n\n1. ")
    if name == "yt-title":
        replace("Read `~/.claude/youtube/channel.md` (niche, audience) if it exists, and",
                "Use any channel brief the user supplied (niche, audience) and")
        replace("it). Add your own.", "it). Keep custom formulas in the working project.")
    if name == "yt-seo":
        replace("Check a few in YouTube's own search box suggestions through\n   Chrome if it's connected.",
                "Use supplied search data if available. Label inferred phrases as suggestions.")
        replace("Fix whatever it flags, run `/yt-human` on the description, and hand\n   over the description and tags to paste in Studio.",
                "Resolve flagged issues and review the wording for clarity. Return the description and tags as drafts.")
    require(not re.search(r"\.claude|/yt-human|\bchrome\b", text, re.I), "Unsupported reference in " + name)
    return text


def prepare():
    record = snapshot()
    files = record["files"]
    with ThreadPoolExecutor(4) as pool:
        blobs = dict(zip(files, pool.map(fetch_blob, files.values())))
    output = {}
    for name, paths in SKILLS.items():
        folder = f"skills/{name}/"
        output[folder + "LICENSE"] = blobs["LICENSE"]
        for path in paths:
            key = folder + path
            data = blobs[key].decode("utf-8")
            if path == "SKILL.md":
                data = adapt(name, data)
            elif path.endswith(".py"):
                ast.parse(data, filename=key)
            elif path.endswith(".json"):
                json.loads(data)
            output[key] = data.encode("utf-8")

    # Avoid plugin updates when unrelated upstream skills change.
    lock = ROOT / "upstream.json"
    if lock.is_file():
        old = json.loads(lock.read_bytes())
        if old.get("files") == files and re.fullmatch("[0-9a-f]{40}", old.get("commit", "")):
            record["commit"] = old["commit"]
    output["upstream.json"] = (json.dumps(record, indent=2) + "\n").encode()
    return output, record["commit"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report drift without writing; exit 1 for drift")
    args = parser.parse_args()
    output, revision = prepare()
    changes = []
    for rel, data in output.items():
        path = ROOT / rel
        require(path.resolve() == path and not path.is_symlink(), "Unexpected linked path " + rel)
        if not path.exists() or path.read_bytes().replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n"):
            changes.append(rel)
    print(REPO, revision)
    if not changes:
        print("YouTube skills already current")
        return 0
    for rel in changes:
        print("Would update" if args.check else "Updating", rel)
        if not args.check:
            path = ROOT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(output[rel])
    return int(args.check)


if __name__ == "__main__":
    sys.exit(main())
