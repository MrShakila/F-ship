"""Flavor env files must not leak into each other."""

import os

from fship.core import config


def test_missing_key_not_inherited_from_other_flavor(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APPIDANDROID", raising=False)
    (tmp_path / ".env.prod").write_text('APPIDANDROID="1:1:android:prod"\n')
    (tmp_path / ".env.qa").write_text("OTHER=1\n")

    config.load_env_file()  # all files, like validate
    assert os.environ["APPIDANDROID"] == "1:1:android:prod"

    config.load_env_file("qa")
    assert "APPIDANDROID" not in os.environ

    config.load_env_file("prod")
    assert os.environ["APPIDANDROID"] == "1:1:android:prod"
    for k in list(config._LOADED_KEYS):
        os.environ.pop(k, None)
    config._LOADED_KEYS.clear()
