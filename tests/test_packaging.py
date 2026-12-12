"""Build the source distribution, then try its wheel outside the checkout."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manual_build_only():
    workflow = (ROOT / ".github/workflows/release.yml").read_text()
    assert "workflow_dispatch:" in workflow and "contents: read" in workflow
    assert 'tags: ["v*"]' in workflow
    assert "uv build" in workflow and "upload-artifact@" in workflow
    for text in ("secrets.", "publish", "twine", "gh release", "contents: write"):
        assert text not in workflow


def test_installed_wheel(tmp_path):
    def run(*args):
        return subprocess.run(
            args, cwd=tmp_path, text=True, check=True, stdout=subprocess.PIPE
        ).stdout

    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    dist = tmp_path / "dist"
    run("uv", "build", str(ROOT), "--out-dir", str(dist))
    assert (dist / f"compute_commons-{version}.tar.gz").is_file()
    (wheel,) = dist.glob("*.whl")
    env = tmp_path / "clean"
    run("uv", "venv", "--python", sys.executable, str(env))
    run("uv", "pip", "install", "--python", str(env / "bin/python"), "--no-index", str(wheel))
    cli = str(env / "bin/compute-commons")
    assert "check-fit" in run(cli, "--help")
    output = run(
        cli,
        "check-fit",
        "--node",
        str(ROOT / "fixtures/nodes/mac-studio-m2.json"),
        "--workload",
        str(ROOT / "fixtures/workloads/inference-llama3-8b.json"),
        "--json",
    )
    assert json.loads(output)["selected_node_id"] == "mac-studio-m2"


def test_project_metadata():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["version"]
    assert project["license"] == "AGPL-3.0-only"
    assert project["scripts"]["compute-commons"] == "compute_commons.cli:main"
