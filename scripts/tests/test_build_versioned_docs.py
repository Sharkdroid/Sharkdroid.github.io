"""Tests for the pure helpers in build_versioned_docs.py (no git or builds)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_versioned_docs as bvd  # noqa: E402


def test_select_versions_from_pypi_releases():
    file = [{"yanked": False}]
    releases = {
        "3.8.3": file,
        "3.9.1": file,
        "3.9.2": [{"yanked": True}],
        "3.10.0": file,
        "3.10.1": file,
        "3.11.0rc1": file,
        "3.11.0": [],
    }
    assert bvd.select_versions(releases, "3.9.1", {"3.10.0"}) == ["3.10.1", "3.9.1"]
    assert bvd.select_versions(releases, None, set()) == ["3.10.1", "3.10.0", "3.9.1", "3.8.3"]


def test_versions_sort_numerically():
    labels = ["3.9.1", "3.10.1", "3.10.0"]
    assert sorted(labels, key=bvd.version_key, reverse=True) == ["3.10.1", "3.10.0", "3.9.1"]


def test_redirects_point_into_latest(tmp_path):
    latest = tmp_path / "latest"
    (latest / "getting-started").mkdir(parents=True)
    (latest / "index.html").write_text("home")
    (latest / "getting-started" / "index.html").write_text("page")
    (latest / "404.html").write_text("missing")
    (tmp_path / "3.9.1").mkdir()

    assert bvd.write_redirects(tmp_path, ["3.9.1"]) == 2
    assert 'url=latest/"' in (tmp_path / "index.html").read_text()
    assert "url=../latest/getting-started/" in (tmp_path / "getting-started" / "index.html").read_text()
    assert not (tmp_path / "404.html").exists()
