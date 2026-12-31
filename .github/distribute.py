"""Create deterministic Codex distributions from verified public commits, without running plugin code."""
import hashlib
import rae
import io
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
    if name == "content-studio":
        for skill in ("brag", "brag-slim"):
            assert (dest / "skills" / skill / "SKILL.md").is_file()
        assert (dest / "licenses/brag.txt").stat().st_size > 0
        assert json.loads((dest / "brag.lock.json").read_bytes())["repository"] == "latent-spaces/brag"
        assert all(p.suffix == ".md" for p in dest.glob("skills/brag*/**/*") if p.is_file())
    assert list((dest / "skills").glob("*/SKILL.md")), name
    if isinstance(manifest.get("mcpServers"), str):
        assert (dest / manifest["mcpServers"]).is_file()
    digest = hashlib.sha256(json.dumps(files(dest), sort_keys=True).encode()).hexdigest()
    return dict(repository=repo, commit=sha, version=version, sha256=digest, executables=sorted(executables))


def stage_rea(rea, dest):
    """Package only the upstream documentation and metadata. npm provides the runtime."""
    version, integrity, data = rea
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        pkg = json.load(archive.extractfile("package/package.json"))
        assert pkg["name"] == "rea-agents" and pkg["version"] == version
        assert pkg["bin"]["rea"] == "scripts/rea.mjs"
        manifest = json.load(archive.extractfile("package/.codex-plugin/plugin.json"))
        assert manifest["license"] == "MIT" and manifest["skills"] == "./skills"
        assert manifest["mcpServers"] == "./.codex-plugin/mcp.json"
        total = 0
        for member in archive:
            if member.name != "package/LICENSE" and not member.name.startswith("package/skills/"):
                continue
            if member.isdir():
                continue
            assert member.isfile()
            rel = PurePosixPath(member.name).relative_to("package")
            assert all(re.fullmatch("[a-zA-Z0-9_-][a-zA-Z0-9._-]*", p) for p in rel.parts)
            assert rel.suffix == ".md" or str(rel) == "LICENSE"
            total += member.size
            assert total <= 2 * 1024**2
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                shutil.copyfileobj(archive.extractfile(member), out)
    assert (dest / "LICENSE").stat().st_size > 0 and list(dest.glob("skills/*/SKILL.md"))
    (dest / "assets").mkdir()
    assert Path("assets/rea.svg").stat().st_size > 0
    (dest / "assets/icon.svg").write_bytes(Path("assets/rea.svg").read_text("utf8").encode())
    manifest["interface"].update(logo="./assets/icon.svg", composerIcon="./assets/icon.svg")
    server = dict(command="npx", args=["--yes", "--package=rea-agents@" + version, "rea", "mcp"],
                  cwd=".", startup_timeout_sec=180)
    config = dest / ".codex-plugin"
    config.mkdir()
    for filename, obj in [("plugin.json", manifest), ("mcp.json", {"mcpServers": {"rea": server}})]:
        (config / filename).write_bytes((json.dumps(obj, indent=2) + "\n").encode())
    digest = hashlib.sha256(json.dumps(files(dest), sort_keys=True).encode()).hexdigest()
    return dict(repository="morluto/rea", package="rea-agents", version=version,
                integrity=integrity, sha256=digest, executables=[])


def distribute(sources, refresh, rea, api, parse_version):
    previous = json.loads(LOCK.read_bytes()) if LOCK.exists() else {}
    result = {}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        result[rae.NAME] = rae.stage(root / rae.NAME, previous.get(rae.NAME, {}), refresh, api, parse_version, files)
        result["rea"] = stage_rea(rea, root / "rea")
        if previous.get("rea", {}).get("version") == rea[0]:
            assert previous["rea"]["integrity"] == rea[1], "Changed npm archive for locked REA release"
        for name, (repo, sha, subdir, version) in sources.items():
            if not refresh:
                sha, version = previous[name]["commit"], previous[name]["version"]
            elif name in previous:
                assert tuple(map(int, version.split("."))) >= tuple(map(int, previous[name]["version"].split(".")))
            result[name] = stage(name, repo, sha, subdir, version, root / name)
        if refresh:
            assert OUTPUT.resolve() == Path.cwd() / "plugins"
            if OUTPUT.exists():
                assert {p.name for p in OUTPUT.iterdir()} <= result.keys()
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
