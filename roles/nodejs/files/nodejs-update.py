#!/usr/bin/python3
"""Install verified Node.js releases and track their cooldown locally."""

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import urlopen

DIST = "https://nodejs.org/dist"
KEYRING_URL = (
    "https://raw.githubusercontent.com/nodejs/release-keys/main/"
    "gpg-only-active-keys/pubring.kbx"
)
CONFIG = Path("/etc/nodejs-updater/settings.json")
ROOT = Path("/opt/nodejs")
STATE = Path("/var/lib/nodejs-updater")
VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", re.ASCII)


def version_parts(version):
    match = VERSION.fullmatch(version)
    if not match:
        raise ValueError(f"Not a stable Node.js version: {version}")
    return tuple(map(int, match.groups()))


def download(url, dest, max_bytes=None):
    with urlopen(url, timeout=30) as source:
        if urlsplit(source.geturl())[:2] != urlsplit(url)[:2]:
            raise ValueError(f"Refusing a cross-origin download for {url}")
        with dest.open("wb") as target:
            if max_bytes is None:
                shutil.copyfileobj(source, target)
            else:
                data = source.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise ValueError(f"Download exceeds the allowed size for {url}")
                target.write(data)


def refresh_keyring():
    cached = STATE / "release-keys.kbx"
    try:
        with tempfile.TemporaryDirectory(prefix=".keyring-", dir=STATE) as work:
            candidate = Path(work) / cached.name
            download(KEYRING_URL, candidate, max_bytes=1024 * 1024)
            keys = subprocess.check_output(
                ["/usr/bin/gpg", "--no-options", "--batch", "--homedir", work,
                 "--no-default-keyring", "--keyring", str(candidate),
                 "--with-colons", "--list-keys"],
                text=True, stderr=subprocess.PIPE, timeout=15,
            )
            if not any(line.startswith("pub:") for line in keys.splitlines()):
                raise ValueError("Upstream release keyring contains no public keys")
            candidate.replace(cached)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        if not cached.is_file():
            raise ValueError(f"Unable to refresh Node.js signing keys and no cached keyring exists: {error}") from error
        print(f"Unable to refresh Node.js signing keys; using cached keyring: {error}", file=sys.stderr)
    return cached


def release_archive(version, arch):
    return f"node-{version}-linux-{arch}.tar.xz"


def release_digest(version, archive, keyring):
    with tempfile.TemporaryDirectory() as work:
        manifest = Path(work) / "SHASUMS256.txt"
        signature = manifest.with_suffix(".txt.sig")
        download(f"{DIST}/{version}/{manifest.name}", manifest)
        download(f"{DIST}/{version}/{signature.name}", signature)
        subprocess.run(
            ["/usr/bin/gpgv", "--homedir", work, "--keyring", str(keyring),
             str(signature), str(manifest)],
            check=True,
        )
        matches = re.findall(rf"^([a-f0-9]{{64}})  {re.escape(archive)}$", manifest.read_text(), re.M)
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one signed checksum for {archive}")
        return matches[0]


def current_version():
    link = ROOT / "current"
    return str(link.readlink()) if link.is_symlink() else None


def switch_link(name, target):
    temporary = ROOT / f".{name}.new"
    temporary.unlink(missing_ok=True)
    temporary.symlink_to(target)
    temporary.replace(ROOT / name)


def install(version, archive, digest):
    previous = current_version()
    destination = ROOT / version
    if destination.exists():
        raise ValueError(f"{destination} already exists; inspect it before retrying")
    with tempfile.TemporaryDirectory(prefix=".stage-", dir=ROOT) as work:
        work = Path(work)
        bundle = work / archive
        download(f"{DIST}/{version}/{archive}", bundle)
        with bundle.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if actual != digest:
            raise ValueError(f"Checksum mismatch for {archive}")
        with tarfile.open(bundle, "r:xz") as tar:
            tar.extractall(work, filter="data")
        staged = work / archive.removesuffix(".tar.xz")
        staged.rename(destination)
        try:
            installed = subprocess.check_output(
                [destination / "bin/node", "--version"], text=True, timeout=10,
                user="nobody", group="nogroup", extra_groups=[], cwd="/",
                env={"PATH": "/usr/bin:/bin"},
            ).strip()
            if installed != version:
                raise ValueError(f"Node.js smoke test expected {version}, got {installed}")
            if previous:
                switch_link("previous", previous)
            switch_link("current", version)
        except Exception:
            shutil.rmtree(destination)
            raise
    print(f"Activated Node.js {version}")


def save_observations(path, observations):
    new = path.with_suffix(".new")
    new.write_text(json.dumps(observations) + "\n")
    new.replace(path)


def update(settings, installed):
    if not installed or version_parts(installed)[0] != settings["major"]:
        raise ValueError("Run Ansible to install a pinned release of the configured major first")
    with urlopen(f"{DIST}/index.json", timeout=30) as response:
        releases = json.load(response)
    versions = sorted({entry["version"] for entry in releases
                       if VERSION.fullmatch(entry["version"])
                       and version_parts(entry["version"])[0] == settings["major"]
                       and version_parts(entry["version"]) > version_parts(installed)},
                      key=version_parts, reverse=True)
    if not versions:
        print("No newer Node.js release in the configured major")
        return
    keyring = refresh_keyring()
    state_file = STATE / "observed.json"
    observations = json.loads(state_file.read_text()) if state_file.exists() else {}
    eligible = None
    for version in versions:
        archive = release_archive(version, settings["arch"])
        digest = release_digest(version, archive, keyring)
        now = int(time.time())
        record = observations.get(version)
        if record is None:
            record = observations[version] = {"sha256": digest, "first_seen": now}
            save_observations(state_file, observations)
        if record["sha256"] != digest:
            raise ValueError(f"Signed checksum changed for {version}; refusing to update")
        if now - record["first_seen"] >= settings["cooldown_days"] * 86400:
            eligible = (version, archive, digest)
            break
    if eligible:
        install(*eligible)
    else:
        print("No newer eligible Node.js release")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", metavar="VERSION", help="install a pinned release without the timer cooldown")
    args = parser.parse_args()
    settings = json.loads(CONFIG.read_text())
    with (STATE / "update.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        installed = current_version()
        if args.bootstrap:
            version = args.bootstrap
            if version_parts(version)[0] != settings["major"]:
                raise ValueError("Bootstrap version must match the configured major")
            if installed and version_parts(installed) >= version_parts(version):
                if version_parts(installed)[0] != settings["major"]:
                    raise ValueError("Refusing an automatic downgrade to an older major")
                print(f"Node.js {installed} is already installed")
                return
            archive = release_archive(version, settings["arch"])
            install(version, archive, release_digest(version, archive, refresh_keyring()))
        else:
            update(settings, installed)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        sys.exit(f"Node.js update failed: {error}")
