"""Build the creator's skill from a verified release without executing any upstream code."""
import hashlib
import json
from pathlib import Path
import re
import urllib.request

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
        item = blobs[path]
        assert item["mode"] == "100644" and 0 < item["size"] < 500000
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/{sha}/{path}", timeout=30) as r:
            data = r.read(500001)
        assert hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == item["sha"]
        data.decode("utf8")
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    header = (dest / SKILL / "SKILL.md").read_text("utf8").split("---", 2)
    assert len(header) == 3 and not header[0] and header[2].strip()
    assert "name: " + NAME in header[1].splitlines() and "description:" in header[1]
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
    return dict(repository=REPO, commit=sha, version=v, sha256=digest, executables=[])
