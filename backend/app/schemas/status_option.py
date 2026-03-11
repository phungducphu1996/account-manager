from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse


class StatusOptionCreate(BaseModel):
    key: str = Field(min_length=1, max_length=50)
    label: str = Field(min_length=1, max_length=100)
    color: str = Field(default='gray', min_length=1, max_length=50)
    is_active: bool = True


class StatusOptionUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=100)
    color: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool | None = None


class StatusOptionOut(BaseModel):
    id: int
    key: str
    label: str
    color: str
    is_active: bool
    created_at: datetime

    model_config = {'from_attributes': True}


class StatusOptionListResponse(PaginatedResponse):
    items: list[StatusOptionOut]
