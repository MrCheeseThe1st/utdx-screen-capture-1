import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, 'src')

def _make_env(tmp):
    settings_path = Path(tmp) / 'settings.json'
    rules_dir = Path(tmp) / 'rules'
    rules_dir.mkdir()
    rule = {
        "profile_name": "Test Profile",
        "version": 1,
        "rules": [
            {
                "name": "r1",
                "conditions": [{"screen_contains": "Hello"}],
                "action": {"click_text": "Hello"}
            }
        ]
    }
    (rules_dir / 'default.json').write_text(json.dumps(rule))
    return settings_path, rules_dir

def test_config_creates_default_settings():
    with tempfile.TemporaryDirectory() as tmp:
        settings_path, rules_dir = _make_env(tmp)
        from core.config import Config
        cfg = Config(settings_path, rules_dir)
        assert settings_path.exists()
        s = cfg.get_settings()
        assert s['active_profile'] == 'default'
        assert s['ocr_scale'] == 2

def test_config_loads_rules():
    with tempfile.TemporaryDirectory() as tmp:
        settings_path, rules_dir = _make_env(tmp)
        from core.config import Config
        cfg = Config(settings_path, rules_dir)
        rules = cfg.get_rules()
        assert len(rules) == 1
        assert rules[0]['name'] == 'r1'

def test_config_profile_name():
    with tempfile.TemporaryDirectory() as tmp:
        settings_path, rules_dir = _make_env(tmp)
        from core.config import Config
        cfg = Config(settings_path, rules_dir)
        assert cfg.get_profile_name() == 'Test Profile'

def test_config_list_profiles():
    with tempfile.TemporaryDirectory() as tmp:
        settings_path, rules_dir = _make_env(tmp)
        extra = {"profile_name": "Second", "version": 1, "rules": []}
        (rules_dir / 'second.json').write_text(json.dumps(extra))
        from core.config import Config
        cfg = Config(settings_path, rules_dir)
        profiles = cfg.list_profiles()
        names = [p['filename'] for p in profiles]
        assert 'default' in names
        assert 'second' in names

def test_config_reload_callback():
    with tempfile.TemporaryDirectory() as tmp:
        settings_path, rules_dir = _make_env(tmp)
        from core.config import Config
        cfg = Config(settings_path, rules_dir)
        fired = []
        cfg.on_rules_reload(lambda: fired.append(1))
        cfg.reload_rules()
        assert len(fired) == 1

def test_config_invalid_rules_raises():
    with tempfile.TemporaryDirectory() as tmp:
        settings_path, rules_dir = _make_env(tmp)
        (rules_dir / 'bad.json').write_text('{"version": 1}')
        from core.config import Config
        cfg = Config(settings_path, rules_dir)
        import pytest
        with pytest.raises(Exception):
            cfg.switch_profile('bad')
