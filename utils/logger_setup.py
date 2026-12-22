import logging
import os
import sys

from utils.config_reader import ConfigReader


class LoggerManager:
    _main_logger = None

    @staticmethod
    def setup_main_logger(log_dir: str | os.PathLike, file_name: str = "run.log"):
        """Run-wide logger "app": console + <log_dir>/<file_name>. Path comes from the caller."""

        if LoggerManager._main_logger:
            return LoggerManager._main_logger

        log_level_str = ConfigReader.get_value("Logging.Level", "INFO")
        log_level = getattr(logging, log_level_str, logging.INFO)

        logger = logging.getLogger("app")
        logger.setLevel(log_level)
        logger.handlers.clear()  # clean old handlers

        formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # Console
        if ConfigReader.get_value("Logging.ConsoleOutput", True):
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

        # File run.log / run_<worker>.log
        if ConfigReader.get_value("Logging.FileOutput", True):
            os.makedirs(log_dir, exist_ok=True)

            file_handler = logging.FileHandler(
                os.path.join(log_dir, file_name), mode="w", encoding="utf-8"
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        LoggerManager._main_logger = logger
        return logger

    @staticmethod
    def get_test_logger(log_name: str, log_dir: str | os.PathLike):
        """Per-test logger "app.<log_name>" writing to <log_dir>/<log_name>.log."""
        logger = logging.getLogger(f"app.{log_name}")
        logger.propagate = ConfigReader.get_value("Logging.Propagate", True)

        os.makedirs(log_dir, exist_ok=True)

        log_path = os.path.join(log_dir, f"{log_name}.log")

        # clean old handlers
        if logger.handlers:
            logger.handlers.clear()

        file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
        formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        return logger, log_path
