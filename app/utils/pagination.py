"""
Pagination Utility
===================

NEVER return all records in one response.

BAD:  GET /users → returns 1 million users → crash
GOOD: GET /users?page=1&limit=20 → returns 20 users

TWO TYPES OF PAGINATION:

1. Offset pagination (what we use):
   page=1, limit=20 → skip 0, take 20
   page=2, limit=20 → skip 20, take 20
   Simple but slow for very deep pages (page 50000)

2. Cursor pagination (advanced):
   after=last_id → get next batch
   Better for infinite scroll and large datasets
   Used by Twitter, Facebook APIs
"""

from pydantic import BaseModel, Field
from typing import TypeVar, Generic
from typing import Optional


class PaginationParams(BaseModel):
    """Standard pagination query parameters."""
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)

    @property
    def skip(self) -> int:
        """Calculate offset for database query."""
        return (self.page - 1) * self.limit