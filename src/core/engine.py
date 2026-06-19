import hashlib
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional
from PIL import Image

from .config import Config
from .ocr import OCREngine
from .rules import RuleEngine
from .clicker import Clicker
from .window import capture_window, get_window_rect, is_window_valid

logger = logging.getLogger('autoclick.engine')


@dataclass
class EngineState:
    running: bool = False
    paused: bool = False
    window_hwnd: Optional[int] = None
    last_action: Optional[str] = None
    session_clicks: int = 0
    session_warnings: int = 0


class ScanEngine:
    def __init__(self, config: Config, ocr: OCREngine, clicker: Clicker):
        self._config = config
        self._ocr = ocr
        self._clicker = clicker
        self._rule_engine = RuleEngine(ocr)
        self._state = EngineState()
        self._lock = threading.RLock()
        self._scan_thread: Optional[threading.Thread] = None
        self._watchdog_thread: Optional[threading.Thread] = None
        self._heartbeat: float = time.time()
        self._last_hash: Optional[str] = None
        self._last_change_time: float = time.time()
        self._rule_last_fired: dict[str, float] = {}
        self._action_callbacks: list[Callable[[str], None]] = []
        self._state_callbacks: list[Callable[[EngineState], None]] = []

    # ── public API ────────────────────────────────────────────────────────────

    def on_action(self, cb: Callable[[str], None]):
        self._action_callbacks.append(cb)

    def on_state_change(self, cb: Callable[[EngineState], None]):
        self._state_callbacks.append(cb)

    def set_window(self, hwnd: int):
        with self._lock:
            self._state.window_hwnd = hwnd
        logger.info(f"Target window set: hwnd={hwnd}")
        self._notify_state()

    def start(self):
        with self._lock:
            if self._state.running:
                return
            self._state.running = True
            self._state.paused = False
        self._heartbeat = time.time()
        self._scan_thread = threading.Thread(target=self._scan_loop, daemon=True, name='scan')
        self._watchdog_thread = threading.Thread(target=self._watchdog_loop, daemon=True, name='watchdog')
        self._scan_thread.start()
        self._watchdog_thread.start()
        logger.info("Engine started")
        self._notify_state()

    def pause_resume(self):
        with self._lock:
            self._state.paused = not self._state.paused
            paused = self._state.paused
        logger.info(f"Engine {'paused' if paused else 'resumed'}")
        self._notify_state()

    def stop(self):
        with self._lock:
            self._state.running = False
        logger.info("Engine stopped")
        self._notify_state()

    def get_state(self) -> EngineState:
        with self._lock:
            s = self._state
            return EngineState(
                running=s.running,
                paused=s.paused,
                window_hwnd=s.window_hwnd,
                last_action=s.last_action,
                session_clicks=s.session_clicks,
                session_warnings=s.session_warnings,
            )

    # ── internals ─────────────────────────────────────────────────────────────

    def _notify_state(self):
        snap = self.get_state()
        for cb in self._state_callbacks:
            try:
                cb(snap)
            except Exception:
                pass

    def _notify_action(self, msg: str):
        with self._lock:
            self._state.last_action = msg
            self._state.session_clicks += 1
        for cb in self._action_callbacks:
            try:
                cb(msg)
            except Exception:
                pass
        self._notify_state()

    def _scan_loop(self):
        s = self._config.get_settings()
        fast = s['adaptive_poll_fast_ms'] / 1000
        slow = s['adaptive_poll_slow_ms'] / 1000
        idle_thresh = s['adaptive_idle_threshold_seconds']

        while self._state.running:
            self._heartbeat = time.time()

            if self._state.paused:
                time.sleep(0.1)
                continue

            hwnd = self._state.window_hwnd
            if not hwnd or not is_window_valid(hwnd):
                if hwnd:
                    logger.warning("Target window is no longer valid")
                time.sleep(1.0)
                continue

            image = capture_window(hwnd)
            if image is None:
                time.sleep(0.5)
                continue

            img_hash = hashlib.md5(image.tobytes()).hexdigest()

            if img_hash == self._last_hash:
                idle = time.time() - self._last_change_time
                time.sleep(slow if idle > idle_thresh else fast)
                continue

            self._last_hash = img_hash
            self._last_change_time = time.time()

            rules = self._config.get_rules()
            try:
                matched = self._rule_engine.evaluate(image, rules)
            except Exception as e:
                logger.error(f"Rule evaluation error: {e}")
                time.sleep(fast)
                continue

            if matched:
                self._fire_rule(matched, image, hwnd)
            else:
                excerpt = self._ocr.full_text(image)[:200]
                logger.warning(f"Screen changed but no rule matched. OCR excerpt: {excerpt!r}")
                with self._lock:
                    self._state.session_warnings += 1
                self._notify_state()

            time.sleep(fast)

    def _fire_rule(self, rule: dict, image: Image.Image, hwnd: int):
        name = rule.get('name', 'unnamed')
        cooldown = rule.get('cooldown_seconds', 0)

        if cooldown and (time.time() - self._rule_last_fired.get(name, 0)) < cooldown:
            return

        action = rule['action']
        delay_ms = action.get('delay_ms', 0)
        click_text = action['click_text']

        if delay_ms:
            time.sleep(delay_ms / 1000)

        fresh = capture_window(hwnd)
        if fresh is None:
            return

        rel = self._ocr.find_text_center(fresh, click_text)
        if rel is None:
            logger.warning(f"Rule '{name}': text '{click_text}' not found for clicking")
            return

        rect = get_window_rect(hwnd)
        abs_x = rect[0] + rel[0]
        abs_y = rect[1] + rel[1]

        def do_capture() -> Optional[Image.Image]:
            return capture_window(hwnd)

        success = self._clicker.click(abs_x, abs_y, do_capture)
        if success:
            self._rule_last_fired[name] = time.time()
            self._notify_action(f"Rule '{name}': clicked '{click_text}' at ({abs_x},{abs_y})")
        else:
            with self._lock:
                self._state.session_warnings += 1
            self._notify_state()

    def _watchdog_loop(self):
        timeout = self._config.get_settings()['watchdog_timeout_seconds']
        while self._state.running:
            time.sleep(timeout)
            if self._state.running and not self._state.paused:
                elapsed = time.time() - self._heartbeat
                if elapsed > timeout * 2:
                    logger.error(
                        f"Scan loop frozen for {elapsed:.0f}s — restarting scan thread"
                    )
                    self._scan_thread = threading.Thread(
                        target=self._scan_loop, daemon=True, name='scan-restart'
                    )
                    self._scan_thread.start()
