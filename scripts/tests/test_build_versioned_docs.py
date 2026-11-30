"""Tests for the pure helpers in build_versioned_docs.py (no git or builds)."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_versioned_docs as bvd  # noqa: E402


def project(pattern):
    return bvd.ProjectConfig("p", "f", re.compile(pattern), None, None, {})


def test_label_from_synthesis_footer():
    p = project(r"synthesized-for:\s*([0-9][0-9.]*)")
    assert p.label_from_text("text\n<!-- synthesized-for: 3.10.1 -->\n") == "3.10.1"
    assert p.label_from_text("no footer") is None


def test_label_from_properdocs_extra():
    p = project(r'docs_version:\s*"?([0-9][0-9.]*)')
    assert p.label_from_text('extra:\n  docs_version: "0.4.8"\n') == "0.4.8"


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
