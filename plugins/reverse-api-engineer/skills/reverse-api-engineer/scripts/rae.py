"""Run the marketplace's bundled CLI in a versioned user environment."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import venv

HERE = Path(__file__).resolve().parent
WHEEL = HERE / "reverse_api_engineer-0.21.0-py3-none-any.whl"
WHEEL_HASH = "592e3b00a452170537b1134285b858cadf1bc5ecb79c245d868fc2d1651851ed"
REQUIREMENTS = HERE / "requirements.txt"
REQUIREMENTS_HASH = "b7a964672f94e486956dcf6b5a18c61ef9d4edfb0206ccb18abee250ee7ccec2"


def environment():
    # Never install into a host Python, a checkout, or the read-only plugin.
    home = Path.home()
    if os.name == "nt":
        cache = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
    else:
        cache = Path(os.environ.get("XDG_CACHE_HOME", home / ".cache"))
    if not cache.is_absolute():
        raise SystemExit("The user cache directory must be absolute.")
    key = "|".join((WHEEL_HASH, REQUIREMENTS_HASH, sys.implementation.cache_tag,
                    sysconfig.get_platform(), sys.base_prefix))
    return cache / "10x-development" / "rae" / hashlib.sha256(key.encode()).hexdigest()[:20]


def provision(prefix, python):
    prefix.mkdir(parents=True, exist_ok=True)
    # An OS lock releases even if a download is interrupted.
    with (prefix / ".install.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            deadline = time.monotonic() + 300
            while True:
                try:
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise SystemExit("Another Reverse API Engineer installation is still running.")
                    time.sleep(0.25)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        ready = prefix / ".ready"
        if ready.is_file() and python.is_file():
            return
        uv = shutil.which("uv")
        venv.EnvBuilder(with_pip=not uv).create(prefix)
        if uv:
            install = [uv, "pip", "install", "--no-config", "--python", str(python)]
        else:
            install = [str(python), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                       "--no-input", "install"]
        # Use a local file URL so spaces in the marketplace path are safe.
        requirements = REQUIREMENTS.read_bytes() + (
            "\n" + WHEEL.as_uri() + " --hash=sha256:" + WHEEL_HASH + "\n"
        ).encode()
        with tempfile.TemporaryDirectory(dir=prefix) as tmp:
            spec = Path(tmp) / "requirements.txt"
            spec.write_bytes(requirements)
            env = {k: v for k, v in os.environ.items() if not k.startswith(("UV_", "PIP_"))}
            env["PIP_CONFIG_FILE"] = os.devnull
            subprocess.run([*install, "--quiet", "--only-binary=:all:", "--require-hashes",
                            "--index-url", "https://pypi.org/simple", "-r", str(spec)],
                           check=True, cwd=prefix, env=env)
        ready.touch()


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Reverse API Engineer requires Python 3.11 or later.")
    for path, expected in ((WHEEL, WHEEL_HASH), (REQUIREMENTS, REQUIREMENTS_HASH)):
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Invalid {path.name}. Reinstall reverse-api-engineer from 10x-development.")
    prefix = environment()
    python = prefix / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not (prefix / ".ready").is_file() or not python.is_file():
        try:
            provision(prefix, python)
        except subprocess.CalledProcessError as error:
            raise SystemExit(f"Could not prepare Reverse API Engineer dependencies (exit {error.returncode}). "
                             "Check Python, internet access and the installer output above.") from None
    env = os.environ.copy()
    env["VIRTUAL_ENV"] = str(prefix)
    env["PATH"] = str(python.parent) + os.pathsep + env.get("PATH", "")
    entry = "import sys; from reverse_api.cli import main; sys.argv[0]='reverse-api-engineer'; sys.exit(main())"
    return subprocess.call([str(python), "-I", "-c", entry, *sys.argv[1:]], env=env)


if __name__ == "__main__":
    sys.exit(main())
