import json
from pathlib import Path

from utils import config as config_mod


def _isolate_config(monkeypatch, tmp_path: Path) -> Path:
    cfg_path = tmp_path / "config.json"
    monkeypatch.setattr(config_mod, "PROJECT_ROOT", str(tmp_path))
    if hasattr(config_mod, "CONFIG_PATH"):
        monkeypatch.setattr(config_mod, "CONFIG_PATH", str(cfg_path))
    return cfg_path


def test_config_version_and_alias():
    assert config_mod.APP_VERSION == "3.10.0"
    assert config_mod.update_config is config_mod.save_config
    assert config_mod.DEFAULT_CONFIG["monitor_bot_session_gap_seconds"] == 60


def test_get_config_creates_defaults_when_missing(tmp_path, monkeypatch):
    cfg_path = _isolate_config(monkeypatch, tmp_path)
    assert not cfg_path.exists()

    cfg = config_mod.get_config()
    assert cfg_path.exists()
    assert cfg == config_mod.DEFAULT_CONFIG

    # Mutating returned dict must not mutate DEFAULT_CONFIG
    cfg["max_concurrent_downloads"] = 99
    assert config_mod.DEFAULT_CONFIG["max_concurrent_downloads"] != 99


def test_save_and_reload_roundtrip_is_atomic(tmp_path, monkeypatch):
    cfg_path = _isolate_config(monkeypatch, tmp_path)

    payload = {
        "max_concurrent_downloads": 5,
        "download_dir": str(tmp_path / "dl"),
        "media_types": ["photo", "audio", "voice"],
    }
    assert config_mod.save_config(payload) is True
    assert cfg_path.exists()

    # No leftover temporary files from atomic os.replace write
    remaining = [p.name for p in tmp_path.iterdir()]
    assert remaining == ["config.json"]

    reloaded = config_mod.get_config()
    assert reloaded["max_concurrent_downloads"] == 5
    assert reloaded["download_dir"] == str(tmp_path / "dl")
    assert reloaded["media_types"] == ["photo", "audio", "voice"]
    # Omitted keys fall back to defaults
    assert reloaded["chunk_size_kb"] == config_mod.DEFAULT_CONFIG["chunk_size_kb"]
    assert (
        reloaded["monitor_bot_session_gap_seconds"]
        == config_mod.DEFAULT_CONFIG["monitor_bot_session_gap_seconds"]
    )


def test_corrupt_json_falls_back_to_defaults(tmp_path, monkeypatch):
    cfg_path = _isolate_config(monkeypatch, tmp_path)
    cfg_path.write_text("{not valid json!!!", encoding="utf-8")

    cfg = config_mod.get_config()
    assert cfg == config_mod.DEFAULT_CONFIG


def test_partial_json_merges_over_defaults(tmp_path, monkeypatch):
    cfg_path = _isolate_config(monkeypatch, tmp_path)
    cfg_path.write_text(json.dumps({"enable_gallery": False}), encoding="utf-8")

    cfg = config_mod.get_config()
    assert cfg["enable_gallery"] is False
    assert cfg["chunk_size_kb"] == config_mod.DEFAULT_CONFIG["chunk_size_kb"]
