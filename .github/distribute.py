"""Create deterministic Codex distributions from verified public commits, without running plugin code."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
import tempfile
import urllib.request

LOCK = Path("plugins.lock.json")
OUTPUT = Path("plugins")


def files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def stage(name, repo, sha, subdir, version, dest):
    assert re.fullmatch("[0-9a-f]{40}", sha)
    url = f"https://codeload.github.com/{repo}/tar.gz/{sha}"
    prefix = PurePosixPath(repo.split("/")[1] + "-" + sha) / subdir
    executables = []
    size = 0
    with urllib.request.urlopen(url, timeout=90) as data, tarfile.open(fileobj=data, mode="r|gz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if member.isdir() or not path.is_relative_to(prefix):
                continue
            rel = path.relative_to(prefix)
            if rel.parts[0] in {".agents", ".github", "tests", ".gitignore", ".gitattributes"}:
                continue
            assert member.isfile(), path
            assert not any(p.lower() in {"..", ".git", ".gitattributes", ".gitmodules"} or
                           "\\" in p or ":" in p or p.endswith((" ", ".")) for p in rel.parts), path
            size += member.size
            assert size < 64 * 1024**2
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                shutil.copyfileobj(archive.extractfile(member), out)
            if member.mode & 0o111:
                executables.append(rel.as_posix())
                target.chmod(0o755)
    manifest = json.loads((dest / ".codex-plugin/plugin.json").read_bytes())
    assert manifest["name"] == name and manifest["version"] == version
    ui = manifest["interface"]
    assert ui["displayName"] and ui["shortDescription"]
    for key in ("logo", "composerIcon"):
        assert re.fullmatch(r"\./assets/[\w.-]+\.(png|svg)", ui[key]), name
        assert (dest / ui[key]).stat().st_size > 0
    assert (dest / ui["logo"]).read_text("utf8").strip() == Path(f"assets/{name}.svg").read_text("utf8").strip(), name
    assert list((dest / "skills").glob("*/SKILL.md")), name
    if isinstance(manifest.get("mcpServers"), str):
        assert (dest / manifest["mcpServers"]).is_file()
    digest = hashlib.sha256(json.dumps(files(dest), sort_keys=True).encode()).hexdigest()
    return dict(repository=repo, commit=sha, version=version, sha256=digest, executables=sorted(executables))


def distribute(sources, refresh):
    previous = json.loads(LOCK.read_bytes()) if LOCK.exists() else {}
    result = {}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name, (repo, sha, subdir, version) in sources.items():
            if not refresh:
                sha, version = previous[name]["commit"], previous[name]["version"]
            elif name in previous:
                assert tuple(map(int, version.split("."))) >= tuple(map(int, previous[name]["version"].split(".")))
            result[name] = stage(name, repo, sha, subdir, version, root / name)
        if refresh:
            assert OUTPUT.resolve() == Path.cwd() / "plugins"
            if OUTPUT.exists():
                assert {p.name for p in OUTPUT.iterdir()} <= sources.keys()
                shutil.rmtree(OUTPUT)
            shutil.copytree(root, OUTPUT)
            LOCK.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
        else:
            if os.name == "posix":
                for name, item in result.items():
                    for path in item["executables"]:
                        assert (OUTPUT / name / path).stat().st_mode & 0o111, path
            assert result == previous, "Source lock mismatch"
            assert files(root) == files(OUTPUT), "Codex distribution differs from locked source"
