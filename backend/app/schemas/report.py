from pydantic import BaseModel


class StatusCount(BaseModel):
    status_id: int
    status_key: str
    status_label: str
    count: int


class UserCount(BaseModel):
    user_id: str
    username: str
    count: int


class SummaryReport(BaseModel):
    total_accounts: int
    dead_count: int
    by_status: list[StatusCount]
    by_user: list[UserCount]
