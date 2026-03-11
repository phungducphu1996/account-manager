from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse


class AccountCreate(BaseModel):
    auto_assign_proxy: bool = False
    mail: str = Field(min_length=3, max_length=255)
    password: str = Field(alias='pass', min_length=1, max_length=255)
    account_type: str | None = Field(default=None, max_length=100)
    info_acc: dict | None = None
    city_login: str | None = Field(default=None, max_length=120)
    two_fa: str | None = Field(default=None, max_length=255)
    note: str | None = None
    status_id: int
    assigned_user_id: UUID | None = None
    proxy_id: int | None = None

    model_config = {'populate_by_name': True}


class AccountPatch(BaseModel):
    mail: str | None = Field(default=None, min_length=3, max_length=255)
    password: str | None = Field(default=None, alias='pass', min_length=1, max_length=255)
    account_type: str | None = Field(default=None, max_length=100)
    info_acc: dict | None = None
    city_login: str | None = Field(default=None, max_length=120)
    two_fa: str | None = Field(default=None, max_length=255)
    note: str | None = None
    status_id: int | None = None
    assigned_user_id: UUID | None = None
    proxy_id: int | None = None

    model_config = {'populate_by_name': True}


class AssignUserRequest(BaseModel):
    user_id: UUID | None


class AssignProxyRequest(BaseModel):
    proxy_id: int | None


class BulkStatusRequest(BaseModel):
    account_ids: list[int] = Field(min_length=1)
    status_id: int


class BulkAssignRequest(BaseModel):
    account_ids: list[int] = Field(min_length=1)
    user_id: UUID | None


class BulkAssignProxyRequest(BaseModel):
    account_ids: list[int] = Field(min_length=1)
    proxy_id: int | None


class AccountImportMapping(BaseModel):
    mail: str = Field(min_length=1)
    password: str = Field(alias='pass', min_length=1)
    status: str | None = None
    assigned_user: str | None = None
    city_login: str | None = None
    two_fa: str | None = None
    note: str | None = None
    link_url: str | None = None
    account_type: str | None = None

    model_config = {'populate_by_name': True}


class AccountImportDefaults(BaseModel):
    fallback_status_id: int | None = None
    fallback_account_type: str | None = Field(default=None, max_length=100)
    auto_assign_proxy: bool = False


class AccountImportRequest(BaseModel):
    rows: list[dict[str, Any]] = Field(min_length=1)
    mapping: AccountImportMapping
    defaults: AccountImportDefaults = Field(default_factory=AccountImportDefaults)


class AccountImportResult(BaseModel):
    row_index: int
    mail: str | None = None
    action: Literal['created', 'skipped', 'error']
    reason: str
    assigned_username: str | None = None
    status_label: str | None = None


class AccountImportResponse(BaseModel):
    total_rows: int
    created_count: int
    skipped_count: int
    error_count: int
    results: list[AccountImportResult]


class AccountOut(BaseModel):
    id: int
    mail: str
    password: str = Field(alias='pass')
    account_type: str | None
    info_acc: dict | None
    city_login: str | None
    two_fa: str | None
    note: str | None
    status_id: int
    status_key: str | None = None
    status_label: str | None = None
    assigned_user_id: UUID | None
    assigned_username: str | None = None
    proxy_id: int | None
    proxy_host: str | None = None
    proxy_port: int | None = None
    proxy_username: str | None = None
    proxy_password: str | None = None
    proxy_string: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {'populate_by_name': True}


class AccountListResponse(PaginatedResponse):
    items: list[AccountOut]
