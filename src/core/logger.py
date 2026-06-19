import atexit
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_summary_handler: '_SessionSummaryHandler | None' = None


class _SessionSummaryHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self._problems: list[str] = []

    def emit(self, record: logging.LogRecord):
        if record.levelno >= logging.WARNING:
            self._problems.append(self.format(record))

    def write_summary(self, log_path: str):
        if not self._problems:
            return
        sep = '=' * 60
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f'\n{sep}\nSESSION SUMMARY — PROBLEMS TO REVIEW\n{sep}\n')
            for line in self._problems:
                f.write(line + '\n')
            f.write(f'{sep}\n')


def flush_session_summary(log_path: str):
    if _summary_handler is not None:
        _summary_handler.write_summary(log_path)


def setup_logger(log_path: str = 'app.log', level: str = 'info') -> logging.Logger:
    global _summary_handler

    logger = logging.getLogger('autoclick')
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    fmt = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    fh = RotatingFileHandler(log_path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding='utf-8')
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    _summary_handler = _SessionSummaryHandler()
    _summary_handler.setFormatter(fmt)
    logger.addHandler(_summary_handler)

    atexit.register(flush_session_summary, log_path)

    return logger
