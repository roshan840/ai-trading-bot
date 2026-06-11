import os
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(level=logging.INFO, log_dir="logs"):
    """Sets up console and rotating file logging."""
    os.makedirs(log_dir, exist_ok=True)
    
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    formatter = logging.Formatter(log_format)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Clean previous handlers
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
        
    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    root_logger.addHandler(console_handler)
    
    # File Handler (10 MB size, 5 backup counts)
    log_file = os.path.join(log_dir, "trading_bot.log")
    file_handler = RotatingFileHandler(log_file, maxBytes=10 * 1024 * 1024, backupCount=5)
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    root_logger.addHandler(file_handler)
    
    # Silence third-party verbose logs
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("websockets").setLevel(logging.WARNING)
    
    logging.info("Logging infrastructure initialized successfully.")
