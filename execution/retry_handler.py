import asyncio
import logging
from typing import Callable, Any

logger = logging.getLogger(__name__)

class RetryHandler:
    @staticmethod
    async def execute_with_retry(func: Callable[..., Any], *args, max_retries: int = 3, initial_delay: float = 1.0, **kwargs) -> Any:
        """
        Executes an asynchronous function with exponential backoff retries.
        """
        delay = initial_delay
        for attempt in range(1, max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Attempt {attempt} failed for {func.__name__}: {e}")
                if attempt == max_retries:
                    logger.error(f"Function {func.__name__} failed permanently after {max_retries} retries.")
                    raise
                await asyncio.sleep(delay)
                delay *= 2.0
