"""Application logging configuration."""

import logging
from logging.handlers import RotatingFileHandler

from config.settings import settings


def setup_logger(
    name: str = "smart_data_processing",
) -> logging.Logger:
    """
    Configure and return an application logger.

    Logging is written to:
    - Console
    - logs/app.log

    Existing handlers are reused to prevent
    duplicate logging during application reloads.
    """

    settings.ensure_runtime_directories()

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    log_level = getattr(
        logging,
        settings.log_level.upper(),
        logging.INFO,
    )

    logger.setLevel(log_level)

    logger.propagate = False

    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()

    console_handler.setLevel(log_level)

    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        filename=settings.log_file_path,
        maxBytes=settings.log_max_bytes,
        backupCount=settings.log_backup_count,
        encoding="utf-8",
    )

    file_handler.setLevel(log_level)

    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    logger.addHandler(file_handler)

    return logger


logger = setup_logger()
