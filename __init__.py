"""
Async SQLAlchemy Utilities - Helper functions for async database operations.

This library provides:
- Pagination utilities (with and without total count)
- Bulk operations (insert, update, upsert)
- Transaction helpers and retry logic
- Model-to-dict conversion utilities
"""

from .pagination import paginate, paginate_fast, PaginationResult
from .bulk_operations import bulk_insert, bulk_update, bulk_upsert
from .transactions import with_transaction, retry_on_error
from .utils import model_to_dict, dict_to_model

__version__ = "0.1.0"
__all__ = [
    "paginate",
    "paginate_fast", 
    "PaginationResult",
    "bulk_insert",
    "bulk_update",
    "bulk_upsert",
    "with_transaction",
    "retry_on_error",
    "model_to_dict",
    "dict_to_model",
]