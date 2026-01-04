"""Logging configuration for goodbye_blink."""

import logging
import sys

# Create logger
logger = logging.getLogger("goodbye_blink")


def setup_logging(verbose: bool = False, debug: bool = False):
    """Configure logging level and format.

    Args:
        verbose: Show info-level messages
        debug: Show debug-level messages (implies verbose)
    """
    if debug:
        level = logging.DEBUG
    elif verbose:
        level = logging.INFO
    else:
        level = logging.WARNING

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

    logger.handlers.clear()
    logger.addHandler(handler)
    logger.setLevel(level)
