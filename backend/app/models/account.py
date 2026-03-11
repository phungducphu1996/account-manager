import uuid
from typing import Any

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class EtsyAccount(Base, TimestampMixin):
    __tablename__ = 'etsy_accounts'
    __table_args__ = (
        Index('idx_etsy_accounts_assigned_user_id', 'assigned_user_id'),
        Index('idx_etsy_accounts_status_id', 'status_id'),
        Index('idx_etsy_accounts_account_type', 'account_type'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mail: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    passwd: Mapped[str] = mapped_column('pass', String(255), nullable=False)
    account_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    info_acc: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    city_login: Mapped[str | None] = mapped_column(String(120), nullable=True)
    two_fa: Mapped[str | None] = mapped_column(String(255), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_id: Mapped[int] = mapped_column(ForeignKey('status_options.id'), nullable=False)
    assigned_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)
    proxy_id: Mapped[int | None] = mapped_column(ForeignKey('proxies.id'), nullable=True)

    status = relationship('StatusOption', back_populates='accounts')
    assigned_user = relationship('User', back_populates='assigned_accounts')
    proxy = relationship('Proxy', back_populates='accounts')
