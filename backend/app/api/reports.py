from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.account import EtsyAccount
from app.models.status_option import StatusOption
from app.models.user import User
from app.schemas.report import StatusCount, SummaryReport, UserCount

router = APIRouter(prefix='/reports', tags=['reports'])


@router.get('/summary', response_model=SummaryReport)
def summary_report(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> SummaryReport:
    base_filters = []
    if current_user.role != 'admin':
        base_filters.append(EtsyAccount.assigned_user_id == current_user.id)

    total = db.scalar(select(func.count()).select_from(EtsyAccount).where(*base_filters)) or 0

    dead_status_id = db.scalar(select(StatusOption.id).where(StatusOption.key == 'dead'))
    dead_count = 0
    if dead_status_id:
        dead_count = (
            db.scalar(
                select(func.count()).select_from(EtsyAccount).where(EtsyAccount.status_id == dead_status_id, *base_filters)
            )
            or 0
        )

    by_status_rows = db.execute(
        select(StatusOption.id, StatusOption.key, StatusOption.label, func.count(EtsyAccount.id).label('count'))
        .select_from(EtsyAccount)
        .join(StatusOption, StatusOption.id == EtsyAccount.status_id)
        .where(*base_filters)
        .group_by(StatusOption.id, StatusOption.key, StatusOption.label)
        .order_by(func.count(EtsyAccount.id).desc())
    ).all()

    by_user_rows = db.execute(
        select(User.id, User.username, func.count(EtsyAccount.id).label('count'))
        .select_from(EtsyAccount)
        .join(User, User.id == EtsyAccount.assigned_user_id, isouter=True)
        .where(*base_filters)
        .group_by(User.id, User.username)
        .order_by(func.count(EtsyAccount.id).desc())
    ).all()

    by_status = [
        StatusCount(status_id=row[0], status_key=row[1], status_label=row[2], count=row[3]) for row in by_status_rows
    ]
    by_user = [
        UserCount(
            user_id=str(row[0]) if row[0] else 'unassigned',
            username=row[1] or 'Unassigned',
            count=row[2],
        )
        for row in by_user_rows
    ]

    return SummaryReport(total_accounts=total, dead_count=dead_count, by_status=by_status, by_user=by_user)
