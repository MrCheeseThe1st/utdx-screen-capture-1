import json
import threading
from pathlib import Path
from typing import Callable

DEFAULT_SETTINGS: dict = {
    "version": 1,
    "active_profile": "default",
    "hotkey_pause_resume": "\\",
    "ocr_scale": 2,
    "ocr_threshold": 128,
    "ocr_confidence_threshold": 60.0,
    "tesseract_psm": 6,
    "tesseract_oem": 3,
    "click_delay_ms": 500,
    "min_click_interval_ms": 500,
    "watchdog_timeout_seconds": 10,
    "adaptive_poll_fast_ms": 100,
    "adaptive_poll_slow_ms": 2000,
    "adaptive_idle_threshold_seconds": 30,
    "log_level": "info",
    "tesseract_path": "C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
}


class Config:
    def __init__(self, settings_path: Path, rules_dir: Path):
        self._settings_path = settings_path
        self._rules_dir = rules_dir
        self._settings: dict = {}
        self._rules: dict = {}
        self._lock = threading.RLock()
        self._reload_callbacks: list[Callable] = []
        self._load_settings()
        self._load_active_rules()

    # ── settings ──────────────────────────────────────────────────────────────

    def _load_settings(self):
        if not self._settings_path.exists():
            self._settings = DEFAULT_SETTINGS.copy()
            self._settings_path.write_text(json.dumps(DEFAULT_SETTINGS, indent=2), encoding='utf-8')
        else:
            raw = json.loads(self._settings_path.read_text(encoding='utf-8'))
            self._settings = {**DEFAULT_SETTINGS, **raw}

    def get_settings(self) -> dict:
        with self._lock:
            return self._settings.copy()

    # ── rules ─────────────────────────────────────────────────────────────────

    def _load_active_rules(self):
        profile = self._settings.get('active_profile', 'default')
        path = self._rules_dir / f'{profile}.json'
        if not path.exists():
            raise FileNotFoundError(f'Rules profile not found: {path}')
        data = json.loads(path.read_text(encoding='utf-8'))
        self._validate_rules(data)
        self._rules = data

    @staticmethod
    def _validate_rules(data: dict):
        if 'rules' not in data:
            raise ValueError("Rules file must contain a 'rules' list")
        for rule in data['rules']:
            for key in ('name', 'conditions', 'action'):
                if key not in rule:
                    raise ValueError(f"Rule missing required field '{key}': {rule}")
            if 'click_text' not in rule['action']:
                raise ValueError(f"Rule action missing 'click_text': {rule}")

    def get_rules(self) -> list[dict]:
        with self._lock:
            return list(self._rules.get('rules', []))

    def get_profile_name(self) -> str:
        with self._lock:
            active = self._settings.get('active_profile', 'default')
            return self._rules.get('profile_name', active)

    def reload_rules(self):
        with self._lock:
            self._load_active_rules()
        for cb in self._reload_callbacks:
            cb()

    def switch_profile(self, profile_filename: str):
        with self._lock:
            self._settings['active_profile'] = profile_filename
            self._settings_path.write_text(json.dumps(self._settings, indent=2), encoding='utf-8')
            self._load_active_rules()
        for cb in self._reload_callbacks:
            cb()

    def list_profiles(self) -> list[dict]:
        result = []
        for f in sorted(self._rules_dir.glob('*.json')):
            try:
                data = json.loads(f.read_text(encoding='utf-8'))
                result.append({'filename': f.stem, 'display_name': data.get('profile_name', f.stem)})
            except Exception:
                pass
        return result

    def on_rules_reload(self, callback: Callable):
        self._reload_callbacks.append(callback)
