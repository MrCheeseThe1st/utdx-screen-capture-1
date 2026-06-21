import sys
from pathlib import Path

# Allow running as `python src/main.py` from project root
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))


def main() -> int:
    from core.window import set_dpi_aware
    set_dpi_aware()

    settings_path = BASE_DIR / 'settings.json'
    rules_dir = BASE_DIR / 'rules'
    log_path = BASE_DIR / 'app.log'

    rules_dir.mkdir(exist_ok=True)

    from core.config import Config
    config = Config(settings_path, rules_dir)
    settings = config.get_settings()

    from core.logger import setup_logger
    logger = setup_logger(str(log_path), settings.get('log_level', 'info'))
    logger.info("AutoClick starting")

    from core.ocr import OCREngine
    ocr = OCREngine(
        tesseract_path=settings['tesseract_path'],
        psm=settings['tesseract_psm'],
        oem=settings['tesseract_oem'],
        scale=settings['ocr_scale'],
        threshold=settings['ocr_threshold'],
        confidence_min=settings['ocr_confidence_threshold'],
    )

    from core.clicker import Clicker
    clicker = Clicker(
        min_interval_ms=settings['min_click_interval_ms'],
        verify_delay_ms=settings['click_delay_ms'],
    )

    from core.engine import ScanEngine
    engine = ScanEngine(config, ocr, clicker)

    # File watcher — hot-reload rules on .json change in rules/
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    class _RulesWatcher(FileSystemEventHandler):
        def on_modified(self, event):
            if str(event.src_path).endswith('.json'):
                try:
                    config.reload_rules()
                    logger.info(f"Rules hot-reloaded from {event.src_path}")
                except Exception as e:
                    logger.error(f"Hot-reload failed: {e}")

    observer = Observer()
    observer.schedule(_RulesWatcher(), str(rules_dir), recursive=False)
    observer.start()

    # Global hotkey
    from ui.hotkeys import HotkeyManager
    hotkeys = HotkeyManager()
    hotkey_key = settings.get('hotkey_pause_resume', '\\')
    hotkeys.register(hotkey_key, engine.pause_resume)
    hotkeys.start()

    # System tray (blocks until Exit is clicked)
    from ui.tray import SystemTray
    tray = SystemTray(engine, config, settings_path, rules_dir, log_path)

    try:
        tray.run()
    finally:
        engine.stop()
        observer.stop()
        observer.join()
        hotkeys.stop()
        logger.info("AutoClick stopped cleanly")

    return 0


if __name__ == '__main__':
    sys.exit(main())
