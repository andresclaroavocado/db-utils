# DB-Utils

Async SQLAlchemy utility functions for PostgreSQL - Helper functions for common database operations.

## Features

- 📄 **Pagination**: Fast pagination with and without total counts
- 🔄 **Bulk operations**: Insert, update, and upsert multiple records efficiently
- 🔒 **Transaction helpers**: Automatic retry logic and transaction management
- 🛠️ **Model utilities**: Convert between models and dictionaries
- ⚡ **Performance optimized**: Designed for high-performance async applications

## Installation

```bash
pip install db-utils
```

## Quick Start

```python
import asyncio
from db_core import DatabaseManager
from models import User, Post
from db_utils import paginate, bulk_insert, model_to_dict

async def main():
    db = DatabaseManager("postgresql+asyncpg://user:pass@localhost/db")
    
    async with db.session() as session:
        # Pagination
        result = await paginate(session, User, page=1, size=10)
        print(f"Found {len(result.items)} users, page {result.page} of {result.pages}")
        
        # Bulk operations
        users_data = [
            {"username": "user1", "email": "user1@example.com"},
            {"username": "user2", "email": "user2@example.com"},
        ]
        await bulk_insert(session, User, users_data)
        
        # Model utilities
        user = await session.get(User, 1)
        user_dict = model_to_dict(user, include_relationships=True)

if __name__ == "__main__":
    asyncio.run(main())
```

## Pagination

### Basic Pagination

```python
from db_utils import paginate, paginate_fast

async with db.session() as session:
    # With total count (slower but complete pagination info)
    result = await paginate(session, User, page=1, size=20)
    print(f"Page {result.page} of {result.pages}")
    print(f"Total items: {result.total}")
    print(f"Has next: {result.has_next}")
    
    # Fast pagination without total count (faster)
    result = await paginate_fast(session, User, page=1, size=20)
    print(f"Has next page: {result.has_next}")
```

### Advanced Pagination

```python
from sqlalchemy import select, and_

async with db.session() as session:
    # Paginate custom queries
    query = select(User).where(
        and_(User.is_active == True, User.created_at >= some_date)
    )
    result = await paginate(session, query, page=1, size=10)
    
    # Paginate with joins
    query = select(Post).join(User).where(User.username == "admin")
    result = await paginate(session, query, page=1, size=5)
```

## Bulk Operations

### Bulk Insert

```python
from db_utils import bulk_insert

async with db.session() as session:
    # Basic bulk insert
    users_data = [
        {"username": "alice", "email": "alice@example.com"},
        {"username": "bob", "email": "bob@example.com"},
    ]
    await bulk_insert(session, User, users_data)
    
    # Bulk insert with returned records
    inserted_users = await bulk_insert(
        session, User, users_data, return_records=True
    )
    print(f"Inserted {len(inserted_users)} users")
```

### Bulk Update

```python
from db_utils import bulk_update

async with db.session() as session:
    # Bulk update by ID
    updates = [
        {"id": 1, "email": "newemail1@example.com"},
        {"id": 2, "email": "newemail2@example.com"},
    ]
    await bulk_update(session, User, updates, key_columns=["id"])
```

### Bulk Upsert (PostgreSQL)

```python
from db_utils import bulk_upsert

async with db.session() as session:
    # Upsert based on username
    user_data = [
        {"username": "alice", "email": "alice@example.com", "full_name": "Alice Smith"},
        {"username": "bob", "email": "bob@example.com", "full_name": "Bob Jones"},
    ]
    
    await bulk_upsert(
        session=session,
        model=User,
        records=user_data,
        conflict_columns=["username"],  # Unique constraint
        update_columns=["email", "full_name"]  # Columns to update on conflict
    )
```

## Transaction Management

### Retry Decorator

```python
from db_utils import retry_on_error
from sqlalchemy.exc import IntegrityError

@retry_on_error(max_retries=3, delay=0.5, exceptions=(IntegrityError,))
async def create_user_with_retry(session, user_data):
    user = User(**user_data)
    session.add(user)
    await session.commit()
    return user

# Usage
async with db.session() as session:
    user = await create_user_with_retry(session, {"username": "test", "email": "test@example.com"})
```

### Transaction Context Manager

```python
from db_utils import with_transaction

async def complex_operation(session, data):
    # Multiple database operations
    user = User(**data["user"])
    session.add(user)
    await session.flush()
    
    post = Post(**data["post"], user_id=user.id)
    session.add(post)
    
    return user, post

async with db.session() as session:
    # Automatically commits on success, rolls back on error
    user, post = await with_transaction(session, complex_operation, data)
```

## Model Utilities

### Model to Dictionary

```python
from db_utils import model_to_dict

async with db.session() as session:
    user = await session.get(User, 1)
    
    # Basic conversion
    user_dict = model_to_dict(user)
    
    # Include relationships
    user_with_posts = model_to_dict(user, include_relationships=True)
    
    # Exclude sensitive fields
    public_user = model_to_dict(user, exclude_columns=["email", "created_at"])
```

### Dictionary to Model

```python
from db_utils import dict_to_model

# Create model from dictionary
user_data = {"username": "alice", "email": "alice@example.com"}
user = dict_to_model(User, user_data)
```

### Get or Create

```python
from db_utils import get_or_create

async with db.session() as session:
    # Get existing user or create new one
    user, created = await get_or_create(
        session=session,
        model_class=User,
        username="alice",
        defaults={"email": "alice@example.com", "full_name": "Alice Smith"}
    )
    
    if created:
        print("Created new user")
    else:
        print("Found existing user")
```

### Update or Create

```python
from db_utils import update_or_create

async with db.session() as session:
    # Update existing user or create new one
    user, created = await update_or_create(
        session=session,
        model_class=User,
        lookup_fields={"username": "alice"},
        update_fields={"email": "newalice@example.com", "full_name": "Alice Johnson"}
    )
```

## Performance Tips

1. **Use `paginate_fast()` when you don't need total counts**
2. **Use bulk operations for multiple records**
3. **Use upsert for insert-or-update scenarios**
4. **Batch database operations within transactions**
5. **Use `flush()` when you need IDs for relationships**

## Advanced Example

```python
import asyncio
from db_core import DatabaseManager
from models import User, Post
from db_utils import (
    paginate, bulk_upsert, with_transaction, 
    retry_on_error, model_to_dict
)

@retry_on_error(max_retries=3)
async def sync_users_from_api(session, api_users):
    """Sync users from external API with retry logic."""
    # Upsert users (insert new, update existing)
    await bulk_upsert(
        session=session,
        model=User,
        records=api_users,
        conflict_columns=["username"],
        update_columns=["email", "full_name", "updated_at"]
    )

async def export_users_paginated(db_manager, page_size=100):
    """Export all users in paginated chunks."""
    page = 1
    all_users = []
    
    async with db_manager.session() as session:
        while True:
            result = await paginate_fast(session, User, page=page, size=page_size)
            
            if not result.items:
                break
                
            # Convert to dictionaries for export
            user_dicts = [model_to_dict(user) for user in result.items]
            all_users.extend(user_dicts)
            
            if not result.has_next:
                break
                
            page += 1
    
    return all_users

async def main():
    db = DatabaseManager("postgresql+asyncpg://user:pass@localhost/db")
    
    # Example: Complex transaction with retry logic
    async with db.session() as session:
        api_users = [
            {"username": "alice", "email": "alice@api.com", "full_name": "Alice"},
            {"username": "bob", "email": "bob@api.com", "full_name": "Bob"},
        ]
        
        await with_transaction(session, sync_users_from_api, api_users)
    
    # Example: Export all users
    users = await export_users_paginated(db)
    print(f"Exported {len(users)} users")
    
    await db.close()

if __name__ == "__main__":
    asyncio.run(main())
```

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black .
ruff check .

# Type checking
mypy .
```

## Dependencies

- `db-core>=0.1.0`: Core database functionality
- `sqlalchemy[asyncio]>=2.0.0`: Async SQLAlchemy support

## License

MIT