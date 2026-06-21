import logging
import subprocess
import threading
from pathlib import Path
from typing import Optional
import pystray
from pystray import MenuItem as Item, Menu

from ui.icons import get_icon
from ui.picker import WindowPicker
from core.engine import ScanEngine, EngineState
from core.config import Config

logger = logging.getLogger('autoclick.tray')


class SystemTray:
    def __init__(
        self,
        engine: ScanEngine,
        config: Config,
        settings_path: Path,
        rules_dir: Path,
        log_path: Path,
    ):
        self._engine = engine
        self._config = config
        self._settings_path = settings_path
        self._rules_dir = rules_dir
        self._log_path = log_path
        self._icon: Optional[pystray.Icon] = None
        self._state: EngineState = EngineState()

        engine.on_state_change(self._on_state_change)
        engine.on_action(self._on_action)

    # ── engine callbacks ──────────────────────────────────────────────────────

    def _on_state_change(self, state: EngineState):
        self._state = state
        if self._icon:
            self._icon.icon = get_icon(self._status_key())
            self._icon.update_menu()

    def _on_action(self, msg: str):
        if self._icon:
            short = msg[:60]
            self._icon.title = f"AutoClick | {short}"

    # ── helpers ───────────────────────────────────────────────────────────────

    def _status_key(self) -> str:
        if not self._state.running:
            return 'idle'
        return 'paused' if self._state.paused else 'running'

    def _status_label(self) -> str:
        return {'idle': 'Idle', 'running': 'Running ✓', 'paused': 'Paused ⏸', 'error': 'Error ✗'}.get(
            self._status_key(), 'Unknown'
        )

    def _last_label(self) -> str:
        a = self._state.last_action
        if not a:
            return "Last: None"
        return f"Last: {a[:50]}"

    def _session_label(self) -> str:
        return f"Session: {self._state.session_clicks} clicks, {self._state.session_warnings} warnings"

    # ── menu ──────────────────────────────────────────────────────────────────

    def _build_menu(self) -> Menu:
        running = self._state.running
        paused = self._state.paused

        profiles = self._config.list_profiles()
        active = self._config.get_settings().get('active_profile', '')

        def _make_switch(fn):
            def _switch(icon, item):
                try:
                    self._config.switch_profile(fn)
                except Exception as e:
                    logger.error(f"Failed to switch profile to '{fn}': {e}")
            return _switch

        profile_items = []
        for p in profiles:
            fname = p['filename']
            display = ('✓ ' if fname == active else '  ') + p['display_name']
            profile_items.append(Item(display, _make_switch(fname)))

        profile_items += [
            Menu.SEPARATOR,
            Item("New Profile...", self._new_profile),
            Item("Duplicate Current...", self._duplicate_profile),
        ]

        return Menu(
            Item(f"Status: {self._status_label()}", None, enabled=False),
            Item(self._last_label(), None, enabled=False),
            Item(self._session_label(), None, enabled=False),
            Menu.SEPARATOR,
            Item(
                "Pause" if (running and not paused) else "Resume",
                self._toggle_pause,
            ),
            Item("Stop", self._stop, enabled=running),
            Item("Pick Window...", self._pick_window),
            Menu.SEPARATOR,
            Item("Switch Profile", Menu(*profile_items)),
            Menu.SEPARATOR,
            Item("Open Rules File", self._open_rules),
            Item("Open Settings", self._open_settings),
            Item("Open Log", self._open_log),
            Menu.SEPARATOR,
            Item("Exit", self._exit),
        )

    # ── menu actions ──────────────────────────────────────────────────────────

    def _toggle_pause(self, icon, item):
        if not self._state.running:
            self._engine.start()
        else:
            self._engine.pause_resume()

    def _stop(self, icon, item):
        self._engine.stop()

    def _pick_window(self, icon, item):
        def on_select(win_info):
            self._engine.set_window(win_info.handle)
            logger.info(f"Window selected via picker: '{win_info.title}' hwnd={win_info.handle}")

        WindowPicker.open_in_thread(on_select)

    def _open_rules(self, icon, item):
        active = self._config.get_settings().get('active_profile', 'default')
        path = self._rules_dir / f"{active}.json"
        subprocess.Popen(['notepad.exe', str(path)])

    def _open_settings(self, icon, item):
        subprocess.Popen(['notepad.exe', str(self._settings_path)])

    def _open_log(self, icon, item):
        subprocess.Popen(['notepad.exe', str(self._log_path)])

    def _new_profile(self, icon, item):
        import json
        i = 1
        while (self._rules_dir / f"profile_{i}.json").exists():
            i += 1
        path = self._rules_dir / f"profile_{i}.json"
        path.write_text(json.dumps({
            "profile_name": f"New Profile {i}",
            "version": 1,
            "rules": []
        }, indent=2), encoding='utf-8')
        subprocess.Popen(['notepad.exe', str(path)])

    def _duplicate_profile(self, icon, item):
        import json
        active = self._config.get_settings().get('active_profile', 'default')
        src = self._rules_dir / f"{active}.json"
        data = json.loads(src.read_text(encoding='utf-8'))
        data['profile_name'] = data.get('profile_name', active) + ' (Copy)'
        i = 1
        while (self._rules_dir / f"{active}_copy_{i}.json").exists():
            i += 1
        dest = self._rules_dir / f"{active}_copy_{i}.json"
        dest.write_text(json.dumps(data, indent=2), encoding='utf-8')
        subprocess.Popen(['notepad.exe', str(dest)])

    def _exit(self, icon, item):
        self._engine.stop()
        icon.stop()

    # ── run ───────────────────────────────────────────────────────────────────

    def run(self):
        self._icon = pystray.Icon(
            name="autoclick",
            icon=get_icon('idle'),
            title="AutoClick | Idle",
            menu=pystray.Menu(lambda: self._build_menu()),
        )
        self._icon.run()
