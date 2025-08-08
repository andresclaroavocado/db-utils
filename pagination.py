"""
Pagination utilities for async SQLAlchemy queries.
"""

from typing import TypeVar, Generic, List, Optional, Any
from dataclasses import dataclass

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

T = TypeVar('T')


@dataclass
class PaginationResult(Generic[T]):
    """
    Result container for paginated queries.
    """
    items: List[T]
    page: int
    size: int
    total: Optional[int] = None
    pages: Optional[int] = None
    has_next: Optional[bool] = None
    has_prev: Optional[bool] = None


async def paginate(
    session: AsyncSession,
    model_or_query: Any,
    page: int = 1,
    size: int = 20,
    count_total: bool = True
) -> PaginationResult[Any]:
    """
    Paginate a query with total count.
    
    Args:
        session: Async database session
        model_or_query: Model class or SQLAlchemy query
        page: Page number (1-indexed)
        size: Items per page
        count_total: Whether to count total items (slower but provides pagination info)
        
    Returns:
        PaginationResult with items and pagination metadata
    """
    # Ensure page is at least 1
    page = max(1, page)
    size = max(1, size)
    
    # Build base query
    if hasattr(model_or_query, '__table__'):
        # It's a model class
        query = select(model_or_query)
    else:
        # It's already a query
        query = model_or_query
    
    # Calculate offset
    offset = (page - 1) * size
    
    # Get items
    items_query = query.offset(offset).limit(size)
    result = await session.execute(items_query)
    items = result.scalars().all()
    
    # Count total if requested
    total = None
    pages = None
    has_next = None
    has_prev = None
    
    if count_total:
        # Create count query
        if hasattr(model_or_query, '__table__'):
            count_query = select(func.count()).select_from(model_or_query)
        else:
            # For complex queries, wrap in subquery
            subquery = query.subquery()
            count_query = select(func.count()).select_from(subquery)
        
        count_result = await session.execute(count_query)
        total = count_result.scalar()
        
        # Calculate pagination metadata
        if total is not None:
            pages = (total + size - 1) // size  # Ceiling division
            has_next = page < pages
            has_prev = page > 1
    else:
        # We can still determine has_next by checking if we got a full page
        has_next = len(items) == size
        has_prev = page > 1
    
    return PaginationResult(
        items=items,
        page=page,
        size=size,
        total=total,
        pages=pages,
        has_next=has_next,
        has_prev=has_prev
    )


async def paginate_fast(
    session: AsyncSession,
    model_or_query: Any,
    page: int = 1,
    size: int = 20
) -> PaginationResult[Any]:
    """
    Fast pagination without total count.
    
    This is faster than paginate() as it doesn't count total items,
    but provides less pagination metadata.
    
    Args:
        session: Async database session
        model_or_query: Model class or SQLAlchemy query  
        page: Page number (1-indexed)
        size: Items per page
        
    Returns:
        PaginationResult with items and basic pagination info
    """
    return await paginate(
        session=session,
        model_or_query=model_or_query,
        page=page,
        size=size,
        count_total=False
    )