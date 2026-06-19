import ctypes
from typing import NamedTuple, Optional
import mss
import win32gui
from PIL import Image


def set_dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class WindowInfo(NamedTuple):
    handle: int
    title: str


def get_visible_windows() -> list[WindowInfo]:
    results: list[WindowInfo] = []

    def _cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd).strip()
            if title:
                results.append(WindowInfo(handle=hwnd, title=title))

    win32gui.EnumWindows(_cb, None)
    return results


def get_window_rect(hwnd: int) -> tuple[int, int, int, int]:
    return win32gui.GetWindowRect(hwnd)  # (left, top, right, bottom)


def capture_window(hwnd: int) -> Optional[Image.Image]:
    try:
        left, top, right, bottom = get_window_rect(hwnd)
        width, height = right - left, bottom - top
        if width <= 0 or height <= 0:
            return None
        with mss.MSS() as sct:
            mon = {"left": left, "top": top, "width": width, "height": height}
            shot = sct.grab(mon)
            return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    except Exception:
        return None


def capture_window_thumbnail(hwnd: int, size: tuple[int, int] = (200, 150)) -> Optional[Image.Image]:
    img = capture_window(hwnd)
    if img is None:
        return None
    img.thumbnail(size, Image.LANCZOS)
    return img


def is_window_valid(hwnd: int) -> bool:
    if not hwnd:
        return False
    try:
        return bool(win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd))
    except Exception:
        return False
