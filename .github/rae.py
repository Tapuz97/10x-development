"""Package the creator's skill and Python CLI without executing release code."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib
import urllib.request

from rae_wheel import verified_wheel

NAME = "reverse-api-engineer"
REPO = "kalil0321/" + NAME
DESCRIPTION = "Generate typed API clients from browser workflows on websites you own or have permission to test."
SKILL = "skills/" + NAME + "/"
ALLOWED = {SKILL + "SKILL.md"} | {SKILL + "references/" + name + ".md"
                                   for name in ("setup", "sessions", "troubleshooting")}


def check_entries(codex, claude, copilot):
    path = "./plugins/" + NAME
    assert codex[NAME]["source"] == dict(source="local", path=path)
    assert codex[NAME]["category"] == codex["rea"]["category"] == "Developer Tools"
    for entries in (codex, claude):
        assert list(entries).index(NAME) + 1 == list(entries).index("rea")
    for entries in (claude, copilot):
        assert entries[NAME] == dict(name=NAME, source=path, description=DESCRIPTION)


def source_file(sha, blobs, path):
    item = blobs[path]
    assert item["mode"] == "100644" and 0 < item["size"] < 2_000_000
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/{sha}/{path}", timeout=30) as r:
        data = r.read(item["size"] + 1)
    assert len(data) == item["size"]
    assert hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == item["sha"]
    data.decode("utf8")
    return data


def dependency_lock(sha, blobs, v):
    """Export only the creator's base CLI dependency graph, offline and without builds."""
    lock = source_file(sha, blobs, "uv.lock")
    project = tomllib.loads(source_file(sha, blobs, "pyproject.toml").decode())["project"]
    assert (project["name"], project["version"], project["requires-python"]) == (NAME, v, ">=3.11")
    packages = tomllib.loads(lock.decode())["package"]
    root, = [p for p in packages if p["name"] == NAME]
    assert root["version"] == v and root["source"] == {"editable": "."}
    for p in packages:
        if p != root:
            assert p["source"] == {"registry": "https://pypi.org/simple"}, p["name"]
    with tempfile.TemporaryDirectory() as directory:
        # Give uv only the project identity. Do not load upstream build or tool settings.
        path = Path(directory)
        (path / "uv.lock").write_bytes(lock)
        (path / "pyproject.toml").write_text(
            f'[project]\nname = "{NAME}"\nversion = "{v}"\nrequires-python = ">=3.11"\n', encoding="utf8")
        spec = subprocess.check_output([
            "uv", "export", "--frozen", "--offline", "--no-build", "--no-python-downloads",
            "--no-config", "--no-default-groups", "--no-emit-project", "--no-header", "--no-annotate"
        ], cwd=path, timeout=60).decode().replace("\r\n", "\n")
    # Each installable line must be a pinned registry package with SHA-256 hashes.
    lines = spec.replace("\\\n", "").splitlines()
    assert lines and any(line.startswith("click==") for line in lines)
    for line in lines:
        assert re.fullmatch(r"[a-z0-9][a-z0-9.-]*==[\w.+!-]+(?: ; [\w.' ()<>=!-]+)?"
                            r"(?: +--hash=sha256:[a-f0-9]{64})+", line), line[:100]
    return spec.encode()


def bundle_cli(dest, sha, v, pkg, release, blobs, old):
    filename, data, digest = verified_wheel(REPO, v, pkg, release, blobs)
    spec = dependency_lock(sha, blobs, v)
    spec_hash = hashlib.sha256(spec).hexdigest()
    if old.get("version") == v and "wheelSha256" in old:
        assert digest == old["wheelSha256"], "Changed wheel for a locked release"
        assert spec_hash == old["requirementsSha256"], "Changed dependencies for a locked release"
    scripts = dest / SKILL / "scripts"
    scripts.mkdir()
    (scripts / filename).write_bytes(data)
    (scripts / "requirements.txt").write_bytes(spec)
    template = Path(__file__).with_name("rae_launcher.py").read_text(encoding="utf8")
    launcher = (template.replace("__WHEEL__", filename).replace("__WHEEL_SHA256__", digest)
                .replace("__LOCK_SHA256__", spec_hash))
    (scripts / "rae.py").write_bytes(launcher.encode())
    return dict(wheelSha256=digest, requirementsSha256=spec_hash)


def adapt_setup(skill, version):
    """Replace just the standalone setup step and route CLI examples through the bundle."""
    path = skill / "SKILL.md"
    text = path.read_text(encoding="utf8")
    start = text.index("This skill only supplies instructions.")
    end = text.index("Agent mode also needs", start)
    # A change to the upstream setup or approval instructions needs human review.
    assert hashlib.sha256(text[start:end].encode()).hexdigest() == (
        "a2383b547ca50708c9c843cfbd1aab48c7d0194a33a56d830ff7138e7a2f3f61"
    ), "Review changed upstream CLI setup"
    text = text[:start] + f"""## 1. Use the marketplace CLI

10x-development includes kalil0321's CLI {version}. Resolve `<skill-dir>` to the absolute directory
containing this SKILL.md. Use [the launcher](scripts/rae.py) from that location for every command.
Keep the working directory unchanged. Use Python 3.11+ (`python3` where needed).

```sh
reverse-api-engineer --version
```

First use downloads the pinned Python dependencies into a private user cache using uv or pip.
Respect host approval prompts. A missing global command is expected. If the launcher is missing,
report the incomplete marketplace install and ask before installing anything else. Keep the CLI
out of the project and global Python environment. Ask before adding optional software.

""" + text[end:]
    path.write_bytes(text.encode())
    for doc in skill.rglob("*.md"):
        text = doc.read_text(encoding="utf8")
        text = re.sub(r"^reverse-api-engineer ", 'python -I "<skill-dir>/scripts/rae.py" ', text, flags=re.M)
        if doc.name == "setup.md":
            text = text.replace("`uv` (or `pipx` / `pip`)", "`uv` or `pip`")
            text = re.sub(r'`uv tool install "reverse-api-engineer\[(\w+)\]"`',
                          r'the optional `\1` extra (separate from the bundled base CLI)', text)
        assert "uv tool install" not in text and "pipx install" not in text, doc
        doc.write_bytes(text.encode())


def stage(dest, old, refresh, api, version, files):
    metadata = api(REPO)
    assert (metadata["id"], metadata["owner"]["id"]) == (1121759870, 92564081)
    assert metadata["full_name"] == REPO and not metadata["archived"]
    if refresh:
        release = api(REPO + "/releases/latest")
        assert not release["prerelease"] and not release["draft"]
        v = release["tag_name"].removeprefix("v")
    else:
        v = old["version"]
        release = api(REPO + "/releases/tags/v" + v)
    assert version(v) >= version(old.get("version", "0.0.0"))
    with urllib.request.urlopen(f"https://pypi.org/pypi/{NAME}/{v}/json", timeout=30) as r:
        pkg = json.load(r)
    assert pkg["info"]["name"] == NAME and pkg["info"]["version"] == v
    assert any(not x["yanked"] for x in pkg["urls"])
    sha = api(REPO + "/commits/v" + v)["sha"]
    assert re.fullmatch("[0-9a-f]{40}", sha)
    if old.get("version") == v:
        assert old["commit"] == sha, "Release tag moved"
    tree = api(REPO + "/git/trees/" + sha + "?recursive=1")
    assert not tree["truncated"]
    blobs = {item["path"]: item for item in tree["tree"] if item["type"] == "blob"}
    assert {p for p in blobs if p.startswith(SKILL)} == ALLOWED, "Review changed skill layout"
    assert blobs["LICENSE"]["sha"] == "0b4233a07ea9eb34b58557e57bab7f46892d906c", "Review license"
    for path in sorted(ALLOWED | {"LICENSE"}):
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source_file(sha, blobs, path))
    header = (dest / SKILL / "SKILL.md").read_text("utf8").split("---", 2)
    assert len(header) == 3 and not header[0] and header[2].strip()
    assert "name: " + NAME in header[1].splitlines() and "description:" in header[1]
    runtime = bundle_cli(dest, sha, v, pkg, release, blobs, old)
    adapt_setup(dest / SKILL, v)
    icon = Path(f"assets/{NAME}.svg").read_text("utf8")
    assert "<svg" in icon and "<path" in icon
    (dest / "assets").mkdir()
    (dest / "assets/icon.svg").write_bytes(icon.encode())
    ui = dict(displayName="Reverse API Engineer", shortDescription="Build typed API clients",
              longDescription=DESCRIPTION, developerName="kalil0321", category="Developer Tools",
              logo="./assets/icon.svg", composerIcon="./assets/icon.svg",
              defaultPrompt=["Plan an API client for my own web app using an authorized test workflow."])
    common = dict(name=NAME, version=v, description=DESCRIPTION)
    base = dict(common, author=dict(name="kalil0321", url="https://github.com/kalil0321"))
    docs = {
        ".codex-plugin/plugin.json": dict(base, skills="./skills/", interface=ui),
        ".claude-plugin/plugin.json": dict(base, license="MIT", repository="https://github.com/" + REPO),
        ".cursor-plugin/plugin.json": dict(base, displayName=ui["displayName"]),
        "gemini-extension.json": common,
        "plugin.json": {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
                        **base, "extensions": {"com.openai": {"interface": ui}}},
    }
    for path, doc in docs.items():
        target = dest / path
        target.parent.mkdir(exist_ok=True)
        target.write_bytes((json.dumps(doc, indent=2) + "\n").encode())
    digest = hashlib.sha256(json.dumps(files(dest), sort_keys=True).encode()).hexdigest()
    print(NAME, v, sha, flush=True)
    return dict(repository=REPO, commit=sha, version=v, sha256=digest, executables=[], **runtime)
