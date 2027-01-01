"""Exercise the bundled command only. No model, browser, API target or account required."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

NAME = "reverse-api-engineer"


def check(plugin, lock):
    skill = plugin / "skills" / NAME
    version = lock["version"]
    assert json.loads((plugin / ".codex-plugin/plugin.json").read_bytes())["version"] == version
    text = (skill / "SKILL.md").read_text(encoding="utf8")
    assert 'python -I "<skill-dir>/scripts/rae.py" --version' in text
    assert "uv tool install" not in text and "\nreverse-api-engineer " not in text
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        scripts = root / "plugin with spaces" / "scripts"
        shutil.copytree(skill / "scripts", scripts)
        wheel, = scripts.glob("*.whl")
        assert hashlib.sha256(wheel.read_bytes()).hexdigest() == lock["wheelSha256"]
        assert hashlib.sha256((scripts / "requirements.txt").read_bytes()).hexdigest() == lock["requirementsSha256"]
        env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT", "COMSPEC", "PATHEXT", "TEMP", "TMP")
               if name in os.environ}
        env.update(HOME=str(root), USERPROFILE=str(root), LOCALAPPDATA=str(root), XDG_CACHE_HOME=str(root))
        command = [sys.executable, "-I", str(scripts / "rae.py"), "--version"]
        # The second project must reuse the first environment even without a tool on PATH.
        for project in ("first", "second"):
            cwd = root / project
            cwd.mkdir()
            result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                    text=True, check=True, timeout=300)
            assert result.stdout.strip() == f"{NAME}, version {version}", result.stdout
            assert not list(cwd.iterdir()), "Plugin wrote to the caller's project"
            env["PATH"] = str(Path(sys.executable).parent)
        assert len(list((root / "10x-development" / "rae").glob("*/.ready"))) == 1
        for file in (wheel, scripts / "requirements.txt"):
            original = file.read_bytes()
            file.write_bytes(original + b"changed")
            result = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True, timeout=30)
            assert result.returncode and "Invalid " + file.name in result.stderr, "Accepted modified package"
            file.write_bytes(original)
    print(f"Passed {NAME} {version}: installation, reuse across projects and integrity checks")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    check(root / "plugins" / NAME, json.loads((root / "plugins.lock.json").read_bytes())[NAME])
