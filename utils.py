"""
General utility functions for async SQLAlchemy models.
"""

from typing import Dict, Any, Type, Optional, List
from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession


def model_to_dict(
    model: Any,
    include_relationships: bool = False,
    exclude_columns: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Convert a SQLAlchemy model instance to a dictionary.
    
    Args:
        model: SQLAlchemy model instance
        include_relationships: Whether to include relationship data
        exclude_columns: List of column names to exclude
        
    Returns:
        Dictionary representation of the model
    """
    if exclude_columns is None:
        exclude_columns = []
    
    result = {}
    
    # Get column data
    for column in model.__table__.columns:
        if column.name in exclude_columns:
            continue
            
        value = getattr(model, column.name)
        
        # Handle special types
        if isinstance(value, datetime):
            value = value.isoformat()
        elif isinstance(value, date):
            value = value.isoformat()
        elif isinstance(value, Decimal):
            value = float(value)
        
        result[column.name] = value
    
    # Include relationships if requested
    if include_relationships:
        mapper = inspect(model.__class__)
        for relationship in mapper.relationships:
            if relationship.key in exclude_columns:
                continue
                
            rel_value = getattr(model, relationship.key)
            
            if rel_value is None:
                result[relationship.key] = None
            elif hasattr(rel_value, '__iter__') and not isinstance(rel_value, (str, bytes)):
                # One-to-many or many-to-many relationship
                result[relationship.key] = [
                    model_to_dict(item, include_relationships=False, exclude_columns=exclude_columns)
                    for item in rel_value
                ]
            else:
                # Many-to-one or one-to-one relationship
                result[relationship.key] = model_to_dict(
                    rel_value, 
                    include_relationships=False, 
                    exclude_columns=exclude_columns
                )
    
    return result


def dict_to_model(
    model_class: Type[Any],
    data: Dict[str, Any],
    exclude_relationships: bool = True
) -> Any:
    """
    Create a model instance from a dictionary.
    
    Args:
        model_class: SQLAlchemy model class
        data: Dictionary with model data
        exclude_relationships: Whether to exclude relationship columns
        
    Returns:
        Model instance
    """
    # Filter data to only include valid columns
    valid_data = {}
    
    for column in model_class.__table__.columns:
        if column.name in data:
            valid_data[column.name] = data[column.name]
    
    # Optionally include relationship data
    if not exclude_relationships:
        mapper = inspect(model_class)
        for relationship in mapper.relationships:
            if relationship.key in data:
                valid_data[relationship.key] = data[relationship.key]
    
    return model_class(**valid_data)


async def get_or_create(
    session: AsyncSession,
    model_class: Type[Any],
    defaults: Optional[Dict[str, Any]] = None,
    **kwargs
) -> tuple[Any, bool]:
    """
    Get an existing record or create a new one.
    
    Args:
        session: Async database session
        model_class: SQLAlchemy model class
        defaults: Default values for creation if record doesn't exist
        **kwargs: Filter criteria for finding existing record
        
    Returns:
        Tuple of (instance, created) where created is True if instance was created
    """
    from sqlalchemy import select
    
    # Try to find existing record
    stmt = select(model_class).filter_by(**kwargs)
    result = await session.execute(stmt)
    instance = result.scalar_one_or_none()
    
    if instance:
        return instance, False
    
    # Create new record
    create_data = kwargs.copy()
    if defaults:
        create_data.update(defaults)
    
    instance = model_class(**create_data)
    session.add(instance)
    await session.flush()  # Get the ID
    
    return instance, True


async def update_or_create(
    session: AsyncSession,
    model_class: Type[Any],
    lookup_fields: Dict[str, Any],
    update_fields: Dict[str, Any]
) -> tuple[Any, bool]:
    """
    Update an existing record or create a new one.
    
    Args:
        session: Async database session
        model_class: SQLAlchemy model class
        lookup_fields: Fields to use for finding existing record
        update_fields: Fields to update/set on the record
        
    Returns:
        Tuple of (instance, created) where created is True if instance was created
    """
    from sqlalchemy import select
    
    # Try to find existing record
    stmt = select(model_class).filter_by(**lookup_fields)
    result = await session.execute(stmt)
    instance = result.scalar_one_or_none()
    
    if instance:
        # Update existing record
        for field, value in update_fields.items():
            setattr(instance, field, value)
        await session.flush()
        return instance, False
    
    # Create new record
    create_data = lookup_fields.copy()
    create_data.update(update_fields)
    
    instance = model_class(**create_data)
    session.add(instance)
    await session.flush()
    
    return instance, True