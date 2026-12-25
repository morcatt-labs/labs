"""Keeps two folders that apps and NASes read by address, and that are built elsewhere:

  cattdeck/security/  the signed security lists Cattdeck downloads
  packages/           the package source for Synology Package Center

Both are still published on morcatt.com too, for app versions and NASes that know
the old address. Every file is checked before anything is written; if something
doesn't match, the folder stays as it was and the run fails.

    python3 -I .github/feeds/feeds.py [--all]

New download counts alone don't rewrite the package source, except with --all.
"""

import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LISTS = "https://morcatt.com/cattdeck/security/"
SOURCE = "https://morcatt.com/packages/"
# The addresses written inside the catalog, and the one it gets here.
WRITTEN = ("https://morcatt-labs.github.io/packages/", SOURCE)
HERE = "https://labs.morcatt.com/packages/"

# The public keys Cattdeck checks the lists with.
KEYS = (
    "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEAieKpLyM/qbwUvTq+Hs02nL6XlOzCboWKRrFlM9n/B4+1fArW7wUJTMHB+BZegBGuwS3TtqlKB8QbNxEkvhF6g==",
    "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE91bx0t6I6H1O6HLdCjqeTTfpOFyZp/1MLzBnblobtE6idqTzHQU7lDhc9UII426Jf9cKzuQRyPrNCYxgx+LZ+Q==",
)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def get(url):
    # The query only skips the cache, so that all files come from the same moment.
    request = urllib.request.Request(f"{url}?t={int(time.time())}", headers={"User-Agent": "morcatt-labs-site"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def need(ok, message):
    if not ok:
        sys.exit(f"Stopped, this folder was not changed: {message}")


def signed(data, signature):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "data").write_bytes(data)
        (folder / "sig").write_bytes(signature)
        for key in KEYS:
            (folder / "key").write_bytes(base64.b64decode(key))
            check = subprocess.run(
                ["openssl", "dgst", "-sha256", "-verify", folder / "key", "-keyform", "DER", "-signature", folder / "sig", folder / "data"],
                capture_output=True)
            if check.returncode == 0:
                return True
    return False


def write(folder, files):
    """Writes the files that differ and removes the ones that are gone."""
    changed = False
    for name, data in files.items():
        path = folder / name
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            changed = True
    for path in [p for p in folder.rglob("*") if p.is_file()]:
        if path.relative_to(folder).as_posix() not in files:
            path.unlink()
            changed = True
    return changed


def lists():
    folder = ROOT / "cattdeck" / "security"
    data, signature = get(LISTS + "index.json"), get(LISTS + "index.sig")
    need(signed(data, signature), "the security lists have a wrong signature")
    index = json.loads(data)
    here = folder / "index.json"
    if here.exists():
        need(index["version"] >= json.loads(here.read_bytes())["version"], "the security lists are older than the ones here")
    files = {"index.json": data, "index.sig": signature}
    for name, entry in index["files"].items():
        need(NAME.fullmatch(name), f"odd file name {name!r}")
        files[name] = get(LISTS + name)
        need(len(files[name]) == entry["size"] and hashlib.sha256(files[name]).hexdigest() == entry["sha256"], f"{name} doesn't match the index")
    return write(folder, files)


def without_counts(catalog):
    return [{k: v for k, v in p.items() if k not in ("download_count", "recent_download_count")} for p in catalog["packages"]]


def packages(everything):
    folder = ROOT / "packages"
    text = get(SOURCE + "index.json").decode("utf-8")
    for address in WRITTEN:
        text = text.replace(address, HERE)
    catalog = json.loads(text)
    need(catalog.get("packages"), "the package source is empty")
    here = folder / "index.json"
    if not everything and here.exists() and without_counts(json.loads(here.read_bytes())) == without_counts(catalog):
        return False
    # Package Center reads the folder's address, so the page is the catalog itself.
    files = {"index.json": text.encode("utf-8"), "index.html": text.encode("utf-8")}
    for package in catalog["packages"]:
        for address in [package["link"], *package["thumbnail"], *package.get("thumbnail_retina", []), *package.get("snapshot", [])]:
            need(address.startswith(HERE), f"{address} is outside the package source")
            name = address[len(HERE):]
            need(all(NAME.fullmatch(part) for part in name.split("/")), f"odd file name {name!r}")
            if name not in files:
                files[name] = get(SOURCE + name)
        spk = files[package["link"][len(HERE):]]
        need(len(spk) == package["size"] and hashlib.md5(spk).hexdigest() == package["md5"], f"{package['package']} doesn't match the catalog")
    return write(folder, files)


if __name__ == "__main__":
    print("Security lists:", "updated" if lists() else "no change")
    print("Package source:", "updated" if packages("--all" in sys.argv[1:]) else "no change")
