import logging
import sys


def configure_logging(log_level: str) -> logging.Logger:
    logger = logging.getLogger("brand_analysis_assistant")
    logger.setLevel(log_level.upper())

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    logger.propagate = False
    return logger

