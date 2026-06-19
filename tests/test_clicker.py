import sys
sys.path.insert(0, 'src')
from unittest.mock import MagicMock, patch, call
from PIL import Image

def _make_images(changed: bool):
    img_a = Image.new('RGB', (100, 100), color=(255, 0, 0))
    img_b = Image.new('RGB', (100, 100), color=(0, 255, 0)) if changed else img_a.copy()
    return img_a, img_b

def test_click_returns_true_when_screen_changes():
    from core.clicker import Clicker
    img_before, img_after = _make_images(changed=True)
    calls = [img_before, img_after]
    capture = MagicMock(side_effect=calls)

    with patch('pynput.mouse.Controller') as MockCtrl:
        clicker = Clicker(min_interval_ms=0, verify_delay_ms=0)
        clicker._mouse = MockCtrl()
        result = clicker.click(10, 20, capture)

    assert result is True

def test_click_retries_and_returns_false_when_no_change():
    from core.clicker import Clicker
    img, _ = _make_images(changed=False)
    capture = MagicMock(return_value=img)

    with patch('pynput.mouse.Controller') as MockCtrl:
        clicker = Clicker(min_interval_ms=0, verify_delay_ms=0)
        clicker._mouse = MockCtrl()
        result = clicker.click(10, 20, capture)

    assert result is False

def test_click_min_interval_respected():
    import time
    from core.clicker import Clicker
    img_before, img_after = _make_images(changed=True)
    capture = MagicMock(side_effect=[img_before, img_after])

    with patch('pynput.mouse.Controller') as MockCtrl:
        clicker = Clicker(min_interval_ms=100, verify_delay_ms=0)
        clicker._mouse = MockCtrl()
        clicker._last_click_time = time.time()
        t0 = time.time()
        clicker.click(10, 20, capture)
        elapsed_ms = (time.time() - t0) * 1000

    assert elapsed_ms >= 90  # allow slight timing variance
