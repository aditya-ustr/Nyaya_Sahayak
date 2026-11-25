"""Project-wide singleton logger."""

import logging
import os

from orchestration.architecture.singleton import Singleton

__all__ = ["Logger", "logger"]

_LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


class Logger(logging.Logger, metaclass=Singleton):
    """A singleton standard-library logger shared throughout the project."""

    def __init__(self) -> None:
        level_name = os.getenv("LOG_LEVEL", "INFO").strip().upper()
        level = _LOG_LEVELS.get(level_name)
        if level is None:
            raise ValueError(
                "Invalid LOG_LEVEL {!r}; use DEBUG, INFO, WARNING, ERROR, or CRITICAL."
                .format(level_name)
            )

        super().__init__("orchestration", level)
        self.propagate = False

        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))
        self.addHandler(handler)


logger = Logger()
