import logging
from typing import Callable
from pynput import keyboard

logger = logging.getLogger('autoclick.hotkeys')


class HotkeyManager:
    def __init__(self):
        self._bindings: dict[str, Callable] = {}
        self._listener: keyboard.GlobalHotKeys | None = None

    def register(self, key: str, callback: Callable):
        self._bindings[key] = callback
        logger.debug(f"Hotkey registered: {key!r}")

    def start(self):
        if not self._bindings:
            return
        self._listener = keyboard.GlobalHotKeys(self._bindings)
        self._listener.start()
        logger.info(f"Hotkeys active: {list(self._bindings.keys())}")

    def stop(self):
        if self._listener:
            self._listener.stop()
            self._listener = None
