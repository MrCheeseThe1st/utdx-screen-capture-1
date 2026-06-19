import sys
import time
sys.path.insert(0, 'src')
from unittest.mock import MagicMock, patch
from PIL import Image

def _make_engine():
    from core.engine import ScanEngine
    config = MagicMock()
    config.get_settings.return_value = {
        'adaptive_poll_fast_ms': 50,
        'adaptive_poll_slow_ms': 500,
        'adaptive_idle_threshold_seconds': 5,
        'watchdog_timeout_seconds': 2,
        'click_delay_ms': 0,
        'min_click_interval_ms': 0,
    }
    config.get_rules.return_value = []
    ocr = MagicMock()
    ocr.full_text.return_value = ''
    ocr.find_text_center.return_value = None
    clicker = MagicMock()
    clicker.click.return_value = True
    return ScanEngine(config, ocr, clicker)

def test_initial_state_not_running():
    engine = _make_engine()
    state = engine.get_state()
    assert state.running is False
    assert state.paused is False

def test_set_window():
    engine = _make_engine()
    engine.set_window(12345)
    assert engine.get_state().window_hwnd == 12345

def test_start_sets_running():
    engine = _make_engine()
    engine.start()
    time.sleep(0.1)
    assert engine.get_state().running is True
    engine.stop()

def test_pause_resume_toggles():
    engine = _make_engine()
    engine.start()
    time.sleep(0.05)
    engine.pause_resume()
    assert engine.get_state().paused is True
    engine.pause_resume()
    assert engine.get_state().paused is False
    engine.stop()

def test_stop_sets_not_running():
    engine = _make_engine()
    engine.start()
    time.sleep(0.05)
    engine.stop()
    time.sleep(0.1)
    assert engine.get_state().running is False

def test_on_state_change_callback():
    engine = _make_engine()
    fired = []
    engine.on_state_change(lambda s: fired.append(s))
    engine.set_window(99)
    assert len(fired) >= 1
