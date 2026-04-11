import os
from pathlib import Path
from unittest.mock import patch
from lil_agents.shell_env import find_binary, build_process_env


def test_find_binary_in_path(tmp_path):
    fake_bin = tmp_path / "goose"
    fake_bin.write_text("#!/bin/sh\n")
    fake_bin.chmod(0o755)
    with patch.dict(os.environ, {"PATH": str(tmp_path)}):
        result = find_binary("goose")
    assert result == str(fake_bin)


def test_find_binary_not_found():
    with patch.dict(os.environ, {"PATH": "/nonexistent"}):
        result = find_binary("totally_fake_binary_xyz")
    assert result is None


def test_find_binary_hardcoded_paths(tmp_path):
    local_bin = tmp_path / ".local" / "bin"
    local_bin.mkdir(parents=True)
    fake_bin = local_bin / "goose"
    fake_bin.write_text("#!/bin/sh\n")
    fake_bin.chmod(0o755)
    with patch.dict(os.environ, {"PATH": "/nonexistent"}), \
         patch("lil_agents.shell_env.EXTRA_SEARCH_PATHS", [str(local_bin)]):
        result = find_binary("goose")
    assert result == str(fake_bin)


def test_build_process_env():
    env = build_process_env()
    assert "PATH" in env
    assert env.get("TERM") == "dumb"
