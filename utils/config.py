import json
import os
import tempfile
import threading

from utils.auth import PROJECT_ROOT

APP_VERSION = "3.10.0"

DEFAULT_CONFIG = {
    "download_dir": "./downloads",
    "media_types": ["photo", "video", "document", "audio", "voice", "sticker"],
    "chunk_size_kb": 1024,
    "max_concurrent_downloads": 3,
    "max_download_speed_kbps": 0,
    "file_name_template": "{chat_id}_{message_id}_{date}_{filename}",
    "filter_min_size_mb": 0,
    "filter_max_size_mb": 0,
    "filter_after_date": "",
    "filter_before_date": "",
    "filter_filename_regex": "",
    "filter_caption_regex": "",
    "filter_allowed_extensions": [],
    "monitored_chats": [],
    "enable_gallery": True,
    "cloud_upload_enabled": False,
    "cloud_delete_local_after_upload": False,
    "cloud_rclone_remote": "",
    "cloud_remote_path": "telegram-dl/backups",
    "tg_mirror_enabled": False,
    "tg_mirror_target": "",
    "monitor_date_organization": "none",
    "monitor_bot_session_grouping": True,
    "monitor_bot_session_gap_seconds": 60,
}

_config_lock = threading.Lock()


def _config_path() -> str:
    return os.path.join(PROJECT_ROOT, "config.json")


def save_config(new_config: dict) -> bool:
    """Atomically writes configuration to config.json with thread safety."""
    config_path = _config_path()
    config_dir = os.path.dirname(config_path) or "."
    tmp_path = None
    with _config_lock:
        try:
            os.makedirs(config_dir, exist_ok=True)
            fd, tmp_path = tempfile.mkstemp(
                prefix=".config_", suffix=".tmp", dir=config_dir
            )
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                json.dump(new_config, tmp_file, indent=2, ensure_ascii=False)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_path, config_path)
            return True
        except Exception:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            return False


update_config = save_config


def get_config() -> dict:
    """Reads configuration from config.json, merging over DEFAULT_CONFIG."""
    config_path = _config_path()
    with _config_lock:
        if not os.path.exists(config_path):
            need_create = True
        else:
            need_create = False
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    user_config = json.load(f)
                if not isinstance(user_config, dict):
                    return DEFAULT_CONFIG.copy()
                merged = DEFAULT_CONFIG.copy()
                merged.update(user_config)
                return merged
            except Exception:
                return DEFAULT_CONFIG.copy()
    if need_create:
        defaults = DEFAULT_CONFIG.copy()
        save_config(defaults)
        return defaults
