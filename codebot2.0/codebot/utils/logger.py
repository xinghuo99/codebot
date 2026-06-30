"""Structured logging with Rich support and daily log files."""

import logging
import sys
from datetime import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler

_console = Console()
_logger: Optional[logging.Logger] = None
_log_file: Optional[Path] = None


def setup_logger(
    name: str = "codebot",
    level: int = logging.INFO,
    log_dir: Optional[Path] = None,
) -> logging.Logger:
    """Configure and return the application logger with daily log file.

    Log files are stored as: <log_dir>/YYYY-MM-DD.log
    """
    global _logger, _log_file

    if _logger is not None:
        return _logger

    _logger = logging.getLogger(name)
    _logger.setLevel(level)
    _logger.handlers.clear()

    # Rich console handler - 只输出 WARNING 及以上级别
    # INFO 及以下级别由 output 模块负责美观打印
    rich_handler = RichHandler(
        console=_console,
        show_time=True,
        show_path=False,
        rich_tracebacks=True,
        tracebacks_show_locals=True,
    )
    rich_handler.setLevel(logging.WARNING)
    rich_handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(rich_handler)

    # Daily file handler: log_dir/YYYY-MM-DD.log
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        _log_file = log_dir / f"{today}.log"
        file_handler = RotatingFileHandler(
            str(_log_file),
            maxBytes=50 * 1024 * 1024,  # 50MB per day
            backupCount=30,  # Keep 30 days
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s"
            )
        )
        _logger.addHandler(file_handler)
        _logger.info(f"Log file: {_log_file}")

    return _logger


def get_logger() -> logging.Logger:
    """Get the configured logger, creating a default one if needed."""
    global _logger
    if _logger is None:
        return setup_logger()
    return _logger


def get_log_file() -> Optional[Path]:
    """Get the current log file path."""
    return _log_file


def get_console() -> Console:
    return _console