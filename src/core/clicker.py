import hashlib
import logging
import time
from typing import Callable, Optional
from PIL import Image
import pynput.mouse

logger = logging.getLogger('autoclick.clicker')


def _hash(image: Image.Image) -> str:
    return hashlib.md5(image.tobytes()).hexdigest()


class Clicker:
    def __init__(self, min_interval_ms: int = 500, verify_delay_ms: int = 500):
        self._min_interval_ms = min_interval_ms
        self._verify_delay_ms = verify_delay_ms
        self._last_click_time: float = 0.0
        self._mouse = pynput.mouse.Controller()

    def click(self, x: int, y: int, capture_fn: Callable[[], Optional[Image.Image]]) -> bool:
        self._enforce_interval()
        pre = capture_fn()
        pre_hash = _hash(pre) if pre else None

        self._do_click(x, y)
        self._last_click_time = time.time()

        time.sleep(self._verify_delay_ms / 1000)
        post = capture_fn()
        post_hash = _hash(post) if post else None

        if pre_hash and post_hash and pre_hash == post_hash:
            logger.warning(f"No screen change after click at ({x}, {y}), retrying")
            self._do_click(x, y)
            time.sleep(self._verify_delay_ms / 1000)
            retry = capture_fn()
            retry_hash = _hash(retry) if retry else None
            if pre_hash == retry_hash:
                logger.error(
                    f"Click at ({x}, {y}) failed twice with no screen change — "
                    "review SESSION SUMMARY in app.log"
                )
                return False

        return True

    def _do_click(self, x: int, y: int):
        self._mouse.position = (x, y)
        self._mouse.press(pynput.mouse.Button.left)
        self._mouse.release(pynput.mouse.Button.left)

    def _enforce_interval(self):
        elapsed_ms = (time.time() - self._last_click_time) * 1000
        if elapsed_ms < self._min_interval_ms:
            time.sleep((self._min_interval_ms - elapsed_ms) / 1000)
