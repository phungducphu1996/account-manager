from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse


class ProxyBase(BaseModel):
    provider: str = Field(min_length=1, max_length=120)
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(ge=1, le=65535)
    username: str | None = Field(default=None, max_length=120)
    password: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    note: str | None = None
    is_active: bool = True


class ProxyCreate(ProxyBase):
    pass


class ProxyUpdate(BaseModel):
    provider: str | None = Field(default=None, min_length=1, max_length=120)
    host: str | None = Field(default=None, min_length=1, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = Field(default=None, max_length=120)
    password: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    note: str | None = None
    is_active: bool | None = None


class ProxyOut(ProxyBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {'from_attributes': True}


class ProxyListResponse(PaginatedResponse):
    items: list[ProxyOut]
