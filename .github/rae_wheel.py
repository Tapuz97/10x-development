"""Verify the published wheel against the creator's release and Git tree without installing it."""
import base64
from email.parser import BytesHeaderParser
import hashlib
import io
import re
import stat
import urllib.request
import zipfile

NAME = "reverse-api-engineer"


def _check(valid, message):
    if not valid:
        raise ValueError(f"{NAME}: {message}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _check_contents(data, version, blobs):
    info = f"reverse_api_engineer-{version}.dist-info/"
    tracked = {p[4:]: blob for p, blob in blobs.items() if p.startswith("src/reverse_api/")}
    tracked[info + "licenses/LICENSE"] = blobs["LICENSE"]
    expected = set(tracked) | {info + p for p in ("METADATA", "WHEEL", "entry_points.txt", "RECORD")}
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        entries = wheel.infolist()
        _check(set(wheel.namelist()) == expected and len(entries) == len({p.casefold() for p in expected}),
               "unexpected, duplicate or missing wheel files")
        _check(sum(e.file_size for e in entries) <= 16 * 1024**2, "wheel expanded beyond size limit")
        record = [info + "RECORD,,"]
        for entry in entries:
            path = entry.filename
            _check(path == entry.orig_filename and stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG)
                   and all(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and not part.endswith(".")
                           for part in path.split("/")), f"unsafe wheel entry {path!r}")
            content = wheel.read(entry)
            if path in tracked:
                blob = tracked[path]
                oid = hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()
                _check(blob["mode"] == "100644" and blob["size"] == len(content) and blob["sha"] == oid,
                       f"wheel differs from tagged source: {path}")
            if path != info + "RECORD":
                digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
                record.append(f"{path},sha256={digest},{len(content)}")
        _check(sorted(wheel.read(info + "RECORD").decode().splitlines()) == sorted(record), "bad wheel RECORD")
        meta = BytesHeaderParser().parsebytes(wheel.read(info + "METADATA"))
        _check((meta["Name"], meta["Version"], meta["License"]) == (NAME, version, "MIT"),
               "wheel identity or license changed")
        _check(wheel.read(info + "entry_points.txt").decode().splitlines() == [
            "[console_scripts]", "rae = reverse_api.cli:main", "reverse-api-engineer = reverse_api.cli:main"
        ] and "reverse_api/cli/__init__.py" in tracked, "review CLI entry points")


def verified_wheel(repo, version, package, release, blobs):
    """Return the exact wheel filename, bytes and SHA-256 for one stable release."""
    _check(repo == "kalil0321/" + NAME and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
           and release["tag_name"] == "v" + version and not release["draft"] and not release["prerelease"],
           "expected a stable creator release")
    info = package["info"]
    _check(info["name"] == NAME and info["version"] == version and not info["yanked"]
           and info["license"] == "MIT" and info["project_urls"]["Repository"] == "https://github.com/" + repo,
           "review PyPI identity, version or license")
    filename = f"reverse_api_engineer-{version}-py3-none-any.whl"
    wheel, = [f for f in package["urls"] if f["filename"] == filename]
    asset, = [a for a in release["assets"] if a["name"] == filename]
    digest, size = wheel["digests"]["sha256"], wheel["size"]
    _check(wheel["packagetype"] == "bdist_wheel" and not wheel["yanked"]
           and 0 < size == asset["size"] <= 4 * 1024**2 and re.fullmatch("[0-9a-f]{64}", digest)
           and asset["digest"] == "sha256:" + digest, "GitHub and PyPI wheel mismatch or yanked artifact")
    _check(re.fullmatch(r"https://files\.pythonhosted\.org/packages/[0-9a-f/]+/" + re.escape(filename),
                        wheel["url"]), "unexpected wheel URL")
    with urllib.request.build_opener(_NoRedirect).open(wheel["url"], timeout=45) as response:
        data = response.read(size + 1)
    _check(len(data) == size and hashlib.sha256(data).hexdigest() == digest, "bad wheel download")
    _check_contents(data, version, blobs)
    return filename, data, digest
