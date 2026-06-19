import sys
sys.path.insert(0, 'src')

def test_set_dpi_aware_does_not_raise():
    from core.window import set_dpi_aware
    set_dpi_aware()  # must not raise

def test_get_visible_windows_returns_list():
    from core.window import get_visible_windows
    windows = get_visible_windows()
    assert isinstance(windows, list)
    assert len(windows) >= 1
    w = windows[0]
    assert hasattr(w, 'handle')
    assert hasattr(w, 'title')
    assert isinstance(w.handle, int)
    assert isinstance(w.title, str)

def test_capture_window_returns_image_or_none():
    from core.window import get_visible_windows, capture_window
    from PIL import Image
    windows = get_visible_windows()
    result = capture_window(windows[0].handle)
    assert result is None or isinstance(result, Image.Image)

def test_capture_thumbnail_size():
    from core.window import get_visible_windows, capture_window_thumbnail
    from PIL import Image
    windows = get_visible_windows()
    for w in windows:
        thumb = capture_window_thumbnail(w.handle, (100, 75))
        if thumb is not None:
            assert thumb.size[0] <= 100
            assert thumb.size[1] <= 75
            break

def test_is_window_valid_with_zero():
    from core.window import is_window_valid
    assert is_window_valid(0) is False
