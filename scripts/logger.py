"""
Centralized logging utility for YouTube Automation system.
Provides consistent logging across all scripts with file and console output.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from pathlib import Path
from typing import Optional
import json
import threading
import asyncio
import websockets
from websockets.sync.client import connect


def setup_logger(
    name: str,
    render_dir: Optional[Path] = None,
    level: int = logging.DEBUG
) -> logging.Logger:
    """
    Set up a logger with console and optional file output.
    
    Args:
        name: Logger name (usually __name__ from calling module)
        render_dir: Optional path to render directory for file logging
        level: Logging level (default: DEBUG)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Prevent duplicate handlers
    if logger.handlers:
        return logger
    
    import sys
    # Console handler with colored output
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler (if render directory provided)
    if render_dir:
        log_dir = render_dir / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / 'generation.log'
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    
    # WebSocket Handler (Fire and Forget)
    try:
        ws_handler = WebSocketHandler("ws://localhost:8765")
        ws_handler.setLevel(logging.INFO)
        # Use a simpler format for JSON payload construction
        logger.addHandler(ws_handler)
    except Exception:
        # Fail silently if server not running or import fails
        pass
        
    return logger


class WebSocketHandler(logging.Handler):
    """
    Custom logging handler that sends logs to a WebSocket server.
    Uses a queue and a single worker thread to ensure logs are sent in order.
    """
    def __init__(self, url):
        super().__init__()
        self.url = url
        import queue
        self.queue = queue.Queue()
        self.worker = threading.Thread(target=self._worker, daemon=True)
        self.worker.start()
        
    def emit(self, record):
        try:
            # Format message
            log_entry = {
                "timestamp": datetime.fromtimestamp(record.created).strftime('%H:%M:%S'),
                "level": record.levelname,
                "name": record.name,
                "message": record.getMessage()
            }
            self.queue.put(json.dumps(log_entry))
        except Exception:
            self.handleError(record)
            
    def _worker(self):
        """Worker thread that sends messages sequentially."""
        while True:
            try:
                message = self.queue.get()
                self._send(message)
                self.queue.task_done()
            except Exception:
                # Keep worker alive
                pass

    def _send(self, message):
        try:
            # Using synchronous connect
            with connect(self.url) as websocket:
                websocket.send(message)
        except Exception:
            # Server likely down, ignore
            pass


class GenerationLogger:
    """
    Context-aware logger for video generation pipeline.
    Tracks generation ID and provides structured logging.
    """
    
    def __init__(self, generation_id: str, render_dir: Path):
        self.generation_id = generation_id
        self.render_dir = render_dir
        self.logger = setup_logger(f'gen.{generation_id}', render_dir)
        self.start_time = datetime.now()
        
    def info(self, message: str, step: Optional[str] = None):
        prefix = f'[{step}] ' if step else ''
        self.logger.info(f'{prefix}{message}')
        
    def debug(self, message: str, step: Optional[str] = None):
        prefix = f'[{step}] ' if step else ''
        self.logger.debug(f'{prefix}{message}')
        
    def warning(self, message: str, step: Optional[str] = None):
        prefix = f'[{step}] ' if step else ''
        self.logger.warning(f'{prefix}{message}')
        
    def error(self, message: str, step: Optional[str] = None, exc_info: bool = False):
        prefix = f'[{step}] ' if step else ''
        self.logger.error(f'{prefix}{message}', exc_info=exc_info)
        
    def step_start(self, step: str):
        self.info(f'Starting {step}...', step='PIPELINE')
        
    def step_complete(self, step: str, duration_seconds: Optional[float] = None):
        duration_str = f' ({duration_seconds:.1f}s)' if duration_seconds else ''
        self.info(f'Completed {step}{duration_str}', step='PIPELINE')
        
    def step_failed(self, step: str, error: str, will_retry: bool = False):
        retry_str = ' - will retry' if will_retry else ''
        self.error(f'Failed {step}: {error}{retry_str}', step='PIPELINE')
        
    def generation_complete(self):
        duration = (datetime.now() - self.start_time).total_seconds()
        self.info(f'Generation complete! Total time: {duration:.1f}s', step='DONE')


# Convenience function for quick logging
def get_logger(name: str = 'yt-automation') -> logging.Logger:
    """Get or create a simple console logger."""
    return setup_logger(name)
