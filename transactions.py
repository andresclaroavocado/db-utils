"""
Transaction helpers and retry logic for async SQLAlchemy.
"""

import asyncio
import logging
from typing import TypeVar, Callable, Any, Optional, Type, Tuple
from functools import wraps

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

T = TypeVar('T')

logger = logging.getLogger(__name__)


async def with_transaction(
    session: AsyncSession,
    func: Callable[..., T],
    *args,
    **kwargs
) -> T:
    """
    Execute a function within a transaction with automatic rollback on error.
    
    Args:
        session: Async database session
        func: Async function to execute
        *args: Positional arguments for func
        **kwargs: Keyword arguments for func
        
    Returns:
        Return value of func
        
    Raises:
        Exception: Re-raises any exception from func after rollback
    """
    try:
        result = await func(session, *args, **kwargs)
        await session.commit()
        return result
    except Exception:
        await session.rollback()
        raise


def retry_on_error(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (SQLAlchemyError,)
):
    """
    Decorator to retry async functions on specific exceptions.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries (seconds)
        backoff_factor: Factor to multiply delay after each retry
        exceptions: Tuple of exception types to retry on
        
    Example:
        @retry_on_error(max_retries=3, delay=0.5)
        async def create_user(session, user_data):
            # This will be retried up to 3 times on SQLAlchemyError
            user = User(**user_data)
            session.add(user)
            await session.commit()
            return user
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        # Last attempt, re-raise the exception
                        logger.error(
                            f"Function {func.__name__} failed after {max_retries} retries. "
                            f"Last error: {str(e)}"
                        )
                        raise
                    
                    # Log retry attempt
                    logger.warning(
                        f"Function {func.__name__} failed on attempt {attempt + 1}/{max_retries + 1}. "
                        f"Retrying in {current_delay}s. Error: {str(e)}"
                    )
                    
                    # Wait before retry
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff_factor
                
                except Exception:
                    # Non-retryable exception, re-raise immediately
                    raise
            
            # This should never be reached, but just in case
            if last_exception:
                raise last_exception
            
        return wrapper
    return decorator


class TransactionManager:
    """
    Context manager for handling transactions with automatic retry logic.
    """
    
    def __init__(
        self,
        session: AsyncSession,
        max_retries: int = 3,
        delay: float = 1.0,
        backoff_factor: float = 2.0
    ):
        self.session = session
        self.max_retries = max_retries
        self.delay = delay
        self.backoff_factor = backoff_factor
        self._in_transaction = False
    
    async def __aenter__(self):
        self._in_transaction = True
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            # Success case
            await self.session.commit()
        else:
            # Error case
            await self.session.rollback()
        self._in_transaction = False
    
    async def execute_with_retry(
        self,
        func: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """
        Execute a function with retry logic within this transaction.
        """
        if not self._in_transaction:
            raise RuntimeError("execute_with_retry can only be called within transaction context")
        
        @retry_on_error(
            max_retries=self.max_retries,
            delay=self.delay,
            backoff_factor=self.backoff_factor
        )
        async def _execute():
            return await func(self.session, *args, **kwargs)
        
        return await _execute()