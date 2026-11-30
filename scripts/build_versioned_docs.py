#!/usr/bin/env python3
"""Build every ProperDocs wiki, with a version dropdown where configured.

Run from the repository root (deploy.yml does this):

    python scripts/build_versioned_docs.py --out combined-site/wiki

For each project listed in wiki/versions.yml this writes:

    <out>/<project>/<version>/   one full site per version
    <out>/<project>/latest/      copy of the newest version
    <out>/<project>/versions.json  read by Material's version selector
    <out>/<project>/<page>/      redirects from the old unversioned URLs

The versions are the project's package releases on PyPI (newer than
`min_version`). Every version is built from the checked-out pages; when
`install` is true the package is pinned to that version first, so the
mkdocstrings API reference matches it. No git history is needed.

Wikis that have a properdocs.yml but are not listed are built as before,
without versions.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import yaml
from packaging.version import InvalidVersion, Version

REPO_ROOT = Path(__file__).resolve().parent.parent
WIKI_DIR = REPO_ROOT / "wiki"
CONFIG_FILE = WIKI_DIR / "versions.yml"
OVERRIDES_DIR = WIKI_DIR / "_version-overrides"
WRAPPER_NAME = "_versioned_properdocs.yml"
LATEST = "latest"
PYPI_URL = "https://pypi.org/pypi/{package}/json"


def log(msg: str) -> None:
    print(f"[versioned-docs] {msg}", flush=True)


def version_key(label: str):
    try:
        return (1, Version(label))
    except InvalidVersion:
        return (0, label)


@dataclass
class ProjectConfig:
    name: str
    package: str
    install: bool
    min_version: str | None
    exclude: set[str]

    @property
    def path(self) -> Path:
        return WIKI_DIR / self.name


def load_config() -> tuple[str, dict[str, ProjectConfig]]:
    raw = yaml.safe_load(CONFIG_FILE.read_text()) or {}
    projects = {}
    for name, cfg in (raw.get("projects") or {}).items():
        projects[name] = ProjectConfig(
            name=name,
            package=cfg["package"],
            install=bool(cfg.get("install", False)),
            min_version=str(cfg["min_version"]) if cfg.get("min_version") else None,
            exclude={str(v) for v in cfg.get("exclude") or []},
        )
    return raw.get("site_url", "").rstrip("/"), projects


def select_versions(releases: dict, min_version: str | None, exclude: set[str]) -> list[str]:
    """Release versions from PyPI JSON, newest first.

    Skips pre-releases, releases whose files were all yanked (or that have
    no files), anything below min_version, and anything in exclude.
    """
    floor = Version(min_version) if min_version else None
    picked = []
    for label, files in releases.items():
        try:
            v = Version(label)
        except InvalidVersion:
            continue
        if v.is_prerelease or label in exclude or (floor and v < floor):
            continue
        if not files or all(f.get("yanked") for f in files):
            continue
        picked.append(label)
    return sorted(picked, key=version_key, reverse=True)


def pypi_versions(project: ProjectConfig) -> list[str]:
    url = PYPI_URL.format(package=project.package)
    with urllib.request.urlopen(url, timeout=30) as resp:
        releases = json.load(resp)["releases"]
    versions = select_versions(releases, project.min_version, project.exclude)
    if not versions:
        raise SystemExit(f"{project.name}: no releases of {project.package} on PyPI to list")
    return versions


def write_wrapper(project_dir: Path, site_url: str, site_dir: Path) -> Path:
    """Config that inherits the wiki's own config and adds the version selector.

    Each version needs its own site_url and site_dir, so these are set here
    instead of in the wiki's properdocs.yml.
    """
    wrapper = {
        "INHERIT": "properdocs.yml",
        "site_url": site_url,
        "site_dir": str(site_dir),
        "extra": {"version": {"provider": "mike", "default": LATEST}},
        "theme": {"custom_dir": str(OVERRIDES_DIR)},
    }
    path = project_dir / WRAPPER_NAME
    path.write_text(yaml.safe_dump(wrapper, sort_keys=False))
    return path


def pip_install(*args: str) -> None:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], check=True)


def properdocs_build(config: Path, cwd: Path) -> None:
    subprocess.run(["properdocs", "build", "-f", str(config)], cwd=cwd, check=True)


def redirect_page(target: str) -> str:
    t = html.escape(target, quote=True)
    js = json.dumps(target)
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
        f"<title>Redirecting</title>\n<link rel=\"canonical\" href=\"{t}\">\n"
        f"<meta http-equiv=\"refresh\" content=\"0; url={t}\">\n"
        f"<script>location.replace({js} + location.search + location.hash)</script>\n"
        f"</head><body><a href=\"{t}\">Redirecting to {t}</a></body></html>\n"
    )


def write_redirects(project_out: Path, versions: list[str]) -> int:
    """Send the old unversioned URLs (e.g. /getting-started/) to latest/."""
    latest = project_out / LATEST
    reserved = set(versions) | {LATEST}
    count = 0
    for page in latest.rglob("*.html"):
        rel = page.relative_to(latest)
        if rel.parts[0] in reserved or rel.name == "404.html":
            continue
        dest = project_out / rel
        if dest.exists():
            continue
        target = os.path.relpath(page, dest.parent).replace(os.sep, "/")
        if target.endswith("/index.html"):
            target = target[: -len("index.html")]
        elif target == "index.html":
            target = "./"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(redirect_page(target))
        count += 1
    return count


def build_versioned(project: ProjectConfig, site_url: str, out: Path) -> None:
    labels = pypi_versions(project)
    log(f"{project.name}: {project.package} versions {', '.join(labels)}")

    project_out = out / project.name
    if project_out.exists():
        shutil.rmtree(project_out)
    project_out.mkdir(parents=True)

    pip_install("-r", str(project.path / "requirements.txt"))

    built = []
    # Oldest first, so the environment ends on the newest package version.
    for label in reversed(labels):
        try:
            if project.install:
                pip_install(f"{project.package}=={label}")
            with tempfile.TemporaryDirectory() as tmp:
                project_dir = Path(tmp) / project.name
                shutil.copytree(project.path, project_dir, ignore=shutil.ignore_patterns("site"))
                url = f"{site_url}/wiki/{project.name}/{label}/"
                config = write_wrapper(project_dir, url, project_out / label)
                log(f"{project.name} {label}: building")
                properdocs_build(config, project_dir)
            built.append(label)
        except subprocess.CalledProcessError as exc:
            if label == labels[0]:
                raise  # the newest version must build
            # Today's pages may reference API that an old release lacks.
            log(f"WARNING {project.name} {label}: build failed ({exc}); leaving it out")
            shutil.rmtree(project_out / label, ignore_errors=True)

    labels = sorted(built, key=version_key, reverse=True)
    newest = labels[0]
    shutil.copytree(project_out / newest, project_out / LATEST)
    (project_out / "versions.json").write_text(
        json.dumps(
            [
                {"version": v, "title": v, "aliases": [LATEST] if v == newest else []}
                for v in labels
            ],
            indent=2,
        )
        + "\n"
    )
    n = write_redirects(project_out, labels)
    log(f"{project.name}: latest -> {newest}, {n} redirect pages")


def build_plain(project_dir: Path, out: Path) -> None:
    req = project_dir / "requirements.txt"
    pip_install("-r", str(req)) if req.exists() else pip_install("properdocs")
    properdocs_build(project_dir / "properdocs.yml", project_dir)
    dest = out / project_dir.name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(project_dir / "site", dest)
    log(f"{project_dir.name}: built without versions")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="output dir, e.g. combined-site/wiki")
    parser.add_argument("--only", help="build just this project")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    site_url, projects = load_config()
    for config in sorted(WIKI_DIR.glob("*/properdocs.yml")):
        name = config.parent.name
        if args.only and name != args.only:
            continue
        if name in projects:
            build_versioned(projects[name], site_url, out)
        else:
            build_plain(config.parent, out)


if __name__ == "__main__":
    main()
