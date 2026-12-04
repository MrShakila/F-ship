"""Unit tests for bundled script runner."""

import pytest

from fship.errors import ValidationError
from fship.operations import scripts
from fship.operations.scripts import SCRIPTS, SCRIPTS_DIR, run_script


def test_every_command_has_a_bundled_file():
    for command, filename in SCRIPTS.items():
        assert (SCRIPTS_DIR / filename).exists(), f"{command}: {filename} missing"


def test_shell_scripts_do_not_depend_on_project_scripts_dir():
    for f in ("bind_firebase.sh", "rename_project.sh"):
        text = (SCRIPTS_DIR / f).read_text()
        assert "dart run scripts/" not in text
    assert 'root="$(pwd)"' in (SCRIPTS_DIR / "pull_api_log.sh").read_text()


def test_requires_flutter_project(tmp_path):
    with pytest.raises(ValidationError):
        run_script("envs", [], root=tmp_path)


def test_unknown_command(tmp_path):
    with pytest.raises(ValidationError):
        run_script("nope", [], root=tmp_path)


def test_create_api_uses_project_package_name(tmp_path, monkeypatch):
    (tmp_path / "pubspec.yaml").write_text("name: my_shop\n")
    seen = {}

    def fake_run(cmd, cwd, env):
        seen["text"] = open(cmd[2]).read()
        return 0

    monkeypatch.setattr(scripts, "_run", fake_run)
    assert run_script("api", [], root=tmp_path) == 0
    assert "package:my_shop/" in seen["text"]
    assert "lead_management_app" not in seen["text"]
    assert not (tmp_path / ".dart_tool" / "fship").exists()
