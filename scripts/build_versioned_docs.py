#!/usr/bin/env python3
"""Build every ProperDocs wiki, with a version dropdown where configured.

Run from the repository root (deploy.yml does this):

    python scripts/build_versioned_docs.py --out combined-site/wiki

For each project listed in wiki/versions.yml this writes:

    <out>/<project>/<version>/   one full site per docs version
    <out>/<project>/latest/      copy of the newest version
    <out>/<project>/versions.json  read by Material's version selector
    <out>/<project>/<page>/      redirects from the old unversioned URLs

Older versions come from docs/<project>/<version> git tags, which

    python scripts/build_versioned_docs.py --tag

moves to HEAD after each deploy from main (see wiki/versions.yml). Each old
version is fetched at depth 1, so a shallow checkout is enough. Wikis that have a properdocs.yml but are not listed are built as before,
without versions.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import yaml
from packaging.version import InvalidVersion, Version

REPO_ROOT = Path(__file__).resolve().parent.parent
WIKI_DIR = REPO_ROOT / "wiki"
CONFIG_FILE = WIKI_DIR / "versions.yml"
OVERRIDES_DIR = WIKI_DIR / "_version-overrides"
WRAPPER_NAME = "_versioned_properdocs.yml"
LATEST = "latest"
WORKTREE = "WORKTREE"  # sentinel ref: build from the checked-out files


def log(msg: str) -> None:
    print(f"[versioned-docs] {msg}", flush=True)


def git(*args: str, binary: bool = False):
    out = subprocess.run(
        ["git", *args], cwd=REPO_ROOT, check=True, capture_output=True
    ).stdout
    return out if binary else out.decode()


def short(ref: str) -> str:
    return "working tree" if ref == WORKTREE else ref[:7]


def version_key(label: str):
    try:
        return (1, Version(label))
    except InvalidVersion:
        return (0, label)


@dataclass
class ProjectConfig:
    name: str
    label_file: str
    label_pattern: re.Pattern
    package: str | None
    min_version: str | None
    pins: dict[str, str]

    @property
    def path(self) -> str:
        return f"wiki/{self.name}"

    def label_from_text(self, text: str) -> str | None:
        m = self.label_pattern.search(text)
        return m.group(1).rstrip(".") if m else None


def load_config() -> tuple[str, dict[str, ProjectConfig]]:
    raw = yaml.safe_load(CONFIG_FILE.read_text()) or {}
    projects = {}
    for name, cfg in (raw.get("projects") or {}).items():
        projects[name] = ProjectConfig(
            name=name,
            label_file=cfg["label_file"],
            label_pattern=re.compile(cfg["label_pattern"]),
            package=cfg.get("package"),
            min_version=str(cfg["min_version"]) if cfg.get("min_version") else None,
            pins={str(k): str(v) for k, v in (cfg.get("pins") or {}).items()},
        )
    return raw.get("site_url", "").rstrip("/"), projects


TAG_PREFIX = "docs"  # tags look like docs/<project>/<version>


def tag_name(project: ProjectConfig, label: str) -> str:
    return f"{TAG_PREFIX}/{project.name}/{label}"


def current_label(project: ProjectConfig) -> str:
    path = REPO_ROOT / project.path / project.label_file
    label = project.label_from_text(path.read_text()) if path.exists() else None
    if label is None:
        raise SystemExit(f"{project.name}: no version label in {project.path}/{project.label_file}")
    return label


def remote_tags(project: ProjectConfig) -> dict[str, str]:
    """Version label -> commit, from the docs/<project>/* tags on origin.

    Uses ls-remote, so it works on a shallow (depth 1) checkout.
    """
    prefix = f"refs/tags/{TAG_PREFIX}/{project.name}/"
    tags: dict[str, str] = {}
    for line in git("ls-remote", "--tags", "origin", f"{prefix}*").splitlines():
        sha, ref = line.split("\t")
        if ref.endswith("^{}"):  # peeled annotated tag: prefer the commit
            tags[ref[len(prefix):-3]] = sha
        else:
            tags.setdefault(ref[len(prefix):], sha)
    return tags


def fetch_commit(sha: str) -> str:
    """Make one commit available locally without fetching history."""
    try:
        return git("rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}").strip()
    except subprocess.CalledProcessError:
        git("fetch", "--quiet", "--no-tags", "--depth=1", "origin", sha)
        return git("rev-parse", "--verify", "FETCH_HEAD^{commit}").strip()


def discover_versions(project: ProjectConfig) -> dict[str, str]:
    """Map each docs version to the ref it is built from.

    - The checked-out files are always the current version.
    - Older versions are the docs/<project>/<version> tags that the deploy
      workflow moves to main after each deploy, so a version's tag stays on
      the last commit that carried its label.
    - Pins (full or abbreviated SHAs) fill in or override versions.
    Each older commit is fetched at depth 1, so no full history is needed.
    """
    current = current_label(project)
    found = remote_tags(project)
    found.update(project.pins)

    if project.min_version:
        floor = version_key(project.min_version)
        found = {k: v for k, v in found.items() if version_key(k) >= floor}

    versions = {current: WORKTREE}
    for label, ref in found.items():
        if label != current:
            versions[label] = fetch_commit(ref)
    return dict(sorted(versions.items(), key=lambda kv: version_key(kv[0]), reverse=True))


def tag_current(projects: dict[str, ProjectConfig], push: bool) -> None:
    """Point docs/<project>/<current version> at HEAD and create tags for pins.

    Run after a successful deploy from main. Moving the current version's tag
    forward on every deploy means that when the label changes, the previous
    version's tag is left on the last commit that had it.
    """
    head = git("rev-parse", "HEAD").strip()
    refspecs = []
    for project in projects.values():
        existing = remote_tags(project)
        wanted = {current_label(project): head}
        for label, ref in project.pins.items():
            if label not in existing:
                wanted.setdefault(label, ref)
        for label, ref in wanted.items():
            name = tag_name(project, label)
            if existing.get(label) == ref:
                continue
            sha = fetch_commit(ref) if ref != head else head
            git("tag", "-f", name, sha)
            refspecs.append(f"+refs/tags/{name}:refs/tags/{name}")
            log(f"tag {name} -> {sha[:7]}")
    if refspecs and push:
        git("push", "origin", *refspecs)
    elif not refspecs:
        log("tags already up to date")


def export_tree(project: ProjectConfig, ref: str, dest: Path) -> Path:
    """Put the project's files as of `ref` in dest and return the project dir."""
    if ref == WORKTREE:
        src = REPO_ROOT / project.path
        target = dest / project.name
        shutil.copytree(src, target, ignore=shutil.ignore_patterns("site"))
        return target
    data = git("archive", "--format=tar", ref, project.path, binary=True)
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    return dest / project.path


def write_wrapper(project_dir: Path, site_url: str, site_dir: Path) -> Path:
    """Config that inherits the wiki's own config and adds the version selector.

    Done here instead of in each properdocs.yml so that old snapshots, whose
    config predates the dropdown, get it too.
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
    versions = discover_versions(project)
    log(f"{project.name}: " + ", ".join(f"{v} ({short(r)})" for v, r in versions.items()))

    project_out = out / project.name
    if project_out.exists():
        shutil.rmtree(project_out)
    project_out.mkdir(parents=True)

    pip_install("-r", str(REPO_ROOT / project.path / "requirements.txt"))

    labels = list(versions)
    newest = labels[0]
    # Oldest first, so the environment ends on the current package version.
    for label in reversed(labels):
        ref = versions[label]
        if project.package:
            pip_install(f"{project.package}=={label}")
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = export_tree(project, ref, Path(tmp))
            url = f"{site_url}/wiki/{project.name}/{label}/"
            config = write_wrapper(project_dir, url, project_out / label)
            log(f"{project.name} {label}: building from {short(ref)}")
            properdocs_build(config, project_dir)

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
    parser.add_argument("--out", type=Path, help="output dir, e.g. combined-site/wiki")
    parser.add_argument(
        "--tag",
        action="store_true",
        help="instead of building, move each wiki's current-version tag to HEAD and push it",
    )
    parser.add_argument("--no-push", action="store_true", help="with --tag: create tags locally only")
    parser.add_argument("--only", help="build just this project")
    args = parser.parse_args()
    site_url, projects = load_config()
    if args.tag:
        tag_current(projects, push=not args.no_push)
        return
    if args.out is None:
        parser.error("--out is required unless --tag is given")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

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
