import logging
import tempfile
from pathlib import Path


def _close_logger_handlers(logger):
    for h in list(logger.handlers):
        h.close()
        logger.removeHandler(h)


def test_logger_writes_to_file():
    with tempfile.TemporaryDirectory() as tmp:
        log_path = str(Path(tmp) / "test.log")
        import sys
        if 'core.logger' in sys.modules:
            del sys.modules['core.logger']
        sys.path.insert(0, 'src')
        from core.logger import setup_logger
        logger = setup_logger(log_path, 'info')
        logger.info("hello world")
        assert Path(log_path).exists()
        content = Path(log_path).read_text()
        assert "hello world" in content
        _close_logger_handlers(logger)


def test_session_summary_appended_on_close():
    with tempfile.TemporaryDirectory() as tmp:
        log_path = str(Path(tmp) / "test.log")
        import sys
        sys.path.insert(0, 'src')
        if 'core.logger' in sys.modules:
            del sys.modules['core.logger']
        from core.logger import setup_logger, flush_session_summary
        logger = setup_logger(log_path, 'info')
        logger.warning("test warning")
        logger.error("test error")
        flush_session_summary(log_path)
        content = Path(log_path).read_text()
        assert "SESSION SUMMARY" in content
        assert "test warning" in content
        assert "test error" in content
        assert content.index("SESSION SUMMARY") > content.index("test warning")
        _close_logger_handlers(logger)
