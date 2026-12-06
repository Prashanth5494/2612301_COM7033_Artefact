# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Application logging (Python logging module, as taught in Week 5).

Rules followed here:
* technical details go to a log file, never to the user's screen
* passwords, MFA codes and case text are never logged
* new line characters are removed from log messages, so a user cannot add a
  fake line to the log by typing a line break into a form field (log injection)
"""

import logging
import os
from logging.handlers import RotatingFileHandler


class SingleLineFilter(logging.Filter):
    """Replace CR and LF in the final message so each event stays on one line."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if "\n" in message or "\r" in message:
            record.msg = message.replace("\r", "\\r").replace("\n", "\\n")
            record.args = None
        return True


def configure_logging(app) -> None:
    log_dir = app.config["LOG_DIR"]
    if not os.path.isabs(log_dir):
        log_dir = os.path.join(app.root_path, os.pardir, log_dir)
    os.makedirs(log_dir, exist_ok=True)

    handler = RotatingFileHandler(
        os.path.join(log_dir, "app.log"), maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
    handler.addFilter(SingleLineFilter())

    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.setLevel(app.config.get("LOG_LEVEL", "INFO"))
    # Do not also print through the root logger (avoids duplicate lines).
    app.logger.propagate = False
