import logging

# set root logger to warning - suppresses noisy third-party library logs

logging.basicConfig(
    level = logging.WARNING,
    format = "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

def get_logger(name: str) -> logging.Logger:
    # our own loggers run at DEBUG - only third party libraries are supressed
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    return logger
