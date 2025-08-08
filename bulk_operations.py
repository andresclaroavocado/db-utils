"""
Bulk operations for async SQLAlchemy.
"""

from typing import List, Dict, Any, Type, Optional, Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, update
from sqlalchemy.dialects.postgresql import insert as pg_insert


async def bulk_insert(
    session: AsyncSession,
    model: Type[Any],
    records: List[Dict[str, Any]],
    return_records: bool = False
) -> Optional[List[Any]]:
    """
    Bulk insert records.
    
    Args:
        session: Async database session
        model: SQLAlchemy model class
        records: List of dictionaries with record data
        return_records: Whether to return inserted records (requires RETURNING support)
        
    Returns:
        List of inserted records if return_records=True, else None
    """
    if not records:
        return [] if return_records else None
    
    stmt = insert(model).values(records)
    
    if return_records:
        # Add RETURNING clause to get inserted records
        stmt = stmt.returning(model)
        result = await session.execute(stmt)
        return result.scalars().all()
    else:
        await session.execute(stmt)
        return None


async def bulk_update(
    session: AsyncSession,
    model: Type[Any], 
    records: List[Dict[str, Any]],
    key_columns: List[str] = None
) -> None:
    """
    Bulk update records.
    
    Args:
        session: Async database session
        model: SQLAlchemy model class
        records: List of dictionaries with record data (must include key columns)
        key_columns: Columns to use for matching (defaults to ['id'])
    """
    if not records:
        return
    
    if key_columns is None:
        key_columns = ['id']
    
    # Build update statement
    stmt = update(model)
    
    # For PostgreSQL, we can use bulk update with values
    await session.execute(stmt, records)


async def bulk_upsert(
    session: AsyncSession,
    model: Type[Any],
    records: List[Dict[str, Any]],
    conflict_columns: List[str],
    update_columns: Optional[List[str]] = None,
    return_records: bool = False
) -> Optional[List[Any]]:
    """
    Bulk upsert (INSERT ... ON CONFLICT) records.
    
    Note: This uses PostgreSQL-specific syntax.
    
    Args:
        session: Async database session
        model: SQLAlchemy model class
        records: List of dictionaries with record data
        conflict_columns: Columns that define uniqueness constraint
        update_columns: Columns to update on conflict (if None, updates all non-key columns)
        return_records: Whether to return upserted records
        
    Returns:
        List of upserted records if return_records=True, else None
    """
    if not records:
        return [] if return_records else None
    
    # Use PostgreSQL-specific INSERT with ON CONFLICT
    stmt = pg_insert(model).values(records)
    
    # Define what to do on conflict
    if update_columns is None:
        # Update all columns except the conflict columns
        all_columns = [c.name for c in model.__table__.columns]
        update_columns = [c for c in all_columns if c not in conflict_columns]
    
    # Create update dictionary for ON CONFLICT DO UPDATE
    update_dict = {col: stmt.excluded[col] for col in update_columns}
    
    stmt = stmt.on_conflict_do_update(
        index_elements=conflict_columns,
        set_=update_dict
    )
    
    if return_records:
        stmt = stmt.returning(model)
        result = await session.execute(stmt)
        return result.scalars().all()
    else:
        await session.execute(stmt)
        return None